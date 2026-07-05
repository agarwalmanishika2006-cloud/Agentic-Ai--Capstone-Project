# PlantOps Guardian

PlantOps Guardian is a multi-agent incident-diagnosis and maintenance copilot for factories, power plants, refineries, mines and other asset-intensive operations. It brings sensor data, maintenance history and operating procedures into one evidence trail, challenges its own diagnosis, and stops for human approval before a maintenance work order can be accepted.

The repository contains a complete synthetic incident at a boiler-feedwater pump. It runs locally and does not need plant credentials or an LLM key.

> PlantOps is decision support, not a control system. It never sends a stop command, changes a setpoint, isolates equipment, orders parts or dispatches maintenance.

## Why this problem needs multiple agents

An equipment alarm is rarely explained by one dataset. Operators see the current signal, maintenance teams know recurring failure history, and safety engineers own the constraints on what may happen next. A single general-purpose response can easily mix these roles or skip contradictory evidence.

PlantOps separates responsibility:

| Agent | Responsibility | Cannot do |
|---|---|---|
| Supervisor | Validate the request and dispatch specialists | Diagnose the equipment itself |
| Telemetry agent | Detect robust anomalies, limit breaches and trends | Decide a root cause from one signal |
| Maintenance agent | Find overdue work and recurring failure modes | Alter maintenance records |
| Safety/SOP agent | Retrieve mandatory operating and isolation instructions | Treat a retrieved rule as proof that an event occurred |
| Root-cause agent | Rank configured hypotheses from combined evidence | Invent evidence or hide uncertainty |
| Skeptical reviewer | Challenge evidence coverage and continued-operation claims | Approve physical work |
| Work-order agent | Create an evidence-linked draft after the approval gate | Send the draft to a CMMS |

## Orchestration

The project uses a **supervisor with parallel specialists and an aggregator**. LangGraph runs telemetry, maintenance and SOP retrieval in parallel. Their outputs join at the root-cause agent, then pass through an independent critic and a human checkpoint.

```mermaid
flowchart TD
    U[Incident request] --> S[Supervisor]
    S --> T[Telemetry agent]
    S --> M[Maintenance agent]
    S --> P[Safety and SOP agent]
    T --> R[Root-cause aggregator]
    M --> R
    P --> R
    R --> C[Skeptical reviewer]
    C --> E[Preliminary evidence report]
    E --> H{Human approval}
    H -->|Approve| W[Approved work-order draft]
    H -->|Reject| X[Rejected work-order draft]
    W --> F[Final report]
    X --> F
```

The graph uses checkpointing and LangGraph's `interrupt()` for the real approval mode. Every specialist has a bounded retry and structured fallback.

## What the demo finds

Asset `P-101` develops correlated high vibration and bearing temperature. Maintenance records show an overdue oil-analysis follow-up and repeated bearing work. The SOP requires a safe-state response when alarm vibration and high bearing temperature occur together. The expected top hypothesis is bearing degradation; the system blocks an unreviewed work order.

The dataset is deterministic and clearly marked as synthetic. Thresholds are demo engineering limits, not universal limits.

![P-101 incident telemetry](docs/assets/p101_incident_telemetry.png)

## Quick start

Python 3.11 or newer is required.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[all]"
plantops demo
```

The demo explicitly approves the draft so the whole workflow can be shown in one command. It writes:

- `demo_output/incident_report.md`
- `demo_output/incident_report.json`
- `demo_output/telemetry.png`

To demonstrate a genuine pause for human review:

```bash
plantops diagnose --asset P-101 --approval-mode interrupt
```

To show a rejection path:

```bash
plantops diagnose --asset P-101 --approval-mode auto_reject
```

## Dashboard

```bash
streamlit run app.py
```

The dashboard shows the sensor trend, risk decision, root-cause ranking, agent evidence and the approved/rejected work-order result.

## MCP server

PlantOps exposes the same read-only evidence layer through a Model Context Protocol server:

```bash
plantops-mcp
```

Available MCP tools:

- `get_asset_profile`
- `get_recent_telemetry`
- `get_maintenance_history`
- `search_safety_manuals`

Set `PLANTOPS_DATA_DIR` to restrict the server to a different data package. The MCP server deliberately contains no write, control or dispatch tool.

Example client configuration:

```json
{
  "mcpServers": {
    "plantops": {
      "command": "plantops-mcp",
      "env": {"PLANTOPS_DATA_DIR": "./data"}
    }
  }
}
```

## Optional LLM explanations

All detection, risk classification, hypothesis scoring and approval logic is deterministic and testable. An LLM may rewrite specialist summaries, but it cannot change measurements or decisions.

```bash
cp .env.example .env
# Add either OPENAI_API_KEY or GROQ_API_KEY
plantops demo --provider auto
```

Without a key, use `--provider offline`; the complete workflow still runs.

## Tests and evaluation

```bash
pytest
python scripts/run_evals.py
```

The tests cover data isolation, abnormal and normal telemetry, maintenance reasoning, SOP retrieval, cause ranking, skeptical review, retries, approval, rejection, interruption and report creation. Evaluation scenarios verify the expected industrial behavior separately from unit tests.

## Transparent engineering logic

### Telemetry

For each sensor, the telemetry agent uses the first 60% of the window as a reference and calculates a robust z-score:

```text
z = 0.6745 * (latest - median) / median_absolute_deviation
```

It also calculates a recent linear slope and checks configured warning/alarm limits. Correlated signals are preserved as separate findings rather than compressed into an unexplained score.

### Root-cause ranking

Failure hypotheses are listed in `data/config/failure_modes.yaml`. Each has a visible prior and evidence-term weight. Scores are normalized with a softmax. The result is a ranking for investigation, not a claim that a component has failed.

### Skeptical review

The reviewer checks:

- highest active severity;
- number of independent evidence sources;
- whether the leading hypothesis links to finding IDs;
- failed or degraded specialist agents;
- whether an active telemetry alarm triggers a mandatory SOP constraint.

It then decides whether available evidence supports continued operation and whether human approval is required.

## Repository map

```text
app.py                         Streamlit dashboard
data/                          Synthetic plant package and SOP knowledge base
evals/scenarios.yaml           Acceptance scenarios
scripts/generate_demo_data.py  Reproducible telemetry generator
scripts/run_evals.py           Scenario evaluation runner
src/plantops_guardian/agents/  Specialist agents
src/plantops_guardian/mcp/     Read-only FastMCP server
src/plantops_guardian/workflow.py  LangGraph orchestration
tests/                         Automated tests
docs/                          Architecture, safety and presentation material
```

## Known limitations

- The demo data and limits are synthetic.
- The cause model is a transparent ranked hypothesis model, not a trained predictive-maintenance model.
- No live historian, CMMS or DCS connection is included.
- No recommendation should be applied without site procedures and qualified personnel.
- LLM wording can improve readability but cannot compensate for missing sensor coverage or poor data quality.

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/SAFETY.md](docs/SAFETY.md), and [docs/JUDGING_MAP.md](docs/JUDGING_MAP.md) for the design rationale and competition mapping.

## Licence

MIT. The synthetic data and manuals are included for demonstration and education.
