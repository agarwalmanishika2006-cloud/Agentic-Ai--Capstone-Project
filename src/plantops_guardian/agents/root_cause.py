"""Evidence-fusion agent that ranks configured failure hypotheses."""

from __future__ import annotations

import math

from plantops_guardian.data_service import PlantDataService
from plantops_guardian.models import AgentResult, RootCause


class RootCauseAgent:
    name = "root_cause_agent"

    def __init__(self, service: PlantDataService) -> None:
        self.service = service

    def run(
        self,
        telemetry: AgentResult,
        maintenance: AgentResult,
        safety: AgentResult,
    ) -> list[RootCause]:
        modes = self.service.failure_modes()["failure_modes"]
        searchable = " ".join(
            [telemetry.summary, maintenance.summary, safety.summary]
            + [f"{item.title} {item.description}" for result in (telemetry, maintenance, safety) for item in result.findings]
        ).lower()
        evidence = {
            word
            for word in searchable.replace("_", " ").replace("-", " ").split()
            if len(word) > 2
        }
        raw: list[tuple[dict, float, list[str]]] = []
        all_findings = [item for result in (telemetry, maintenance, safety) for item in result.findings]
        for mode in modes:
            matched_terms = [term for term in mode["evidence_terms"] if all(word in evidence for word in term.lower().split())]
            score = float(mode["prior"]) + sum(float(mode["term_weight"]) for _ in matched_terms)
            matched_ids = [
                item.finding_id
                for item in all_findings
                if any(term.lower() in f"{item.title} {item.description}".lower() for term in mode["evidence_terms"])
            ]
            raw.append((mode, max(score, 0.01), sorted(set(matched_ids))))
        denominator = sum(math.exp(item[1]) for item in raw)
        ranked = [
            RootCause(
                cause=mode["name"],
                probability=math.exp(score) / denominator,
                rationale=(
                    f"Matched configured evidence terms: {', '.join(matched_terms) if matched_terms else 'none'}; "
                    f"prior={mode['prior']}, evidence score={score:.2f}."
                ),
                evidence_ids=ids,
            )
            for mode, score, ids in raw
            for matched_terms in [[term for term in mode["evidence_terms"] if term.lower() in searchable]]
        ]
        return sorted(ranked, key=lambda item: item.probability, reverse=True)

