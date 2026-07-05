"""Bounded retries and structured degradation for specialist agents."""

from __future__ import annotations

from collections.abc import Callable
import time

from plantops_guardian.models import AgentResult


def run_with_retry(
    agent_name: str,
    operation: Callable[[], AgentResult],
    fallback: Callable[[Exception, int], AgentResult],
    attempts: int = 2,
) -> AgentResult:
    last_error: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            result = operation()
            result.attempts = attempt
            return result
        except Exception as exc:  # agent boundary intentionally catches tool failures
            last_error = exc
            if attempt < attempts:
                time.sleep(0.05 * attempt)
    assert last_error is not None
    result = fallback(last_error, attempts)
    result.agent = agent_name
    result.attempts = attempts
    result.error = f"{type(last_error).__name__}: {last_error}"
    return result

