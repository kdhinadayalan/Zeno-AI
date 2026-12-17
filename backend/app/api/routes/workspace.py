import csv
from datetime import datetime, timezone
import io
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from openpyxl import load_workbook
from sqlalchemy.orm import Session

from app.agents.specialists import compute_deterministic_finance_metrics
from app.core.audit import record_audit_log
from app.core.deps import get_current_user
from app.core.validation import validate_document_magic_bytes
from app.database.base import get_db
from app.models.entities import (
    Approval,
    FinanceRecord,
    HRRecord,
    Memory,
    Project,
    Recording,
    Reminder,
    Task,
    User,
)
from app.schemas.modules import (
    ApprovalDecisionRequest,
    FinanceRecordCreate,
    HRRecordCreate,
    HRRecordUpdate,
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
        assignee_id=payload.assignee_id,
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


@router.post("/finance/import")
async def import_finance_sheet(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Import income/expense/cash_balance rows from Excel (.xlsx) or CSV (.csv)."""
    ext = Path(file.filename or "ledger.csv").suffix.lower()
    if ext not in (".xlsx", ".xlsm", ".csv"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only .xlsx or .csv files are supported.")
    raw = await file.read()
    if not validate_document_magic_bytes(ext, raw):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid spreadsheet file signature.")

    rows_data: List[List[str]] = []
    if ext == ".csv":
        text = raw.decode("utf-8", errors="replace")
        rows_data = [list(r) for r in csv.reader(io.StringIO(text))]
    else:
        wb = load_workbook(io.BytesIO(raw), data_only=True)
        ws = wb.active
        for r in ws.iter_rows(values_only=True):
            rows_data.append([str(c).strip() if c is not None else "" for c in r])

    imported = 0
    for idx, row in enumerate(rows_data):
        if len(row) < 3:
            continue
        if idx == 0 and any(h in row[0].lower() for h in ("type", "record_type")):
            continue
        rtype = row[0].strip().lower()
        if rtype not in ("income", "expense", "cash_balance"):
            continue
        cat = row[1].strip() or "General"
        try:
            amt = float(row[2].replace(",", "").strip())
        except ValueError:
            continue
        if amt <= 0:
            continue
        desc = row[3].strip() if len(row) > 3 else None
        db.add(
            FinanceRecord(
                user_id=current_user.id,
                record_type=rtype,
                category=cat[:80],
                amount=amt,
                currency="INR",
                description=desc[:280] if desc else None,
            )
        )
        imported += 1

    record_audit_log(
        db,
        actor_id=current_user.id,
        action="finance.import",
        target_type="finance_record",
        details={"imported_rows": imported, "filename": file.filename},
    )
    db.commit()
    return {"imported_rows": imported}


@router.get("/business/briefing")
def get_executive_briefing(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """60-second spoken executive morning briefing grounded in live tasks, finance, HR, and approvals."""
    tasks = db.query(Task).filter(Task.user_id == current_user.id).all()
    fin_records = db.query(FinanceRecord).filter(FinanceRecord.user_id == current_user.id).all()
    pending_apps = db.query(Approval).filter(Approval.user_id == current_user.id, Approval.status == "pending").count()
    hr_count = db.query(HRRecord).filter(HRRecord.user_id == current_user.id).count()
    recordings_count = db.query(Recording).filter(Recording.user_id == current_user.id).count()

    now = datetime.now(timezone.utc)
    open_tasks = [t for t in tasks if t.status != "done"]
    overdue = [
        t for t in open_tasks
        if t.due_date is not None and t.due_date.replace(tzinfo=timezone.utc) < now
    ]
    fin = compute_deterministic_finance_metrics(fin_records)

    parts = [
        f"Hello {current_user.name.split()[0]}, here is your executive briefing.",
        f"You have {len(open_tasks)} open tasks and {len(overdue)} overdue items.",
    ]
    if fin["record_count"] > 0:
        runway_phrase = (
            f"estimated cash runway is {fin['runway_months']} months"
            if fin["runway_months"] is not None
            else f"net cash movement is {fin['net_cash_movement']}"
        )
        parts.append(
            f"Financial ledger shows income {fin['total_income']}, expenses {fin['total_expense']}, and {runway_phrase}."
        )
    else:
        parts.append("No financial ledger entries recorded yet.")
    parts.append(
        f"You have {pending_apps} pending approvals, {hr_count} HR team records, and {recordings_count} Listen and Explain recordings."
    )
    if open_tasks:
        parts.append(f"Top priority task: {open_tasks[0].title}.")

    return {
        "spoken_text": " ".join(parts),
        "open_tasks": len(open_tasks),
        "overdue_tasks": len(overdue),
        "pending_approvals": pending_apps,
        "hr_records": hr_count,
        "finance": fin,
    }


# --- HR & Team Operations ---
@router.post("/hr/records", status_code=status.HTTP_201_CREATED)
def create_hr_record(
    payload: HRRecordCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = HRRecord(
        user_id=current_user.id,
        organization_id=payload.organization_id,
        employee_name=payload.employee_name.strip(),
        department=payload.department.strip(),
        record_type=payload.record_type,
        status=payload.status.strip(),
        notes=payload.notes,
    )
    db.add(rec)
    record_audit_log(db, actor_id=current_user.id, action="hr.record_create", target_type="hr_record", target_id=rec.id)
    db.commit()
    db.refresh(rec)
    return {
        "id": rec.id,
        "employee_name": rec.employee_name,
        "department": rec.department,
        "record_type": rec.record_type,
        "status": rec.status,
        "notes": rec.notes,
        "created_at": rec.created_at,
    }


@router.get("/hr/records")
def list_hr_records(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(HRRecord).filter(HRRecord.user_id == current_user.id).order_by(HRRecord.created_at.desc()).all()
    return [
        {
            "id": r.id,
            "employee_name": r.employee_name,
            "department": r.department,
            "record_type": r.record_type,
            "status": r.status,
            "notes": r.notes,
            "created_at": r.created_at,
        }
        for r in rows
    ]


@router.patch("/hr/records/{hr_id}")
def update_hr_record(
    hr_id: str,
    payload: HRRecordUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = db.get(HRRecord, hr_id)
    if not rec or rec.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="HR record not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(rec, k, v)
    db.commit()
    return {"id": rec.id, "status": rec.status, "department": rec.department, "notes": rec.notes}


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
