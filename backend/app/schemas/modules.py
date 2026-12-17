from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class ConversationCreate(BaseModel):
    title: str = Field(default="New Conversation", min_length=1, max_length=200)
    mode: str = Field(default="assistant", max_length=40)
    organization_id: Optional[str] = None


class ConversationOut(BaseModel):
    id: str
    title: str
    mode: str
    organization_id: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class MessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=12000)
    language: str = Field(default="en", pattern="^(en|ta|ta-en|auto)$")
    document_id: Optional[str] = None
    recording_id: Optional[str] = None


class MessageOut(BaseModel):
    id: str
    conversation_id: str
    role: str
    content: str
    metadata_json: Optional[Dict[str, Any]]
    created_at: datetime

    model_config = {"from_attributes": True}


class ChatTurnResponse(BaseModel):
    user_message: MessageOut
    assistant_message: MessageOut
    execution_id: str
    intent: str
    selected_agents: List[str]
    citations: List[Dict[str, Any]]
    approval_id: Optional[str] = None


class DocumentOut(BaseModel):
    id: str
    filename: str
    mime_type: str
    size_bytes: int
    status: str
    page_count: int
    summary_text: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class DocumentAskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    language: str = Field(default="en", pattern="^(en|ta|ta-en|auto)$")


class ResearchRequest(BaseModel):
    query: str = Field(min_length=2, max_length=1000)
    language: str = Field(default="en", pattern="^(en|ta|ta-en|auto)$")


class PresentationGenerateRequest(BaseModel):
    topic: str = Field(min_length=2, max_length=500)
    slide_count: int = Field(default=6, ge=3, le=15)
    document_id: Optional[str] = None
    language: str = Field(default="en", pattern="^(en|ta|ta-en|auto)$")


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=180)
    description: Optional[str] = None
    organization_id: Optional[str] = None
    deadline: Optional[datetime] = None


class ProjectOut(BaseModel):
    id: str
    name: str
    description: Optional[str]
    status: str
    organization_id: Optional[str]
    deadline: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=220)
    description: Optional[str] = None
    project_id: Optional[str] = None
    assignee_id: Optional[str] = None
    status: str = Field(default="todo", pattern="^(todo|in_progress|review|done)$")
    priority: str = Field(default="medium", pattern="^(low|medium|high|urgent)$")
    due_date: Optional[datetime] = None


class TaskUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=220)
    description: Optional[str] = None
    assignee_id: Optional[str] = None
    status: Optional[str] = Field(default=None, pattern="^(todo|in_progress|review|done)$")
    priority: Optional[str] = Field(default=None, pattern="^(low|medium|high|urgent)$")
    due_date: Optional[datetime] = None


class TaskOut(BaseModel):
    id: str
    project_id: Optional[str]
    assignee_id: Optional[str]
    title: str
    description: Optional[str]
    status: str
    priority: str
    due_date: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}


class HRRecordCreate(BaseModel):
    employee_name: str = Field(min_length=2, max_length=120)
    department: str = Field(default="General", max_length=80)
    record_type: str = Field(default="onboarding", pattern="^(onboarding|leave|review|attendance)$")
    status: str = Field(default="active", max_length=30)
    notes: Optional[str] = None
    organization_id: Optional[str] = None


class HRRecordUpdate(BaseModel):
    department: Optional[str] = Field(default=None, max_length=80)
    status: Optional[str] = Field(default=None, max_length=30)
    notes: Optional[str] = None


class ReminderCreate(BaseModel):
    title: str = Field(min_length=1, max_length=220)
    remind_at: datetime
    task_id: Optional[str] = None


class FinanceRecordCreate(BaseModel):
    record_type: str = Field(pattern="^(income|expense|cash_balance)$")
    category: str = Field(min_length=1, max_length=80)
    amount: float = Field(gt=0)
    currency: str = Field(default="INR", max_length=10)
    description: Optional[str] = None
    transaction_date: Optional[datetime] = None
    organization_id: Optional[str] = None


class MemoryCreate(BaseModel):
    category: str = Field(default="preference", max_length=60)
    memory_text: str = Field(min_length=2, max_length=1000)


class ApprovalDecisionRequest(BaseModel):
    decision: str = Field(pattern="^(approve|reject)$")
    note: Optional[str] = None
