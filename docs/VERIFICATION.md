# Verification record

Verified on 4 July 2026 using Python 3.13.5 on macOS.

## Automated tests

    17 passed
    Overall source coverage: 82%

Coverage includes the specialist agents, parallel LangGraph workflow, retry fallback, approval and rejection paths, a true LangGraph interrupt, report generation, Streamlit application execution and a real stdio MCP session.

## Scenario evaluations

    PASS abnormal_pump_detected
    PASS normal_standby_not_escalated
    PASS evidence_has_three_sources
    PASS human_gate_rejects
    PASS human_gate_approves
    5/5 scenarios passed

## MCP protocol

The smoke test starts the MCP server as a subprocess, negotiates a client session, lists four tools and calls get_asset_profile for P-101.

## Static quality

    Ruff: All checks passed

## End-to-end demo

    Asset: P-101
    Risk: CRITICAL
    Safe to continue: False
    Reviewer confidence: 80.5%
    Work order: APPROVED (P1, explicit demo approval)
    Leading hypothesis: Bearing degradation (72.1%)

The generated Markdown, JSON and PNG artifacts were inspected. The chart shows warning/alarm limits and the time-correlated vibration, temperature and motor-current rise.

## UI verification

Streamlit's supported AppTest executed the dashboard and clicked Run multi-agent diagnosis. It returned:

    Risk: CRITICAL
    Confidence: 80%
    Continue operation: NO
    Work order: REJECTED
    Exceptions: 0

The rejected result is expected because the dashboard defaults to the safer human decision.
