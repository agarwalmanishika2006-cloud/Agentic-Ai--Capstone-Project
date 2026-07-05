"""Run deterministic acceptance scenarios used in the capstone evidence."""

from __future__ import annotations

from pathlib import Path
import tempfile

import yaml

from plantops_guardian.models import IncidentRequest
from plantops_guardian.workflow import run_incident

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    cases = yaml.safe_load((ROOT / "evals" / "scenarios.yaml").read_text())["scenarios"]
    passed = 0
    with tempfile.TemporaryDirectory(prefix="plantops_evals_") as temp:
        for case in cases:
            request = IncidentRequest(
                asset_id=case["asset_id"],
                data_dir=str(ROOT / "data"),
                output_dir=str(Path(temp) / case["id"]),
                provider="offline",
                approval_mode=case.get("approval_mode", "auto_reject"),
            )
            result, _ = run_incident(request, thread_id=case["id"])
            checks = []
            if "expected_risk" in case:
                checks.append(result["review"].risk_level in case["expected_risk"])
            if "expected_top_cause" in case:
                checks.append(result["root_causes"][0].cause == case["expected_top_cause"])
            if "expected_continue" in case:
                checks.append(result["review"].safe_to_continue_operation is case["expected_continue"])
            if "minimum_evidence_coverage" in case:
                checks.append(result["review"].evidence_coverage >= case["minimum_evidence_coverage"])
            if "expected_work_order_status" in case:
                checks.append(result["work_order"].status == case["expected_work_order_status"])
            ok = all(checks)
            passed += int(ok)
            print(f"{'PASS' if ok else 'FAIL'} {case['id']}")
    print(f"{passed}/{len(cases)} scenarios passed")
    raise SystemExit(0 if passed == len(cases) else 1)


if __name__ == "__main__":
    main()
