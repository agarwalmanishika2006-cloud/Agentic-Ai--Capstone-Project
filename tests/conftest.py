from pathlib import Path

import pytest

from plantops_guardian.data_service import PlantDataService
from plantops_guardian.llm import NarrativeModel

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture()
def root() -> Path:
    return ROOT


@pytest.fixture()
def service(root: Path) -> PlantDataService:
    return PlantDataService(root / "data")


@pytest.fixture()
def offline() -> NarrativeModel:
    return NarrativeModel("offline")
