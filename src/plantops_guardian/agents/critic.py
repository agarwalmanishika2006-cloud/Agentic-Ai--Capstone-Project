"""Skeptical reviewer that checks evidence, contradictions and operating risk."""

from __future__ import annotations

from plantops_guardian.models import AgentResult, Finding, ReviewDecision, RootCause


SEVERITY_ORDER = {"INFO": 0, "LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}


class CriticAgent:
    name = "skeptical_reviewer"

    def run(
        self,
        specialist_results: list[AgentResult],
        causes: list[RootCause],
    ) -> tuple[AgentResult, ReviewDecision]:
        findings: list[Finding] = [item for result in specialist_results for item in result.findings]
        sources = {evidence.source for item in findings for evidence in item.evidence}
        max_severity = max((SEVERITY_ORDER[item.severity] for item in findings), default=0)
        risk_level = next(name for name, value in SEVERITY_ORDER.items() if value == max_severity)
        top = causes[0] if causes else None
        contradictions: list[str] = []
        if top and not top.evidence_ids:
            contradictions.append("The highest-ranked cause has no directly linked finding ID.")
        failed_agents = [result.agent for result in specialist_results if result.status in {"FAILED", "DEGRADED"}]
        if failed_agents:
            contradictions.append("Incomplete specialist evidence: " + ", ".join(failed_agents))
        evidence_coverage = min(1.0, len(sources) / 3.0)
        confidence = min(0.95, (top.probability if top else 0.0) * 0.7 + evidence_coverage * 0.3)
        if contradictions:
            confidence *= 0.75
        active_alarm = any(
            item.agent == "telemetry_agent" and item.severity in {"HIGH", "CRITICAL"}
            for item in findings
        )
        mandatory_stop = active_alarm and any(
            item.agent == "safety_sop_agent"
            and any(term in item.description.lower() for term in ("trip", "isolate", "do not operate"))
            for item in findings
        )
        safe_to_continue = max_severity < SEVERITY_ORDER["HIGH"] and not mandatory_stop
        approval_required = not safe_to_continue or confidence < 0.7
        rationale = (
            f"Reviewed {len(findings)} findings from {len(specialist_results)} specialists and "
            f"{len(sources)} independent source(s). Risk is {risk_level}; "
            f"continued operation is {'supported' if safe_to_continue else 'not supported'} by available evidence."
        )
        review = ReviewDecision(
            risk_level=risk_level,
            confidence=round(confidence, 4),
            evidence_coverage=round(evidence_coverage, 4),
            contradictions=contradictions,
            approval_required=approval_required,
            safe_to_continue_operation=safe_to_continue,
            rationale=rationale,
        )
        result = AgentResult(
            agent=self.name,
            status="DEGRADED" if contradictions else "SUCCESS",
            summary=rationale,
            findings=[],
            metrics={"review": review.model_dump()},
        )
        return result, review
