"""Generate deterministic telemetry for the bundled industrial incident."""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
import csv
import math
import random


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "sensor_readings.csv"


def series(asset: str, abnormal: bool, seed: int) -> list[dict]:
    random.seed(seed)
    start = datetime(2026, 7, 4, 6, 0)
    rows = []
    for index in range(48):
        growth = max(index - 28, 0) / 19 if abnormal else 0.0
        vibration = 2.25 + 0.10 * math.sin(index / 3) + random.uniform(-0.08, 0.08) + 6.1 * growth**1.7
        temperature = 67.0 + 0.6 * math.sin(index / 5) + random.uniform(-0.3, 0.3) + 29.0 * growth**1.4
        pressure = 9.4 + random.uniform(-0.12, 0.12) + 0.5 * growth
        current = 39.5 + random.uniform(-0.5, 0.5) + 9.0 * growth
        rows.append(
            {
                "timestamp": (start + timedelta(minutes=5 * index)).isoformat(),
                "asset_id": asset,
                "vibration_mm_s": round(vibration, 3),
                "bearing_temp_c": round(temperature, 3),
                "discharge_pressure_bar": round(pressure, 3),
                "motor_current_a": round(current, 3),
            }
        )
    return rows


def main() -> None:
    rows = series("P-101", True, 101) + series("P-102", False, 102) + series("C-204", False, 204)
    with OUTPUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} rows to {OUTPUT}")


if __name__ == "__main__":
    main()

