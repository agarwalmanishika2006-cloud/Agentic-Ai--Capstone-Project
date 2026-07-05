import asyncio
from pathlib import Path
import sys


def test_real_mcp_session_lists_and_calls_tools():
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root / "scripts"))
    from smoke_test_mcp import smoke_test

    names, text = asyncio.run(smoke_test())
    assert set(names) == {
        "get_asset_profile",
        "get_recent_telemetry",
        "get_maintenance_history",
        "search_safety_manuals",
    }
    assert "Boiler Feedwater Pump A" in text
