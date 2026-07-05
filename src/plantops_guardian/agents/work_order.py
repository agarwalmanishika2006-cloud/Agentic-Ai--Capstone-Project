"""Creates a draft work order only after human approval."""

from __future__ import annotations

from plantops_guardian.models import ReviewDecision, RootCause, WorkOrderDraft


class WorkOrderAgent:
    name = "work_order_agent"

    def run(
        self,
        asset_id: str,
        review: ReviewDecision,
        causes: list[RootCause],
        approval: dict,
    ) -> WorkOrderDraft:
        approved = bool(approval.get("approved"))
        top = causes[0] if causes else None
        priority = "P1" if review.risk_level == "CRITICAL" else "P2" if review.risk_level == "HIGH" else "P3"
        cause_name = top.cause if top else "unconfirmed abnormal condition"
        return WorkOrderDraft(
            asset_id=asset_id,
            priority=priority,
            title=f"Inspect {asset_id} for {cause_name}",
            status="APPROVED" if approved else "REJECTED",
            isolation_required=review.risk_level in {"HIGH", "CRITICAL"},
            actions=[
                "Transfer the asset to a safe operating state under the site operating authority.",
                "Apply the site lockout/tagout procedure before physical inspection.",
                "Inspect bearings, lubrication condition, alignment and coupling condition.",
                "Record as-found vibration, temperature and lubricant observations.",
                "Do not return the asset to service until acceptance checks are signed off.",
            ],
            evidence=(top.evidence_ids if top else []),
            estimated_downtime_hours=4.0 if priority == "P1" else 2.0,
            approval_note=str(approval.get("note", "No approval note supplied")),
        )

