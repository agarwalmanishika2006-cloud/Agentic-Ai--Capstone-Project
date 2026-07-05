# Competition judging map

## Problem originality and relevance - 25%

Large industrial sites lose production and safety margin when evidence is split across historians, maintenance systems and manuals. PlantOps does not present another generic chatbot; it demonstrates an evidence-controlled incident workflow with an explicit operating-safety boundary.

## Technical execution - 30%

- Typed LangGraph state and checkpointing.
- Parallel specialist fan-out and synchronized join.
- Robust telemetry statistics and trend calculation.
- Local SOP retrieval.
- Transparent, normalized cause ranking.
- FastMCP read-only tool server.
- Optional OpenAI/Groq narrative layer with deterministic fallback.
- Markdown, JSON and PNG artifacts.
- Unit tests and separate evaluation scenarios.

## Orchestration design - 25%

Every agent has a narrow responsibility. Independent evidence collection happens in parallel; fusion, criticism and approval happen in a controlled sequence. A root-cause agent cannot approve itself, and a work-order agent cannot run before the human gate.

## Clarity and presentation - 20%

- One-command reproducible demo.
- Streamlit dashboard.
- Architecture diagram and repository map.
- Plain-language incident report with finding IDs and sources.
- Dedicated demo script and known-limitations section.

