"""Read-only MCP server for plant data and SOP retrieval."""

from __future__ import annotations

import json
import os
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from plantops_guardian.data_service import PlantDataService


mcp = FastMCP("PlantOps Guardian", instructions="Read-only industrial incident evidence tools")


def _service() -> PlantDataService:
    configured = os.getenv("PLANTOPS_DATA_DIR")
    default = Path(__file__).resolve().parents[3] / "data"
    return PlantDataService(Path(configured or default))


@mcp.tool()
def get_asset_profile(asset_id: str) -> str:
    """Return the master-data profile for one industrial asset."""
    return json.dumps(_service().get_asset(asset_id), indent=2, default=str)


@mcp.tool()
def get_recent_telemetry(asset_id: str, limit: int = 20) -> str:
    """Return the most recent timestamped sensor samples for an asset."""
    limit = max(1, min(int(limit), 200))
    frame = _service().get_telemetry(asset_id).tail(limit)
    return frame.to_json(orient="records", date_format="iso")


@mcp.tool()
def get_maintenance_history(asset_id: str) -> str:
    """Return historical and open maintenance records for an asset."""
    return _service().get_maintenance(asset_id).to_json(orient="records", date_format="iso")


@mcp.tool()
def search_safety_manuals(query: str, limit: int = 5) -> str:
    """Retrieve relevant SOP sections without modifying any plant system."""
    return json.dumps(_service().search_manuals(query, max(1, min(limit, 10))), indent=2)


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
