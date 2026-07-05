"""Human-readable and machine-readable incident reports."""

from __future__ import annotations

from datetime import datetime
import json
import os
from pathlib import Path
import tempfile
from typing import Any

from plantops_guardian.data_service import PlantDataService
from plantops_guardian.models import PlantOpsState

_cache_root = Path(tempfile.gettempdir()) / "plantops_guardian_cache"
_cache_root.mkdir(parents=True, exist_ok=True)
_mpl_cache = _cache_root / "matplotlib"
_xdg_cache = _cache_root / "xdg"
_mpl_cache.mkdir(parents=True, exist_ok=True)
_xdg_cache.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("MPLCONFIGDIR", str(_mpl_cache))
os.environ.setdefault("XDG_CACHE_HOME", str(_xdg_cache))


def _serialise(value: Any) -> Any:
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")
    if isinstance(value, dict):
        return {key: _serialise(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_serialise(item) for item in value]
    return value


def save_telemetry_chart(service: PlantDataService, asset_id: str, output_dir: Path) -> str:
    import matplotlib

    matplotlib.use("Agg", force=True)
    import matplotlib.pyplot as plt

    frame = service.get_telemetry(asset_id)
    sensors = [column for column in frame.columns if column not in {"timestamp", "asset_id"}]
    figure, axes = plt.subplots(len(sensors), 1, figsize=(10, 2.2 * len(sensors)), sharex=True)
    if len(sensors) == 1:
        axes = [axes]
    thresholds = service.thresholds()["sensors"]
    for axis, sensor in zip(axes, sensors, strict=True):
        axis.plot(frame["timestamp"], frame[sensor], color="#176B87", linewidth=2)
        if sensor in thresholds:
            axis.axhline(thresholds[sensor]["warning"], color="#F4A261", linestyle="--", label="warning")
            axis.axhline(thresholds[sensor]["alarm"], color="#D62828", linestyle="--", label="alarm")
        axis.set_ylabel(sensor.replace("_", " "))
        axis.grid(alpha=0.25)
    axes[0].legend(loc="upper left", ncol=2)
    axes[-1].set_xlabel("Timestamp")
    figure.suptitle(f"PlantOps Guardian - {asset_id} telemetry", fontweight="bold")
    figure.tight_layout()
    path = output_dir / "telemetry.png"
    figure.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(figure)
    return str(path)


def write_reports(state: PlantOpsState) -> tuple[str, str]:
    request = state["request"]
    output_dir = Path(request.output_dir).expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    service = PlantDataService(Path(request.data_dir))
    chart_path = save_telemetry_chart(service, request.asset_id, output_dir)
    specialist_results = [state[key] for key in ("telemetry_result", "maintenance_result", "safety_result")]
    root_causes = state.get("root_causes", [])
    review = state.get("review")
    work_order = state.get("work_order")
    lines = [
        "# PlantOps Guardian Incident Report",
        "",
        f"**Generated:** {datetime.now().isoformat(timespec='seconds')}",
        f"**Asset:** {request.asset_id} - {state['asset'].get('asset_name')}",
        f"**Service:** {state['asset'].get('service')}",
        f"**Question:** {request.question}",
        "",
        "## Decision summary",
        "",
        f"- Risk level: **{review.risk_level if review else 'UNKNOWN'}**",
        f"- Safe to continue operation: **{'YES' if review and review.safe_to_continue_operation else 'NO'}**",
        f"- Reviewer confidence: **{review.confidence:.1%}**" if review else "- Reviewer confidence: unavailable",
        f"- Human approval required: **{'YES' if review and review.approval_required else 'NO'}**",
        "",
        "> This system supports qualified personnel. It does not issue control commands and must not replace site procedures or engineering authority.",
        "",
        "## Ranked root causes",
        "",
    ]
    for index, cause in enumerate(root_causes, start=1):
        lines.extend(
            [
                f"{index}. **{cause.cause}** - {cause.probability:.1%}",
                f"   - {cause.rationale}",
                f"   - Linked evidence: {', '.join(cause.evidence_ids) or 'none'}",
            ]
        )
    lines.extend(["", "## Specialist findings", ""])
    for result in specialist_results:
        lines.extend([f"### {result.agent}", "", result.summary, ""])
        for finding in result.findings:
            lines.extend(
                [
                    f"- **[{finding.severity}] {finding.title}** (`{finding.finding_id}`)",
                    f"  - {finding.description}",
                    f"  - Recommendation: {finding.recommendation}",
                    f"  - Confidence: {finding.confidence:.1%}",
                ]
            )
            for evidence in finding.evidence:
                lines.append(f"  - Evidence: {evidence.source} - {evidence.detail}")
        lines.append("")
    lines.extend(["## Skeptical review", "", review.rationale if review else "Review unavailable.", ""])
    if review and review.contradictions:
        lines.append("Unresolved contradictions:")
        lines.extend([f"- {item}" for item in review.contradictions])
        lines.append("")
    lines.extend(["## Work-order gate", ""])
    if work_order:
        lines.extend(
            [
                f"- Status: **{work_order.status}**",
                f"- Priority: **{work_order.priority}**",
                f"- Title: {work_order.title}",
                f"- Isolation required: {'Yes' if work_order.isolation_required else 'No'}",
                "- Proposed actions:",
            ]
        )
        lines.extend([f"  {index}. {action}" for index, action in enumerate(work_order.actions, start=1)])
    else:
        lines.append("No work order was created; the workflow is awaiting or did not receive human approval.")
    lines.extend(["", "## Agent trace", ""])
    lines.extend([f"{index}. {item}" for index, item in enumerate(state.get("trace", []), start=1)])
    lines.extend(["", f"Telemetry chart: `{Path(chart_path).name}`", ""])
    report_path = output_dir / "incident_report.md"
    report_path.write_text("\n".join(lines), encoding="utf-8")
    json_path = output_dir / "incident_report.json"
    json_path.write_text(json.dumps(_serialise(dict(state)), indent=2, default=str), encoding="utf-8")
    return str(report_path), str(json_path)
