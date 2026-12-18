"""Pydantic v2 request and response schemas for OpsTwin AI."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, EmailStr, Field


# --- Auth & Users ---
class RegisterRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=8, max_length=128)
    organization_name: str | None = Field(default=None, max_length=120)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserOut(BaseModel):
    id: int
    organization_id: int
    email: str
    full_name: str
    role: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class UpdateUserRoleRequest(BaseModel):
    role: Literal["admin", "operator", "viewer"]


# --- Projects & Services ---
class ProjectOut(BaseModel):
    id: int
    organization_id: int
    name: str
    slug: str
    environment: str
    description: str
    cpu_hourly_rate_usd: float
    mem_gb_hourly_rate_usd: float
    created_at: datetime

    model_config = {"from_attributes": True}


class UpdateCostRatesRequest(BaseModel):
    cpu_hourly_rate_usd: float = Field(ge=0.0, le=100.0)
    mem_gb_hourly_rate_usd: float = Field(ge=0.0, le=100.0)


class ServiceCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    slug: str = Field(min_length=2, max_length=120, pattern=r"^[a-z0-9-]+$")
    service_type: Literal["frontend", "api", "worker", "database"]
    base_url: str = Field(min_length=8, max_length=500)
    health_endpoint: str = Field(default="/health", max_length=200)
    metrics_endpoint: str = Field(default="/metrics", max_length=200)
    latency_threshold_ms: float = Field(default=400.0, ge=10.0, le=30000.0)
    error_rate_threshold_pct: float = Field(default=5.0, ge=0.1, le=100.0)
    cpu_threshold_pct: float = Field(default=85.0, ge=5.0, le=100.0)


class ServiceThresholdUpdateRequest(BaseModel):
    latency_threshold_ms: float = Field(ge=10.0, le=30000.0)
    error_rate_threshold_pct: float = Field(ge=0.1, le=100.0)
    cpu_threshold_pct: float = Field(ge=5.0, le=100.0)


class ServiceOut(BaseModel):
    id: int
    project_id: int
    name: str
    slug: str
    service_type: str
    base_url: str
    health_endpoint: str
    metrics_endpoint: str
    is_lab_service: bool
    simulation_allowed: bool
    recovery_allowed: bool
    status: str
    latency_threshold_ms: float
    error_rate_threshold_pct: float
    cpu_threshold_pct: float
    last_checked_at: datetime | None
    metadata_json: dict[str, Any]

    model_config = {"from_attributes": True}


class DependencyCreateRequest(BaseModel):
    source_service_id: int
    target_service_id: int
    dependency_type: Literal["http", "sql_http", "queue", "grpc"] = "http"
    criticality: Literal["low", "medium", "high", "critical"] = "high"


# --- Monitoring ---
class MetricSampleOut(BaseModel):
    id: int
    service_id: int
    recorded_at: datetime
    is_up: bool
    http_status: int | None
    latency_ms: float | None
    error_rate_pct: float | None
    throughput_rps: float | None
    cpu_pct: float | None
    memory_mb: float | None
    uptime_seconds: float | None
    source: str
    raw_error: str | None

    model_config = {"from_attributes": True}


class AlertOut(BaseModel):
    id: int
    service_id: int
    alert_type: str
    severity: str
    status: str
    title: str
    description: str
    metric_name: str
    observed_value: float | None
    baseline_value: float | None
    z_score: float | None
    confidence: float | None
    evidence_json: dict[str, Any]
    created_at: datetime
    resolved_at: datetime | None

    model_config = {"from_attributes": True}


# --- Incidents & Multi-Agent AI ---
class IncidentCreateRequest(BaseModel):
    service_id: int
    title: str = Field(min_length=4, max_length=240)
    severity: Literal["low", "medium", "high", "critical"] = "high"
    summary: str = Field(default="", max_length=2000)
    is_simulation_related: bool = False


class AgentStructuredOutput(BaseModel):
    agent_name: str
    incident_summary: str
    supporting_evidence: list[str]
    probable_root_cause: str
    alternative_explanations: list[str]
    affected_services: list[str]
    confidence: float = Field(ge=0.0, le=1.0)
    uncertainty_notes: str
    recommended_action: str
    verification_criteria: list[str]
    details: dict[str, Any] = Field(default_factory=dict)


class AgentRunOut(BaseModel):
    id: int
    incident_id: int
    agent_name: str
    execution_mode: str
    model_used: str
    status: str
    duration_ms: float
    confidence: float
    output_json: dict[str, Any]
    error_message: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class IncidentOut(BaseModel):
    id: int
    project_id: int
    service_id: int
    title: str
    severity: str
    status: str
    summary: str
    probable_root_cause: str
    recommended_action: str
    affected_services_json: list[str]
    investigation_mode: str
    is_simulation_related: bool
    opened_at: datetime
    resolved_at: datetime | None

    model_config = {"from_attributes": True}


# --- Simulations ---
class SimulationStartRequest(BaseModel):
    service_id: int
    fault_type: Literal["latency_delay", "http_503", "unavailable", "cpu_pressure"]
    intensity: float = Field(default=1.5, ge=0.1, le=5.0)
    duration_seconds: int = Field(default=45, ge=5, le=180)
    notes: str = Field(default="", max_length=500)


class SimulationRunOut(BaseModel):
    id: int
    project_id: int
    service_id: int
    triggered_by: int
    fault_type: str
    intensity: float
    duration_seconds: int
    status: str
    started_at: datetime
    expires_at: datetime
    ended_at: datetime | None
    baseline_snapshot_json: dict[str, Any]
    during_snapshot_json: dict[str, Any]
    post_recovery_snapshot_json: dict[str, Any]
    notes: str

    model_config = {"from_attributes": True}


# --- Recovery ---
class RecoveryProposalRequest(BaseModel):
    service_id: int
    incident_id: int | None = None
    action_type: Literal[
        "disable_simulated_fault",
        "reset_lab_service",
        "rerun_health_check",
        "recommend_rollback",
    ]
    reason: str = Field(min_length=5, max_length=1000)
    rollback_plan: str = Field(min_length=5, max_length=1000)


class RecoveryDecisionRequest(BaseModel):
    decision: Literal["approved", "rejected"]
    comment: str = Field(default="", max_length=500)
