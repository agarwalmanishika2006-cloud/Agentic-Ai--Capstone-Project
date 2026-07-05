"""Typed contracts shared by agents, reports and tools."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Any, Literal, TypedDict
import operator

from pydantic import BaseModel, Field


Severity = Literal["INFO", "LOW", "MEDIUM", "HIGH", "CRITICAL"]
AgentStatus = Literal["SUCCESS", "DEGRADED", "FAILED", "SKIPPED"]


class Evidence(BaseModel):
    source: str
    detail: str
    timestamp: str | None = None
    value: float | str | None = None
    unit: str | None = None


class Finding(BaseModel):
    finding_id: str
    agent: str
    severity: Severity
    title: str
    description: str
    evidence: list[Evidence] = Field(default_factory=list)
    recommendation: str
    confidence: float = Field(ge=0.0, le=1.0)


class AgentResult(BaseModel):
    agent: str
    status: AgentStatus
    summary: str
    findings: list[Finding] = Field(default_factory=list)
    metrics: dict[str, Any] = Field(default_factory=dict)
    attempts: int = 1
    error: str | None = None


class IncidentRequest(BaseModel):
    asset_id: str
    question: str = "Diagnose the abnormal condition and recommend safe next actions."
    data_dir: str
    output_dir: str
    provider: Literal["auto", "offline", "openai", "groq"] = "offline"
    approval_mode: Literal["interrupt", "auto_reject", "auto_approve"] = "interrupt"
    requested_at: datetime = Field(default_factory=datetime.now)


class RootCause(BaseModel):
    cause: str
    probability: float = Field(ge=0.0, le=1.0)
    rationale: str
    evidence_ids: list[str]


class ReviewDecision(BaseModel):
    risk_level: Severity
    confidence: float = Field(ge=0.0, le=1.0)
    evidence_coverage: float = Field(ge=0.0, le=1.0)
    contradictions: list[str] = Field(default_factory=list)
    approval_required: bool
    safe_to_continue_operation: bool
    rationale: str


class WorkOrderDraft(BaseModel):
    asset_id: str
    priority: Literal["P1", "P2", "P3", "P4"]
    title: str
    status: Literal["DRAFT", "APPROVED", "REJECTED"] = "DRAFT"
    isolation_required: bool
    actions: list[str]
    evidence: list[str]
    estimated_downtime_hours: float
    approval_note: str | None = None


class PlantOpsState(TypedDict, total=False):
    request: IncidentRequest
    asset: dict[str, Any]
    telemetry_result: AgentResult
    maintenance_result: AgentResult
    safety_result: AgentResult
    root_causes: list[RootCause]
    critic_result: AgentResult
    review: ReviewDecision
    approval: dict[str, Any]
    work_order: WorkOrderDraft
    report_path: str
    json_path: str
    trace: Annotated[list[str], operator.add]
    errors: Annotated[list[str], operator.add]

