import pytest

from plantops_guardian.data_service import DataAccessError


def test_asset_and_telemetry_are_available(service):
    assert service.get_asset("P-101")["criticality"] == "A"
    frame = service.get_telemetry("P-101")
    assert len(frame) == 48
    assert frame["timestamp"].is_monotonic_increasing


def test_unknown_asset_is_rejected(service):
    with pytest.raises(DataAccessError):
        service.get_asset("NOT-A-REAL-ASSET")


def test_manual_search_is_scoped_and_ranked(service):
    hits = service.search_manuals("pump vibration alarm isolation", limit=3)
    assert hits
    assert any("7.1" in item["text"] for item in hits)
    assert hits[0]["score"] >= hits[-1]["score"]

