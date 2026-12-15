from datetime import datetime, timezone

import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.audit import record_audit_log
from app.core.deps import get_current_user
from app.core.security import create_token, decode_token, hash_jti, hash_password, verify_password
from app.database.base import get_db
from app.models.entities import RevokedToken, User, UserSettings
from app.schemas.auth import (
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserOut,
    UserSettingsOut,
    UserSettingsUpdate,
)

router = APIRouter(tags=["Authentication & Profile"])


@router.post("/auth/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")

    user = User(
        name=payload.name.strip(),
        email=email,
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    db.flush()

    settings = UserSettings(user_id=user.id)
    db.add(settings)
    record_audit_log(
        db,
        actor_id=user.id,
        action="user.register",
        target_type="user",
        target_id=user.id,
        details={"email": email},
    )
    db.commit()

    return TokenResponse(
        access_token=create_token(user.id, "access"),
        refresh_token=create_token(user.id, "refresh"),
    )


@router.post("/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account disabled")

    record_audit_log(
        db,
        actor_id=user.id,
        action="user.login",
        target_type="user",
        target_id=user.id,
    )
    db.commit()

    return TokenResponse(
        access_token=create_token(user.id, "access"),
        refresh_token=create_token(user.id, "refresh"),
    )


@router.post("/auth/refresh", response_model=TokenResponse)
def refresh_tokens(payload: RefreshRequest, db: Session = Depends(get_db)):
    try:
        decoded = decode_token(payload.refresh_token, expected_type="refresh")
        user_id = decoded.get("sub")
        jti = decoded.get("jti")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired refresh token")

    if jti:
        revoked = db.query(RevokedToken).filter(RevokedToken.jti_hash == hash_jti(jti)).first()
        if revoked:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token has been revoked")

    user = db.get(User, user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")

    return TokenResponse(
        access_token=create_token(user.id, "access"),
        refresh_token=create_token(user.id, "refresh"),
    )


@router.post("/auth/logout")
def logout(
    payload: RefreshRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        decoded = decode_token(payload.refresh_token, expected_type="refresh")
        jti = decoded.get("jti")
        exp = decoded.get("exp")
        if jti and decoded.get("sub") == current_user.id:
            jh = hash_jti(jti)
            if not db.query(RevokedToken).filter(RevokedToken.jti_hash == jh).first():
                db.add(
                    RevokedToken(
                        jti_hash=jh,
                        user_id=current_user.id,
                        expires_at=datetime.fromtimestamp(int(exp), tz=timezone.utc) if exp else datetime.now(timezone.utc),
                    )
                )
    except jwt.InvalidTokenError:
        pass

    record_audit_log(
        db,
        actor_id=current_user.id,
        action="user.logout",
        target_type="user",
        target_id=current_user.id,
    )
    db.commit()
    return {"status": "logged_out"}


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not current_user.settings:
        s = UserSettings(user_id=current_user.id)
        db.add(s)
        db.commit()
        db.refresh(current_user)
    return current_user


@router.patch("/settings", response_model=UserSettingsOut)
def update_settings(
    payload: UserSettingsUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = current_user.settings
    if not settings:
        settings = UserSettings(user_id=current_user.id)
        db.add(settings)
        db.flush()

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(settings, field, value)

    record_audit_log(
        db,
        actor_id=current_user.id,
        action="settings.update",
        target_type="user_settings",
        target_id=settings.id,
        details=payload.model_dump(exclude_unset=True),
    )
    db.commit()
    db.refresh(settings)
    return settings
