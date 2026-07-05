"""Maintenance-history specialist."""

from __future__ import annotations

from datetime import datetime
import hashlib

import pandas as pd

from plantops_guardian.data_service import PlantDataService
from plantops_guardian.llm import NarrativeModel
from plantops_guardian.models import AgentResult, Evidence, Finding


class MaintenanceAgent:
    name = "maintenance_agent"

    def __init__(self, service: PlantDataService, narrative: NarrativeModel) -> None:
        self.service = service
        self.narrative = narrative

    def run(self, asset_id: str) -> AgentResult:
        history = self.service.get_maintenance(asset_id)
        findings: list[Finding] = []
        now = pd.Timestamp(datetime.now().date())
        overdue = history.loc[(history["status"] != "CLOSED") & (history["next_due_date"] < now)]
        for _, row in overdue.iterrows():
            days = int((now - row["next_due_date"]).days)
            token = hashlib.sha1(str(row["work_order_id"]).encode()).hexdigest()[:7].upper()
            findings.append(
                Finding(
                    finding_id=f"MNT-{token}",
                    agent=self.name,
                    severity="HIGH" if days > 30 else "MEDIUM",
                    title=f"Overdue maintenance: {row['failure_mode']}",
                    description=f"Work order {row['work_order_id']} is {days} days overdue and remains {row['status']}.",
                    evidence=[
                        Evidence(
                            source="maintenance_history.csv",
                            detail=f"{row['description']} | technician note: {row['technician_note']}",
                            timestamp=str(row["event_date"].date()),
                        )
                    ],
                    recommendation="Review the overdue work scope before restarting or extending operation.",
                    confidence=0.96,
                )
            )
        repeated = history["failure_mode"].dropna().value_counts()
        repeated_modes = repeated[repeated >= 2].to_dict()
        for mode, count in repeated_modes.items():
            token = hashlib.sha1(str(mode).encode()).hexdigest()[:7].upper()
            findings.append(
                Finding(
                    finding_id=f"MNT-{token}",
                    agent=self.name,
                    severity="MEDIUM",
                    title=f"Repeated failure mode: {mode}",
                    description=f"The same failure mode appears in {count} maintenance records.",
                    evidence=[Evidence(source="maintenance_history.csv", detail=f"{count} records tagged {mode}")],
                    recommendation="Check whether prior corrective work addressed the physical root cause rather than only the symptom.",
                    confidence=0.9,
                )
            )
        metrics = {
            "records": int(len(history)),
            "overdue_open_items": int(len(overdue)),
            "repeated_failure_modes": repeated_modes,
        }
        fallback = f"Reviewed {len(history)} maintenance records; found {len(overdue)} overdue open item(s)."
        summary = self.narrative.explain(self.name, metrics, fallback)
        return AgentResult(agent=self.name, status="SUCCESS", summary=summary, findings=findings, metrics=metrics)

