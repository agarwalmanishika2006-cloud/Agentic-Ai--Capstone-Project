"""Telemetry specialist: robust anomaly and trend analysis."""

from __future__ import annotations

import hashlib

import numpy as np

from plantops_guardian.data_service import PlantDataService
from plantops_guardian.llm import NarrativeModel
from plantops_guardian.models import AgentResult, Evidence, Finding


def _id(text: str) -> str:
    return "TEL-" + hashlib.sha1(text.encode()).hexdigest()[:7].upper()


class TelemetryAgent:
    name = "telemetry_agent"

    def __init__(self, service: PlantDataService, narrative: NarrativeModel) -> None:
        self.service = service
        self.narrative = narrative

    def run(self, asset_id: str) -> AgentResult:
        data = self.service.get_telemetry(asset_id)
        config = self.service.thresholds()["sensors"]
        findings: list[Finding] = []
        metrics: dict[str, dict] = {}
        sensor_columns = [column for column in data.columns if column not in {"timestamp", "asset_id"}]
        labels = {
            "vibration_mm_s": "Vibration",
            "bearing_temp_c": "Bearing temperature",
            "discharge_pressure_bar": "Discharge pressure",
            "motor_current_a": "Motor current",
        }
        for sensor in sensor_columns:
            if sensor not in config:
                continue
            values = data[sensor].astype(float).to_numpy()
            baseline = values[: max(8, int(len(values) * 0.6))]
            median = float(np.median(baseline))
            mad = float(np.median(np.abs(baseline - median)))
            robust_z = float(0.6745 * (values[-1] - median) / max(mad, 1.0e-6))
            window = min(12, len(values))
            slope = float(np.polyfit(np.arange(window), values[-window:], 1)[0])
            warning = float(config[sensor]["warning"])
            alarm = float(config[sensor]["alarm"])
            current = float(values[-1])
            status = "ALARM" if current >= alarm else "WARNING" if current >= warning else "NORMAL"
            metrics[sensor] = {
                "current": current,
                "unit": config[sensor]["unit"],
                "baseline_median": median,
                "robust_z": robust_z,
                "recent_slope_per_sample": slope,
                "warning": warning,
                "alarm": alarm,
                "status": status,
            }
            if status != "NORMAL" or robust_z >= 3.5:
                severity = "CRITICAL" if status == "ALARM" and robust_z >= 6 else "HIGH" if status == "ALARM" else "MEDIUM"
                displayed_status = status.lower() if status != "NORMAL" else "statistical anomaly"
                detail = (
                    f"Latest {sensor} is {current:.2f} {config[sensor]['unit']}; "
                    f"baseline median {median:.2f}, robust z-score {robust_z:.2f}, "
                    f"alarm limit {alarm:.2f}."
                )
                findings.append(
                    Finding(
                        finding_id=_id(sensor),
                        agent=self.name,
                        severity=severity,
                        title=f"{labels.get(sensor, sensor.replace('_', ' ').title())} {displayed_status}",
                        description=detail,
                        evidence=[
                            Evidence(
                                source="sensor_readings.csv",
                                detail=f"Latest sample for {asset_id}",
                                timestamp=str(data.iloc[-1]["timestamp"]),
                                value=current,
                                unit=config[sensor]["unit"],
                            )
                        ],
                        recommendation="Correlate this signal with maintenance history and the applicable SOP before intervention.",
                        confidence=min(0.99, 0.65 + min(abs(robust_z), 10) * 0.03),
                    )
                )
        fallback = (
            f"Analysed {len(data)} timestamped samples for {asset_id}. "
            f"Detected {len(findings)} abnormal signal(s): "
            + (", ".join(item.title for item in findings) if findings else "none")
            + "."
        )
        summary = self.narrative.explain(self.name, {"asset_id": asset_id, "metrics": metrics}, fallback)
        return AgentResult(agent=self.name, status="SUCCESS", summary=summary, findings=findings, metrics=metrics)
