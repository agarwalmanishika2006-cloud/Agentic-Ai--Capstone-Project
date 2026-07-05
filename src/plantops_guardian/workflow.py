"""LangGraph supervisor workflow for PlantOps Guardian."""

from __future__ import annotations

from pathlib import Path
import uuid

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from plantops_guardian.agents import (
    CriticAgent,
    MaintenanceAgent,
    RootCauseAgent,
    SafetyAgent,
    TelemetryAgent,
    WorkOrderAgent,
)
from plantops_guardian.data_service import PlantDataService
from plantops_guardian.llm import NarrativeModel
from plantops_guardian.models import AgentResult, IncidentRequest, PlantOpsState
from plantops_guardian.reporting import write_reports
from plantops_guardian.retry import run_with_retry


def _fallback(agent: str):
    def create(error: Exception, attempts: int) -> AgentResult:
        return AgentResult(
            agent=agent,
            status="FAILED",
            summary=f"{agent} could not complete after {attempts} attempts.",
            attempts=attempts,
            error=f"{type(error).__name__}: {error}",
        )

    return create


def supervisor_node(state: PlantOpsState) -> PlantOpsState:
    request = state["request"]
    service = PlantDataService(Path(request.data_dir))
    return {
        "asset": service.get_asset(request.asset_id),
        "trace": ["Supervisor validated the incident request and dispatched three specialists in parallel."],
    }


def telemetry_node(state: PlantOpsState) -> PlantOpsState:
    request = state["request"]
    service = PlantDataService(Path(request.data_dir))
    agent = TelemetryAgent(service, NarrativeModel(request.provider))
    result = run_with_retry(agent.name, lambda: agent.run(request.asset_id), _fallback(agent.name))
    return {"telemetry_result": result, "trace": [f"Telemetry agent finished with status {result.status}."]}


def maintenance_node(state: PlantOpsState) -> PlantOpsState:
    request = state["request"]
    service = PlantDataService(Path(request.data_dir))
    agent = MaintenanceAgent(service, NarrativeModel(request.provider))
    result = run_with_retry(agent.name, lambda: agent.run(request.asset_id), _fallback(agent.name))
    return {"maintenance_result": result, "trace": [f"Maintenance agent finished with status {result.status}."]}


def safety_node(state: PlantOpsState) -> PlantOpsState:
    request = state["request"]
    service = PlantDataService(Path(request.data_dir))
    agent = SafetyAgent(service, NarrativeModel(request.provider))
    result = run_with_retry(
        agent.name,
        lambda: agent.run(state["asset"], request.question),
        _fallback(agent.name),
    )
    return {"safety_result": result, "trace": [f"Safety/SOP agent finished with status {result.status}."]}


def root_cause_node(state: PlantOpsState) -> PlantOpsState:
    service = PlantDataService(Path(state["request"].data_dir))
    causes = RootCauseAgent(service).run(
        state["telemetry_result"], state["maintenance_result"], state["safety_result"]
    )
    return {"root_causes": causes, "trace": ["Root-cause agent fused the three evidence streams."]}


def critic_node(state: PlantOpsState) -> PlantOpsState:
    result, review = CriticAgent().run(
        [state["telemetry_result"], state["maintenance_result"], state["safety_result"]],
        state["root_causes"],
    )
    return {
        "critic_result": result,
        "review": review,
        "trace": ["Skeptical reviewer checked evidence coverage, contradictions and operating risk."],
    }


def preliminary_report_node(state: PlantOpsState) -> PlantOpsState:
    report_path, json_path = write_reports(state)
    return {
        "report_path": report_path,
        "json_path": json_path,
        "trace": ["A preliminary evidence report was written before any maintenance action."],
    }


def approval_node(state: PlantOpsState) -> PlantOpsState:
    request = state["request"]
    review = state["review"]
    if not review.approval_required:
        approval = {"approved": True, "approver": "policy_gate", "note": "No high-risk gate triggered."}
    elif request.approval_mode == "auto_approve":
        approval = {"approved": True, "approver": "demo_user", "note": "Approved in explicit demo mode."}
    elif request.approval_mode == "auto_reject":
        approval = {"approved": False, "approver": "demo_user", "note": "Rejected in explicit demo mode."}
    else:
        approval = interrupt(
            {
                "type": "work_order_approval",
                "asset_id": request.asset_id,
                "risk_level": review.risk_level,
                "safe_to_continue_operation": review.safe_to_continue_operation,
                "message": "A qualified human must approve or reject the draft work order.",
                "expected_response": {"approved": "boolean", "approver": "name", "note": "text"},
            }
        )
    return {"approval": approval, "trace": [f"Human approval gate returned approved={bool(approval.get('approved'))}."]}


def work_order_node(state: PlantOpsState) -> PlantOpsState:
    draft = WorkOrderAgent().run(
        state["request"].asset_id,
        state["review"],
        state["root_causes"],
        state["approval"],
    )
    return {
        "work_order": draft,
        "trace": [f"Work-order agent created an {draft.status.lower()} {draft.priority} draft; no external system was modified."],
    }


def final_report_node(state: PlantOpsState) -> PlantOpsState:
    message = "Final Markdown and JSON reports were written."
    report_state = dict(state)
    report_state["trace"] = [*state.get("trace", []), message]
    report_path, json_path = write_reports(report_state)
    return {
        "report_path": report_path,
        "json_path": json_path,
        "trace": [message],
    }


def build_workflow():
    builder = StateGraph(PlantOpsState)
    builder.add_node("supervisor", supervisor_node)
    builder.add_node("telemetry_agent", telemetry_node)
    builder.add_node("maintenance_agent", maintenance_node)
    builder.add_node("safety_sop_agent", safety_node)
    builder.add_node("root_cause_agent", root_cause_node)
    builder.add_node("skeptical_reviewer", critic_node)
    builder.add_node("preliminary_report", preliminary_report_node)
    builder.add_node("human_approval", approval_node)
    builder.add_node("work_order_agent", work_order_node)
    builder.add_node("final_report", final_report_node)
    builder.add_edge(START, "supervisor")
    builder.add_edge("supervisor", "telemetry_agent")
    builder.add_edge("supervisor", "maintenance_agent")
    builder.add_edge("supervisor", "safety_sop_agent")
    builder.add_edge(
        ["telemetry_agent", "maintenance_agent", "safety_sop_agent"],
        "root_cause_agent",
    )
    builder.add_edge("root_cause_agent", "skeptical_reviewer")
    builder.add_edge("skeptical_reviewer", "preliminary_report")
    builder.add_edge("preliminary_report", "human_approval")
    builder.add_edge("human_approval", "work_order_agent")
    builder.add_edge("work_order_agent", "final_report")
    builder.add_edge("final_report", END)
    return builder.compile(checkpointer=InMemorySaver())


def run_incident(request: IncidentRequest, thread_id: str | None = None) -> tuple[dict, object]:
    graph = build_workflow()
    config = {"configurable": {"thread_id": thread_id or str(uuid.uuid4())}}
    result = graph.invoke({"request": request, "trace": [], "errors": []}, config=config)
    return result, graph
