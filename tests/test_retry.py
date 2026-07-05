from plantops_guardian.models import AgentResult
from plantops_guardian.retry import run_with_retry


def test_retry_recovers_from_transient_failure():
    calls = {"count": 0}

    def operation():
        calls["count"] += 1
        if calls["count"] == 1:
            raise RuntimeError("temporary")
        return AgentResult(agent="test", status="SUCCESS", summary="recovered")

    result = run_with_retry(
        "test",
        operation,
        lambda error, attempts: AgentResult(agent="test", status="FAILED", summary=str(error)),
    )
    assert result.status == "SUCCESS"
    assert result.attempts == 2


def test_retry_uses_structured_fallback():
    result = run_with_retry(
        "test",
        lambda: (_ for _ in ()).throw(RuntimeError("permanent")),
        lambda error, attempts: AgentResult(agent="test", status="DEGRADED", summary="fallback"),
    )
    assert result.status == "DEGRADED"
    assert "permanent" in result.error

