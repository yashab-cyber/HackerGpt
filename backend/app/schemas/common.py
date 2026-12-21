import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, EmailStr, Field


# --- Auth ---
class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=120)
    organization_name: str = Field(min_length=2, max_length=160)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)
    mfa_code: str | None = Field(default=None, max_length=12)


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=10)


class MFACodeRequest(BaseModel):
    code: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")


class APIKeyCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    scopes: str = "read,write"


class UserResponse(BaseModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    email: EmailStr
    full_name: str
    role: str
    mfa_enabled: bool
    is_active: bool
    created_at: datetime
    organization_name: str = ""


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_at: datetime
    user: UserResponse


# --- Projects & Assessments ---
class ProjectCreate(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    description: str = ""
    environment: Literal["production", "staging", "development", "lab"] = "staging"


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = None
    environment: Literal["production", "staging", "development", "lab"] | None = None
    is_archived: bool | None = None


class TargetInput(BaseModel):
    target_type: Literal["domain", "wildcard_domain", "url", "ip", "cidr"]
    value: str = Field(min_length=1, max_length=512)
    notes: str = ""


class ScopeUpdate(BaseModel):
    exclusions: list[str] = Field(default_factory=list)
    allowed_ports: list[int] = Field(default_factory=list)
    max_requests_per_min: int = Field(default=30, ge=1, le=300)
    allow_active_scanning: bool = False
    allow_subdomains: bool = True
    allow_local_targets: bool = False


class AssessmentCreate(BaseModel):
    project_id: uuid.UUID
    name: str = Field(min_length=2, max_length=240)
    objective: str = ""
    primary_target: str = Field(min_length=1, max_length=512)
    intensity: Literal["passive", "balanced", "thorough"] = "passive"
    schedule_cron: str | None = None
    authorization_confirmed: bool = False
    authorization_statement: str = ""
    authorized_by: str = ""
    targets: list[TargetInput] = Field(default_factory=list)
    exclusions: list[str] = Field(default_factory=list)
    allowed_ports: list[int] = Field(default_factory=list)
    allow_active_scanning: bool = False
    allow_subdomains: bool = True
    allow_local_targets: bool = False
    max_requests_per_min: int = Field(default=30, ge=1, le=300)


class ApprovalDecisionRequest(BaseModel):
    approval_id: uuid.UUID | None = None
    decision: Literal["approved", "rejected"]
    decision_note: str = ""


# --- Findings & Remediation ---
class FindingUpdate(BaseModel):
    severity: Literal["critical", "high", "medium", "low", "informational"] | None = None
    remediation_status: Literal["open", "acknowledged", "fixed", "retest_required", "accepted_risk"] | None = None
    validation_status: (
        Literal["unverified", "confirmed", "potential", "manual_review_required", "false_positive"] | None
    ) = None
    remediation: str | None = None


class RemediationTaskCreate(BaseModel):
    title: str = Field(min_length=2, max_length=240)
    notes: str = ""
    due_date: datetime | None = None


class RemediationTaskUpdate(BaseModel):
    status: Literal["open", "acknowledged", "fixed", "retest_required", "accepted_risk"] | None = None
    notes: str | None = None
    due_date: datetime | None = None


# --- AI ---
class ChatRequest(BaseModel):
    conversation_id: uuid.UUID | None = None
    assessment_id: uuid.UUID | None = None
    message: str = Field(min_length=1, max_length=8000)


# --- Tools ---
class ToolExecuteRequest(BaseModel):
    assessment_id: uuid.UUID
    target: str = Field(min_length=1, max_length=512)
    parameters: dict[str, Any] = Field(default_factory=dict)


# --- Reports ---
class ReportCreateRequest(BaseModel):
    assessment_id: uuid.UUID
    report_format: Literal["pdf", "html", "json", "csv"] = "pdf"
    title: str | None = None


# --- Integrations ---
class IntegrationUpdateRequest(BaseModel):
    enabled: bool = True
    public_settings: dict[str, Any] = Field(default_factory=dict)
    secrets: dict[str, str] = Field(default_factory=dict)


# --- Members ---
class MemberRoleUpdate(BaseModel):
    role: Literal["admin", "analyst", "viewer"]
