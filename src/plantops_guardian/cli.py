"""Command-line interface for reproducible demos and operations review."""

from __future__ import annotations

import argparse
from pathlib import Path

from plantops_guardian.models import IncidentRequest
from plantops_guardian.workflow import run_incident


ROOT = Path(__file__).resolve().parents[2]


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="plantops", description="PlantOps Guardian industrial incident copilot")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("demo", "diagnose"):
        item = sub.add_parser(name)
        item.add_argument("--asset", default="P-101")
        item.add_argument("--data-dir", default=str(ROOT / "data"))
        item.add_argument("--output-dir", default=str(ROOT / "demo_output"))
        item.add_argument("--provider", choices=("auto", "offline", "openai", "groq"), default="offline")
        item.add_argument(
            "--approval-mode",
            choices=("interrupt", "auto_reject", "auto_approve"),
            default="auto_approve" if name == "demo" else "interrupt",
        )
        item.add_argument(
            "--question",
            default="Diagnose the abnormal condition, assess whether operation can continue, and recommend safe next actions.",
        )
    sub.add_parser("mcp", help="start the read-only MCP server")
    return parser


def main() -> None:
    args = _parser().parse_args()
    if args.command == "mcp":
        from plantops_guardian.mcp.server import main as mcp_main

        mcp_main()
        return
    request = IncidentRequest(
        asset_id=args.asset,
        question=args.question,
        data_dir=args.data_dir,
        output_dir=args.output_dir,
        provider=args.provider,
        approval_mode=args.approval_mode,
    )
    result, _ = run_incident(request)
    if "__interrupt__" in result:
        print("Human approval required. Preliminary report:", result.get("report_path"))
        print("Interrupt payload:", result["__interrupt__"])
        raise SystemExit(2)
    review = result["review"]
    print("PlantOps Guardian incident analysis complete")
    print(f"Asset: {args.asset}")
    print(f"Risk: {review.risk_level}")
    print(f"Safe to continue: {review.safe_to_continue_operation}")
    print(f"Confidence: {review.confidence:.1%}")
    print(f"Work order: {result['work_order'].status} ({result['work_order'].priority})")
    print(f"Report: {result['report_path']}")
    print(f"JSON: {result['json_path']}")


if __name__ == "__main__":
    main()
