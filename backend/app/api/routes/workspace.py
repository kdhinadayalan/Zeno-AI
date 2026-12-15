from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.agents.specialists import compute_deterministic_finance_metrics
from app.core.audit import record_audit_log
from app.core.deps import get_current_user
from app.database.base import get_db
from app.models.entities import (
    Approval,
    FinanceRecord,
    Memory,
    Project,
    Reminder,
    Task,
    User,
)
from app.schemas.modules import (
    ApprovalDecisionRequest,
    FinanceRecordCreate,
    MemoryCreate,
    ProjectCreate,
    ProjectOut,
    ReminderCreate,
    TaskCreate,
    TaskOut,
    TaskUpdate,
)

router = APIRouter(tags=["Tasks, Business, Finance, Memory & Approvals"])


# --- Projects ---
@router.post("/projects", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    proj = Project(
        owner_user_id=current_user.id,
        organization_id=payload.organization_id,
        name=payload.name.strip(),
        description=payload.description,
        deadline=payload.deadline,
    )
    db.add(proj)
    record_audit_log(db, actor_id=current_user.id, action="project.create", target_type="project", target_id=proj.id)
    db.commit()
    db.refresh(proj)
    return proj


@router.get("/projects", response_model=List[ProjectOut])
def list_projects(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return (
        db.query(Project)
        .filter(Project.owner_user_id == current_user.id)
        .order_by(Project.created_at.desc())
        .all()
    )


# --- Tasks ---
@router.post("/tasks", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
def create_task(
    payload: TaskCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = Task(
        user_id=current_user.id,
        project_id=payload.project_id,
        title=payload.title.strip(),
        description=payload.description,
        status=payload.status,
        priority=payload.priority,
        due_date=payload.due_date,
    )
    db.add(task)
    record_audit_log(db, actor_id=current_user.id, action="task.create", target_type="task", target_id=task.id)
    db.commit()
    db.refresh(task)
    return task


@router.get("/tasks", response_model=List[TaskOut])
def list_tasks(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Task).filter(Task.user_id == current_user.id)
    if status_filter:
        q = q.filter(Task.status == status_filter)
    return q.order_by(Task.created_at.desc()).all()


@router.patch("/tasks/{task_id}", response_model=TaskOut)
def update_task(
    task_id: str,
    payload: TaskUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = db.get(Task, task_id)
    if not task or task.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(task, k, v)
    record_audit_log(db, actor_id=current_user.id, action="task.update", target_type="task", target_id=task.id)
    db.commit()
    db.refresh(task)
    return task


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = db.get(Task, task_id)
    if not task or task.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    db.delete(task)
    db.commit()


# --- Reminders ---
@router.post("/reminders", status_code=status.HTTP_201_CREATED)
def create_reminder(
    payload: ReminderCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rem = Reminder(
        user_id=current_user.id,
        task_id=payload.task_id,
        title=payload.title.strip(),
        remind_at=payload.remind_at,
    )
    db.add(rem)
    db.commit()
    db.refresh(rem)
    return {"id": rem.id, "title": rem.title, "remind_at": rem.remind_at, "status": rem.status}


@router.get("/reminders")
def list_reminders(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(Reminder)
        .filter(Reminder.user_id == current_user.id)
        .order_by(Reminder.remind_at.asc())
        .all()
    )
    return [{"id": r.id, "title": r.title, "remind_at": r.remind_at, "status": r.status} for r in rows]


# --- Finance & Business KPIs ---
@router.post("/finance/records", status_code=status.HTTP_201_CREATED)
def add_finance_record(
    payload: FinanceRecordCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = FinanceRecord(
        user_id=current_user.id,
        organization_id=payload.organization_id,
        record_type=payload.record_type,
        category=payload.category.strip(),
        amount=payload.amount,
        currency=payload.currency,
        description=payload.description,
        transaction_date=payload.transaction_date or datetime.now(timezone.utc),
    )
    db.add(rec)
    record_audit_log(
        db,
        actor_id=current_user.id,
        action="finance.record_create",
        target_type="finance_record",
        target_id=rec.id,
        details={"type": rec.record_type, "amount": rec.amount},
    )
    db.commit()
    db.refresh(rec)
    return {
        "id": rec.id,
        "record_type": rec.record_type,
        "category": rec.category,
        "amount": rec.amount,
        "currency": rec.currency,
        "description": rec.description,
        "transaction_date": rec.transaction_date,
    }


@router.get("/finance/records")
def list_finance_records(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(FinanceRecord)
        .filter(FinanceRecord.user_id == current_user.id)
        .order_by(FinanceRecord.transaction_date.desc())
        .all()
    )
    return [
        {
            "id": r.id,
            "record_type": r.record_type,
            "category": r.category,
            "amount": r.amount,
            "currency": r.currency,
            "description": r.description,
            "transaction_date": r.transaction_date,
        }
        for r in rows
    ]


@router.get("/business/dashboard")
def get_business_dashboard(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    tasks = db.query(Task).filter(Task.user_id == current_user.id).all()
    projects = db.query(Project).filter(Project.owner_user_id == current_user.id).all()
    fin_records = db.query(FinanceRecord).filter(FinanceRecord.user_id == current_user.id).all()

    now = datetime.now(timezone.utc)
    total_tasks = len(tasks)
    completed_tasks = sum(1 for t in tasks if t.status == "done")
    overdue_tasks = [
        {"id": t.id, "title": t.title, "due_date": t.due_date}
        for t in tasks
        if t.due_date is not None and t.status != "done" and t.due_date.replace(tzinfo=timezone.utc) < now
    ]
    completion_rate = round((completed_tasks / total_tasks) * 100, 1) if total_tasks > 0 else 0.0
    finance_metrics = compute_deterministic_finance_metrics(fin_records)

    return {
        "projects_count": len(projects),
        "total_tasks": total_tasks,
        "completed_tasks": completed_tasks,
        "task_completion_rate": completion_rate,
        "overdue_count": len(overdue_tasks),
        "overdue_tasks": overdue_tasks[:10],
        "finance": finance_metrics,
        "disclaimer": "All financial metrics are computed deterministically from authorized ledger records. Informational only.",
    }


# --- Memories (Transparent User-Controlled) ---
@router.post("/memories", status_code=status.HTTP_201_CREATED)
def create_memory(
    payload: MemoryCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    mem = Memory(
        user_id=current_user.id,
        category=payload.category.strip(),
        memory_text=payload.memory_text.strip(),
        is_approved=True,
    )
    db.add(mem)
    db.commit()
    db.refresh(mem)
    return {"id": mem.id, "category": mem.category, "memory_text": mem.memory_text, "created_at": mem.created_at}


@router.get("/memories")
def list_memories(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Memory).filter(Memory.user_id == current_user.id).order_by(Memory.created_at.desc()).all()
    return [{"id": m.id, "category": m.category, "memory_text": m.memory_text, "created_at": m.created_at} for m in rows]


@router.delete("/memories/{mem_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_memory(
    mem_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    mem = db.get(Memory, mem_id)
    if not mem or mem.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Memory not found")
    db.delete(mem)
    db.commit()


# --- Human-in-the-Loop Approvals ---
@router.get("/approvals")
def list_approvals(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Approval).filter(Approval.user_id == current_user.id)
    if status_filter:
        q = q.filter(Approval.status == status_filter)
    rows = q.order_by(Approval.created_at.desc()).all()
    return [
        {
            "id": a.id,
            "action_type": a.action_type,
            "summary": a.summary,
            "payload_json": a.payload_json,
            "status": a.status,
            "result_message": a.result_message,
            "decided_at": a.decided_at,
            "created_at": a.created_at,
        }
        for a in rows
    ]


@router.post("/approvals/{approval_id}/decision")
def decide_approval(
    approval_id: str,
    payload: ApprovalDecisionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app_row = db.get(Approval, approval_id)
    if not app_row or app_row.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Approval request not found")
    if app_row.status != "pending":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Approval already '{app_row.status}'")

    app_row.decided_at = datetime.now(timezone.utc)
    if payload.decision == "reject":
        app_row.status = "rejected"
        app_row.result_message = payload.note or "Rejected by user."
        record_audit_log(db, actor_id=current_user.id, action="approval.reject", target_type="approval", target_id=app_row.id)
        db.commit()
        return {"id": app_row.id, "status": app_row.status, "result_message": app_row.result_message}

    # Revalidate permission and execute allowlisted action safely
    action_type = app_row.action_type
    data = app_row.payload_json or {}
    if action_type == "create_task":
        t = Task(
            user_id=current_user.id,
            title=str(data.get("title") or "Approved Task")[:200],
            description=str(data.get("requested_prompt") or ""),
            status="todo",
            priority="medium",
        )
        db.add(t)
        db.flush()
        app_row.status = "executed"
        app_row.result_message = f"Task created (id={t.id})."
    elif action_type == "create_reminder":
        rem = Reminder(
            user_id=current_user.id,
            title=str(data.get("title") or "Approved Reminder")[:200],
            remind_at=datetime.now(timezone.utc),
        )
        db.add(rem)
        db.flush()
        app_row.status = "executed"
        app_row.result_message = f"Reminder scheduled (id={rem.id})."
    elif action_type == "send_email_draft":
        # Safe draft confirmation without claiming external SMTP delivery unless configured
        app_row.status = "approved"
        app_row.result_message = "Email draft approved for manual dispatch (external SMTP disabled in dev)."
    else:
        app_row.status = "approved"
        app_row.result_message = "Approved by user."

    record_audit_log(
        db,
        actor_id=current_user.id,
        action="approval.execute",
        target_type="approval",
        target_id=app_row.id,
        details={"action_type": action_type, "result": app_row.result_message},
    )
    db.commit()
    return {"id": app_row.id, "status": app_row.status, "result_message": app_row.result_message}
