from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_dashboard_runs_full_rejected_workflow():
    root = Path(__file__).resolve().parents[1]
    app = AppTest.from_file(str(root / "app.py")).run(timeout=30)
    assert not app.exception
    assert app.title[0].value == "PlantOps Guardian"
    app.button[0].click().run(timeout=30)
    assert not app.exception
    metrics = {item.label: item.value for item in app.metric}
    assert metrics["Risk"] == "CRITICAL"
    assert metrics["Continue operation"] == "NO"
    assert metrics["Work order"] == "REJECTED"
