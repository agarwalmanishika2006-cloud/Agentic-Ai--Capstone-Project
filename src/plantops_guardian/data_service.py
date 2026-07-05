"""Read-only industrial data access used by agents and the MCP server."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re

import pandas as pd
import yaml


class DataAccessError(RuntimeError):
    pass


@dataclass(slots=True)
class PlantDataService:
    data_dir: Path

    def __post_init__(self) -> None:
        self.data_dir = Path(self.data_dir).expanduser().resolve()
        if not self.data_dir.is_dir():
            raise DataAccessError(f"Data directory does not exist: {self.data_dir}")

    def _file(self, relative: str) -> Path:
        candidate = (self.data_dir / relative).resolve()
        if self.data_dir not in candidate.parents and candidate != self.data_dir:
            raise DataAccessError("Path escapes the configured data directory")
        if not candidate.is_file():
            raise DataAccessError(f"Required data file is missing: {candidate}")
        return candidate

    def get_asset(self, asset_id: str) -> dict:
        frame = pd.read_csv(self._file("assets.csv"))
        rows = frame.loc[frame["asset_id"].astype(str) == str(asset_id)]
        if rows.empty:
            raise DataAccessError(f"Unknown asset_id: {asset_id}")
        return rows.iloc[0].to_dict()

    def get_telemetry(self, asset_id: str) -> pd.DataFrame:
        frame = pd.read_csv(self._file("sensor_readings.csv"), parse_dates=["timestamp"])
        rows = frame.loc[frame["asset_id"].astype(str) == str(asset_id)].copy()
        if rows.empty:
            raise DataAccessError(f"No telemetry found for asset_id: {asset_id}")
        return rows.sort_values("timestamp").reset_index(drop=True)

    def get_maintenance(self, asset_id: str) -> pd.DataFrame:
        frame = pd.read_csv(
            self._file("maintenance_history.csv"),
            parse_dates=["event_date", "next_due_date"],
        )
        return frame.loc[frame["asset_id"].astype(str) == str(asset_id)].copy()

    def thresholds(self) -> dict:
        with self._file("config/thresholds.yaml").open(encoding="utf-8") as handle:
            return yaml.safe_load(handle)

    def failure_modes(self) -> dict:
        with self._file("config/failure_modes.yaml").open(encoding="utf-8") as handle:
            return yaml.safe_load(handle)

    def manual_documents(self) -> list[tuple[str, str]]:
        documents: list[tuple[str, str]] = []
        manual_root = self.data_dir / "manuals"
        for path in sorted(manual_root.glob("*.md")):
            documents.append((path.name, path.read_text(encoding="utf-8")))
        if not documents:
            raise DataAccessError("No manuals were found")
        return documents

    def search_manuals(self, query: str, limit: int = 5) -> list[dict]:
        terms = {term for term in re.findall(r"[a-z0-9]+", query.lower()) if len(term) > 2}
        hits: list[dict] = []
        for source, text in self.manual_documents():
            paragraphs = [item.strip() for item in re.split(r"\n\s*\n", text) if item.strip()]
            for index, paragraph in enumerate(paragraphs, start=1):
                words = set(re.findall(r"[a-z0-9]+", paragraph.lower()))
                overlap = len(terms & words)
                if overlap:
                    hits.append(
                        {
                            "source": source,
                            "section": index,
                            "score": overlap / max(len(terms), 1),
                            "text": paragraph,
                        }
                    )
        return sorted(hits, key=lambda item: (-item["score"], item["source"]))[:limit]
