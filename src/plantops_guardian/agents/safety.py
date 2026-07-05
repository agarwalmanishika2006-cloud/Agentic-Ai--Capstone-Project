"""SOP retrieval and safety-limit specialist."""

from __future__ import annotations

import hashlib

from plantops_guardian.data_service import PlantDataService
from plantops_guardian.llm import NarrativeModel
from plantops_guardian.models import AgentResult, Evidence, Finding


class SafetyAgent:
    name = "safety_sop_agent"

    def __init__(self, service: PlantDataService, narrative: NarrativeModel) -> None:
        self.service = service
        self.narrative = narrative

    def run(self, asset: dict, question: str) -> AgentResult:
        query = f"{asset.get('asset_type', '')} {asset.get('service', '')} vibration temperature isolation shutdown {question}"
        hits = self.service.search_manuals(query, limit=6)
        findings: list[Finding] = []
        for hit in hits:
            text_lower = hit["text"].lower()
            if any(term in text_lower for term in ("shall", "must", "trip", "isolate", "do not")):
                token = hashlib.sha1((hit["source"] + str(hit["section"])).encode()).hexdigest()[:7].upper()
                findings.append(
                    Finding(
                        finding_id=f"SOP-{token}",
                        agent=self.name,
                        severity="INFO",
                        title=f"Mandatory instruction from {hit['source']}",
                        description=hit["text"],
                        evidence=[Evidence(source=hit["source"], detail=f"Retrieved section {hit['section']}")],
                        recommendation="Treat this instruction as a constraint on the final response; obtain site-authorized approval before field action.",
                        confidence=min(0.99, 0.75 + 0.2 * hit["score"]),
                    )
                )
        metrics = {"query": query, "retrieved_sections": hits}
        fallback = f"Retrieved {len(hits)} SOP section(s), including {len(findings)} mandatory instruction(s)."
        summary = self.narrative.explain(self.name, metrics, fallback)
        return AgentResult(agent=self.name, status="SUCCESS", summary=summary, findings=findings, metrics=metrics)
