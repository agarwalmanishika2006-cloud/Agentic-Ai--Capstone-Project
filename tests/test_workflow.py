from pathlib import Path

from plantops_guardian.models import IncidentRequest
from plantops_guardian.workflow import run_incident


def request(root: Path, tmp_path: Path, approval: str) -> IncidentRequest:
    return IncidentRequest(
        asset_id="P-101",
        data_dir=str(root / "data"),
        output_dir=str(tmp_path),
        provider="offline",
        approval_mode=approval,
    )


def test_complete_workflow_writes_evidence_report(root, tmp_path):
    result, _ = run_incident(request(root, tmp_path, "auto_approve"), thread_id="approved-test")
    assert result["work_order"].status == "APPROVED"
    assert Path(result["report_path"]).is_file()
    assert Path(result["json_path"]).is_file()
    assert (tmp_path / "telemetry.png").is_file()
    report = Path(result["report_path"]).read_text(encoding="utf-8")
    assert "Skeptical review" in report
    assert "Human approval required" in report


def test_rejection_does_not_create_approved_order(root, tmp_path):
    result, _ = run_incident(request(root, tmp_path, "auto_reject"), thread_id="rejected-test")
    assert result["work_order"].status == "REJECTED"
    assert "no external system was modified" in " ".join(result["trace"])


def test_interrupt_mode_pauses_before_work_order(root, tmp_path):
    result, _ = run_incident(request(root, tmp_path, "interrupt"), thread_id="interrupt-test")
    assert "__interrupt__" in result
    assert "work_order" not in result
    assert Path(result["report_path"]).is_file()

