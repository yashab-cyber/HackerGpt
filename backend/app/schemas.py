"""Pydantic v2 request and response schemas for NovaDroid REST & WebSocket APIs."""

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


RoutingMode = Literal["auto", "local_only", "cloud_preferred", "offline"]
MemoryLayer = Literal["short_term", "long_term"]
RiskLevel = Literal["low", "medium", "high", "sensitive"]


class ProposedAction(BaseModel):
    action_type: str
    label: str
    target: str = ""
    params: Dict[str, Any] = Field(default_factory=dict)
    risk_level: RiskLevel = "low"
    requires_confirmation: bool = True


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=16000)
    conversation_id: Optional[str] = None
    routing_mode: RoutingMode = "auto"
    offline_mode: bool = False
    use_memory_rag: bool = True
    preferred_cloud_provider: Optional[str] = None
    preferred_model: Optional[str] = None
    privacy_sensitive: bool = False
    device_context: Dict[str, Any] = Field(default_factory=dict)
    client_api_keys: Dict[str, str] = Field(default_factory=dict)


class RetrievedMemorySnippet(BaseModel):
    id: str
    title: str
    summary: str
    layer: MemoryLayer
    category: str
    score: float


class ChatResponse(BaseModel):
    conversation_id: str
    message_id: str
    reply: str
    model_used: str
    provider_used: str
    route_target: Literal["local", "cloud"]
    route_reason: str
    retrieved_memories: List[RetrievedMemorySnippet] = Field(default_factory=list)
    knowledge_links: List[str] = Field(default_factory=list)
    proposed_actions: List[ProposedAction] = Field(default_factory=list)
    latency_ms: int
    tokens_used: int


class MemoryCreate(BaseModel):
    layer: MemoryLayer = "long_term"
    category: str = "fact"
    title: str = Field(..., min_length=1, max_length=255)
    content: str = Field(..., min_length=1)
    summary: str = ""
    source_type: str = "manual"
    importance: float = Field(default=0.7, ge=0.0, le=1.0)
    pinned: bool = False
    encrypted_at_rest: bool = False
    consent_verified: bool = True
    tags: List[str] = Field(default_factory=list)


class MemoryUpdate(BaseModel):
    layer: Optional[MemoryLayer] = None
    category: Optional[str] = None
    title: Optional[str] = None
    content: Optional[str] = None
    summary: Optional[str] = None
    importance: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    pinned: Optional[bool] = None
    tags: Optional[List[str]] = None


class MemoryOut(BaseModel):
    id: str
    layer: str
    category: str
    title: str
    content: str
    summary: str
    source_type: str
    importance: float
    pinned: bool
    encrypted_at_rest: bool
    consent_verified: bool
    tags: List[str]
    created_at: datetime
    updated_at: datetime


class MemorySearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    layer: Optional[MemoryLayer] = None
    limit: int = Field(default=8, ge=1, le=50)
    include_graph_neighbors: bool = True


class MemorySearchResult(BaseModel):
    memory: MemoryOut
    score: float
    graph_neighbors: List[str] = Field(default_factory=list)


class KnowledgeNodeOut(BaseModel):
    id: str
    label: str
    node_type: str
    memory_id: Optional[str] = None


class KnowledgeEdgeOut(BaseModel):
    id: str
    source_node_id: str
    target_node_id: str
    relation: str
    weight: float


class KnowledgeGraphOut(BaseModel):
    nodes: List[KnowledgeNodeOut]
    edges: List[KnowledgeEdgeOut]


class UIElementInput(BaseModel):
    class_name: str = ""
    text: str = ""
    content_description: str = ""
    clickable: bool = False
    bounds: str = ""


class ScreenAnalyzeRequest(BaseModel):
    consent_granted: bool = Field(..., description="Must be true; screen capture requires explicit consent")
    app_package: str = "unknown"
    app_label: str = "Unknown App"
    extracted_text: str = ""
    ui_elements: List[UIElementInput] = Field(default_factory=list)
    image_base64: Optional[str] = None
    save_to_memory: bool = False
    memory_title: Optional[str] = None


class ScreenAnalyzeResponse(BaseModel):
    id: str
    app_package: str
    app_label: str
    screen_type: str
    extracted_text: str
    summary: str
    important_items: List[str]
    suggested_actions: List[ProposedAction]
    saved_memory_id: Optional[str] = None
    created_at: datetime


class AutomationExecuteRequest(BaseModel):
    action_type: str
    target: str = ""
    params: Dict[str, Any] = Field(default_factory=dict)
    confirmed_by_user: bool = False


class AutomationAuditOut(BaseModel):
    id: str
    action_type: str
    target: str
    params: Dict[str, Any]
    risk_level: str
    confirmed_by_user: bool
    status: str
    result_message: str
    created_at: datetime


class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: str = ""
    priority: Literal["low", "medium", "high", "critical"] = "medium"


class TaskCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    notes: str = ""
    priority: Literal["low", "medium", "high", "critical"] = "medium"
    due_at: Optional[datetime] = None
    reminder_enabled: bool = False


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    notes: Optional[str] = None
    completed: Optional[bool] = None
    priority: Optional[Literal["low", "medium", "high", "critical"]] = None
    reminder_enabled: Optional[bool] = None


class TaskOut(BaseModel):
    id: str
    project_id: str
    title: str
    notes: str
    completed: bool
    priority: str
    due_at: Optional[datetime]
    reminder_enabled: bool
    created_at: datetime


class ProjectOut(BaseModel):
    id: str
    name: str
    description: str
    status: str
    priority: str
    tasks: List[TaskOut] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class ModelOut(BaseModel):
    id: str
    display_name: str
    provider: str
    runtime_kind: str
    parameter_size: str
    quantization: str
    size_mb: int
    capabilities: List[str]
    download_url: str
    is_active: bool
    is_downloaded: bool


class ModelSwitchRequest(BaseModel):
    model_id: str


class UsageSummaryOut(BaseModel):
    total_requests: int
    local_requests: int
    cloud_requests: int
    offline_fallbacks: int
    total_prompt_tokens: int
    total_completion_tokens: int
    avg_latency_ms: float
