# Architecture and design decisions

## Pattern selection

PlantOps uses a supervisor plus parallel specialists because sensor analysis, maintenance-history review and SOP retrieval are independent evidence-gathering tasks. Running them sequentially would add latency without improving context. They join only when the root-cause agent has all three outputs.

The skeptical reviewer is separate from the root-cause agent. This prevents the component that proposed a hypothesis from grading its own evidence.

## Shared state

The LangGraph state contains typed, non-overlapping specialist keys. Parallel agents write only their own result. Trace and error lists use reducers, preventing one branch from overwriting another. Pydantic models validate finding severity, confidence, evidence and approval structures.

## Data path

1. `PlantDataService` reads data from one resolved directory.
2. The telemetry agent computes robust statistics and configured limit status.
3. The maintenance agent identifies overdue open work and repeated failure tags.
4. The safety agent performs local retrieval over SOP paragraphs.
5. The root-cause agent scores hypotheses from visible YAML configuration.
6. The critic checks evidence coverage, contradictions and operating safety.
7. A preliminary report is saved before the human gate.
8. The work-order agent can only create an approved draft after an affirmative decision.

## LLM boundary

An optional OpenAI or Groq model rewrites summaries using a strict evidence-only prompt. It does not receive authority over thresholds, scores, risk classification, operating decisions or work-order approval. If the provider fails, deterministic summaries remain available.

## Failure handling

Each specialist gets two attempts. A persistent failure becomes a structured `FAILED` result rather than terminating the graph. The critic reduces confidence and identifies the missing evidence stream. Human approval is requested whenever continued operation is unsupported or confidence is low.

## Production evolution

A production implementation would replace CSV access with authenticated historian and CMMS connectors, use a durable database checkpointer, add identity-based approval, validate site-specific limits, sign every report and monitor model/data drift.

