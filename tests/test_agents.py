from plantops_guardian.agents import (
    CriticAgent,
    MaintenanceAgent,
    RootCauseAgent,
    SafetyAgent,
    TelemetryAgent,
    WorkOrderAgent,
)


def specialist_results(service, offline, asset="P-101"):
    telemetry = TelemetryAgent(service, offline).run(asset)
    maintenance = MaintenanceAgent(service, offline).run(asset)
    safety = SafetyAgent(service, offline).run(service.get_asset(asset), "diagnose vibration")
    return telemetry, maintenance, safety


def test_telemetry_agent_detects_developing_alarm(service, offline):
    result = TelemetryAgent(service, offline).run("P-101")
    titles = " ".join(item.title.lower() for item in result.findings)
    assert "vibration" in titles
    assert "temperature" in titles
    assert result.metrics["vibration_mm_s"]["status"] == "ALARM"


def test_normal_standby_pump_has_no_alarm(service, offline):
    result = TelemetryAgent(service, offline).run("P-102")
    assert all(item.severity not in {"HIGH", "CRITICAL"} for item in result.findings)


def test_maintenance_agent_finds_overdue_and_repeated_work(service, offline):
    result = MaintenanceAgent(service, offline).run("P-101")
    assert result.metrics["overdue_open_items"] == 2
    assert any("Repeated failure mode" in item.title for item in result.findings)


def test_safety_agent_retrieves_mandatory_instructions(service, offline):
    result = SafetyAgent(service, offline).run(service.get_asset("P-101"), "high vibration")
    assert result.metrics["retrieved_sections"]
    assert any("must" in item.description.lower() or "shall" in item.description.lower() for item in result.findings)


def test_root_cause_agent_ranks_bearing_degradation(service, offline):
    telemetry, maintenance, safety = specialist_results(service, offline)
    causes = RootCauseAgent(service).run(telemetry, maintenance, safety)
    assert causes[0].cause == "Bearing degradation"
    assert abs(sum(item.probability for item in causes) - 1.0) < 1e-9


def test_critic_blocks_continued_operation_for_alarm(service, offline):
    results = specialist_results(service, offline)
    causes = RootCauseAgent(service).run(*results)
    _, review = CriticAgent().run(list(results), causes)
    assert review.approval_required
    assert not review.safe_to_continue_operation
    assert review.risk_level in {"HIGH", "CRITICAL"}


def test_work_order_status_follows_human_decision(service, offline):
    results = specialist_results(service, offline)
    causes = RootCauseAgent(service).run(*results)
    _, review = CriticAgent().run(list(results), causes)
    approved = WorkOrderAgent().run("P-101", review, causes, {"approved": True, "note": "Shift manager"})
    rejected = WorkOrderAgent().run("P-101", review, causes, {"approved": False, "note": "More evidence"})
    assert approved.status == "APPROVED"
    assert rejected.status == "REJECTED"

