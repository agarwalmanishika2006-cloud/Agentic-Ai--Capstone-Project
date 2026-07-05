"""Negotiate a real stdio MCP session and call a PlantOps tool."""

from __future__ import annotations

import asyncio
import os
from pathlib import Path
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


ROOT = Path(__file__).resolve().parents[1]


async def smoke_test() -> tuple[list[str], str]:
    environment = dict(os.environ)
    environment["PLANTOPS_DATA_DIR"] = str(ROOT / "data")
    parameters = StdioServerParameters(
        command=sys.executable,
        args=["-m", "plantops_guardian.mcp.server"],
        env=environment,
    )
    async with stdio_client(parameters) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            tools = await session.list_tools()
            names = [tool.name for tool in tools.tools]
            result = await session.call_tool("get_asset_profile", {"asset_id": "P-101"})
            text = result.content[0].text
            return names, text


def main() -> None:
    names, text = asyncio.run(smoke_test())
    print("MCP tools:", ", ".join(names))
    print("Asset call succeeded:", "Boiler Feedwater Pump A" in text)
    raise SystemExit(0 if len(names) == 4 and "Boiler Feedwater Pump A" in text else 1)


if __name__ == "__main__":
    main()

