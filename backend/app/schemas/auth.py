from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    refresh_token: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class UserSettingsOut(BaseModel):
    preferred_language: str
    theme: str
    voice_enabled: bool
    tts_rate: float
    default_explain_mode: str
    confidential_mode: bool = False
    monthly_token_limit: int = 500000
    monthly_tts_char_limit: int = 200000
    alert_threshold_pct: int = 80

    model_config = {"from_attributes": True}


class UserSettingsUpdate(BaseModel):
    preferred_language: Optional[str] = Field(default=None, pattern="^(en|ta|ta-en|auto)$")
    theme: Optional[str] = Field(default=None, pattern="^(dark|light)$")
    voice_enabled: Optional[bool] = None
    tts_rate: Optional[float] = Field(default=None, ge=0.5, le=2.0)
    default_explain_mode: Optional[str] = None
    confidential_mode: Optional[bool] = None
    monthly_token_limit: Optional[int] = Field(default=None, ge=1000, le=50000000)
    monthly_tts_char_limit: Optional[int] = Field(default=None, ge=1000, le=50000000)
    alert_threshold_pct: Optional[int] = Field(default=None, ge=10, le=100)


class UserOut(BaseModel):
    id: str
    name: str
    email: EmailStr
    is_active: bool
    created_at: datetime
    settings: Optional[UserSettingsOut] = None

    model_config = {"from_attributes": True}


class OrganizationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)


class MembershipAdd(BaseModel):
    email: EmailStr
    role: str = Field(default="EMPLOYEE", pattern="^(OWNER|ADMIN|MANAGER|EMPLOYEE|VIEWER)$")


class MembershipOut(BaseModel):
    id: str
    user_id: str
    organization_id: str
    role: str
    user_name: Optional[str] = None
    user_email: Optional[str] = None


class OrganizationOut(BaseModel):
    id: str
    name: str
    slug: str
    owner_user_id: str
    my_role: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class AuditLogOut(BaseModel):
    id: str
    actor_id: Optional[str]
    organization_id: Optional[str]
    action: str
    target_type: str
    target_id: Optional[str]
    details_json: Optional[Dict[str, Any]]
    created_at: datetime

    model_config = {"from_attributes": True}


class ApiUsageOut(BaseModel):
    id: str
    provider: str
    model: str
    input_tokens: int
    output_tokens: int
    estimated_cost_usd: float
    created_at: datetime

    model_config = {"from_attributes": True}
