from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class Citation:
    source_type: str  # document | web | recording | database
    title: str
    reference: str = ""
    url: Optional[str] = None


@dataclass
class AgentInput:
    execution_id: str
    user_id: str
    prompt: str
    language: str = "en"
    document_id: Optional[str] = None
    recording_id: Optional[str] = None
    organization_id: Optional[str] = None
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentResult:
    agent_name: str
    task_type: str
    status: str  # completed | skipped | failed | needs_approval
    summary: str
    data: Dict[str, Any] = field(default_factory=dict)
    citations: List[Citation] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    approval_payload: Optional[Dict[str, Any]] = None
