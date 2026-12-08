from enum import Enum
from typing import Any
from pydantic import BaseModel, Field, ConfigDict

class Modality(str, Enum):
    TEXT = "text"
    IMAGE = "image"
    AUDIO = "audio"
    DOCUMENT = "document"
    VIDEO = "video"
    MIXED = "mixed"

class Complexity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    VERY_HIGH = "very_high"

class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"

class Component(str, Enum):
    ASSESS = "assessment"
    CONFIDENCE = "confidence"
    ESCALATION = "escalation"
    OUTPUT = "final_response"
    INPUT_NORMALIZER = "input_normalizer"
    VISION = "vision"
    AUDIO = "audio"
    DOCUMENT_PARSER = "document_parser"
    RETRIEVAL = "retrieval"
    REASONER = "reasoner"
    TOOL_AGENT = "tool_agent"
    VERIFIER = "verifier"

class Attachment(BaseModel):
    model_config = ConfigDict(extra="forbid")
    filename: str
    media_type: str
    kind: str | None = None
    size_bytes: int | None = Field(default=None, ge=0)

class RouteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    request_id: str | None = None
    prompt: str = Field(min_length=1, max_length=100_000)
    attachments: list[Attachment] = Field(default_factory=list)
    require_retrieval: bool | None = None
    require_tools: bool | None = None
    require_verification: bool | None = None
    latency_preference: str = "balanced"
    cost_preference: str = "balanced"

class Assessment(BaseModel):
    modalities: list[Modality]
    primary_modality: Modality
    complexity_score: int = Field(ge=0, le=100)
    complexity: Complexity
    risk: RiskLevel
    requires_retrieval: bool
    requires_tools: bool
    requires_verification: bool
    rationale: list[str]

class PlanNode(BaseModel):
    id: str
    component: Component
    depends_on: list[str] = Field(default_factory=list)
    config: dict[str, Any] = Field(default_factory=dict)

class RoutePlan(BaseModel):
    request_id: str
    assessment: Assessment
    nodes: list[PlanNode]
    estimated_cost_class: str
    estimated_latency_class: str
    confidence_estimate: float = Field(ge=0, le=1)
    explanation: list[str]

class NodeResult(BaseModel):
    node_id: str
    component: Component
    status: str
    output: Any = None
    error: str | None = None
    duration_ms: float = 0

class ExecutionResult(BaseModel):
    request_id: str
    status: str
    results: list[NodeResult]
    total_duration_ms: float
