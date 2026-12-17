import re
import uuid
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.audit import record_audit_log
from app.core.deps import get_current_user, require_org_membership
from app.database.base import get_db
from app.models.entities import ApiUsage, AuditLog, Membership, Organization, User
from app.schemas.auth import (
    ApiUsageOut,
    AuditLogOut,
    MembershipAdd,
    MembershipOut,
    OrganizationCreate,
    OrganizationOut,
)

router = APIRouter(tags=["Organizations, Audit & Usage"])


def _slugify(name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "org"
    return f"{base}-{uuid.uuid4().hex[:6]}"


@router.post("/organizations", response_model=OrganizationOut, status_code=status.HTTP_201_CREATED)
def create_organization(
    payload: OrganizationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    org = Organization(
        name=payload.name.strip(),
        slug=_slugify(payload.name),
        owner_user_id=current_user.id,
    )
    db.add(org)
    db.flush()

    membership = Membership(
        user_id=current_user.id,
        organization_id=org.id,
        role="OWNER",
    )
    db.add(membership)
    record_audit_log(
        db,
        actor_id=current_user.id,
        organization_id=org.id,
        action="organization.create",
        target_type="organization",
        target_id=org.id,
        details={"name": org.name},
    )
    db.commit()
    db.refresh(org)
    return OrganizationOut(
        id=org.id,
        name=org.name,
        slug=org.slug,
        owner_user_id=org.owner_user_id,
        my_role="OWNER",
        created_at=org.created_at,
    )


@router.get("/organizations", response_model=List[OrganizationOut])
def list_my_organizations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(Organization, Membership.role)
        .join(Membership, Membership.organization_id == Organization.id)
        .filter(Membership.user_id == current_user.id)
        .order_by(Organization.created_at.desc())
        .all()
    )
    return [
        OrganizationOut(
            id=org.id,
            name=org.name,
            slug=org.slug,
            owner_user_id=org.owner_user_id,
            my_role=role,
            created_at=org.created_at,
        )
        for org, role in rows
    ]


@router.post("/organizations/{org_id}/members", response_model=MembershipOut, status_code=status.HTTP_201_CREATED)
def add_member(
    org_id: str,
    payload: MembershipAdd,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_org_membership(db, current_user.id, org_id, min_role="ADMIN")

    target_user = db.query(User).filter(User.email == payload.email.lower().strip()).first()
    if not target_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Target user not found")

    existing = (
        db.query(Membership)
        .filter(Membership.user_id == target_user.id, Membership.organization_id == org_id)
        .first()
    )
    if existing:
        existing.role = payload.role
        membership = existing
    else:
        membership = Membership(user_id=target_user.id, organization_id=org_id, role=payload.role)
        db.add(membership)
        db.flush()

    record_audit_log(
        db,
        actor_id=current_user.id,
        organization_id=org_id,
        action="organization.member_upsert",
        target_type="membership",
        target_id=membership.id,
        details={"email": target_user.email, "role": payload.role},
    )
    db.commit()
    return MembershipOut(
        id=membership.id,
        user_id=target_user.id,
        organization_id=org_id,
        role=membership.role,
        user_name=target_user.name,
        user_email=target_user.email,
    )


@router.get("/organizations/{org_id}/members", response_model=List[MembershipOut])
def list_members(
    org_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_org_membership(db, current_user.id, org_id, min_role="VIEWER")
    rows = (
        db.query(Membership, User)
        .join(User, User.id == Membership.user_id)
        .filter(Membership.organization_id == org_id)
        .all()
    )
    return [
        MembershipOut(
            id=m.id,
            user_id=u.id,
            organization_id=m.organization_id,
            role=m.role,
            user_name=u.name,
            user_email=u.email,
        )
        for m, u in rows
    ]


@router.get("/audit-logs", response_model=List[AuditLogOut])
def list_audit_logs(
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(AuditLog)
        .filter(AuditLog.actor_id == current_user.id)
        .order_by(AuditLog.created_at.desc())
        .limit(limit)
        .all()
    )


@router.get("/usage", response_model=List[ApiUsageOut])
def list_api_usage(
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(ApiUsage)
        .filter(ApiUsage.user_id == current_user.id)
        .order_by(ApiUsage.created_at.desc())
        .limit(limit)
        .all()
    )


@router.get("/usage/summary")
def get_usage_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.query(ApiUsage).filter(ApiUsage.user_id == current_user.id).all()
    llm_tokens = sum((r.input_tokens + r.output_tokens) for r in rows if "tts" not in r.provider)
    tts_chars = sum(r.output_tokens for r in rows if "tts" in r.provider)
    total_cost_usd = round(sum(r.estimated_cost_usd for r in rows), 4)

    us = current_user.settings
    token_limit = us.monthly_token_limit if us else 500000
    tts_limit = us.monthly_tts_char_limit if us else 200000
    threshold = us.alert_threshold_pct if us else 80

    token_pct = round((llm_tokens / max(1, token_limit)) * 100, 1)
    tts_pct = round((tts_chars / max(1, tts_limit)) * 100, 1)

    return {
        "llm_tokens_used": llm_tokens,
        "monthly_token_limit": token_limit,
        "token_pct": token_pct,
        "tts_chars_used": tts_chars,
        "monthly_tts_char_limit": tts_limit,
        "tts_pct": tts_pct,
        "estimated_cost_usd": total_cost_usd,
        "alert_threshold_pct": threshold,
        "warning_reached": token_pct >= threshold or tts_pct >= threshold,
        "limit_reached": llm_tokens >= token_limit or tts_chars >= tts_limit,
        "confidential_mode": bool(us.confidential_mode) if us else False,
    }
