from __future__ import annotations

import sys
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from core.errors import GpxError
from core.gpx import load_fit_track, load_track


class FakeRecord:
    def __init__(self, values: dict) -> None:
        self._values = values

    def get_value(self, name: str):
        return self._values.get(name)


def test_load_track_rejects_unknown_track_type(tmp_path) -> None:
    track_path = tmp_path / "track.txt"
    track_path.write_text("", encoding="utf-8")

    with pytest.raises(GpxError, match="Unsupported track file type"):
        load_track(track_path)


def test_load_fit_track_converts_semicircle_coordinates(monkeypatch, tmp_path) -> None:
    fit_path = tmp_path / "track.fit"
    fit_path.write_bytes(b"fit")
    timestamp = datetime(2025, 6, 1, 8, 30, tzinfo=timezone.utc)

    class FakeFitFile:
        def __init__(self, path: str) -> None:
            self.path = path

        def get_messages(self, name: str):
            assert name == "record"
            return [
                FakeRecord(
                    {
                        "timestamp": timestamp,
                        "position_lat": int(48.25 * (2**31 / 180.0)),
                        "position_long": int(11.5 * (2**31 / 180.0)),
                        "enhanced_altitude": 535.2,
                    }
                )
            ]

    monkeypatch.setitem(sys.modules, "fitparse", SimpleNamespace(FitFile=FakeFitFile))

    track = load_fit_track(fit_path)

    assert len(track.points) == 1
    assert track.points[0].timestamp == timestamp
    assert track.points[0].latitude == pytest.approx(48.25)
    assert track.points[0].longitude == pytest.approx(11.5)
    assert track.points[0].elevation == pytest.approx(535.2)


def test_load_fit_track_accepts_degree_coordinates(monkeypatch, tmp_path) -> None:
    fit_path = tmp_path / "track.fit"
    fit_path.write_bytes(b"fit")

    class FakeFitFile:
        def __init__(self, path: str) -> None:
            self.path = path

        def get_messages(self, name: str):
            return [
                FakeRecord(
                    {
                        "timestamp": datetime(2025, 6, 1, 8, 30),
                        "position_lat": 48.25,
                        "position_long": 11.5,
                        "altitude": 535.2,
                    }
                )
            ]

    monkeypatch.setitem(sys.modules, "fitparse", SimpleNamespace(FitFile=FakeFitFile))

    track = load_fit_track(fit_path)

    assert track.points[0].latitude == pytest.approx(48.25)
    assert track.points[0].longitude == pytest.approx(11.5)
    assert track.points[0].elevation == pytest.approx(535.2)
    assert track.points[0].timestamp.tzinfo == timezone.utc


def test_hover_csv_skips_missing_and_invalid_coordinates(tmp_path):
    path = tmp_path / 'flight.csv'
    path.write_text('utc_time,presentation_time,latitude,longitude,altitude\n'
                    '1789130514324,862,,,\n'
                    '1789130515324,1862,NaN,9,\n'
                    '1789130516324,2862,49.13,9.07,236.4\n')
    track = load_track(path)
    assert len(track.points) == 1
    assert track.points[0].latitude == 49.13
    assert track.points[0].elevation == 236.4


def test_hover_csv_without_gps_is_rejected(tmp_path):
    path = tmp_path / 'flight.csv'
    path.write_text('utc_time,presentation_time,latitude,longitude\n1789130514324,862,,\n')
    with pytest.raises(GpxError, match='no usable'):
        load_track(path)


@pytest.mark.parametrize('folder', ['', 'Trajectory', 'trajectory'])
def test_hover_discovery_matches_video_only(tmp_path, folder):
    from core.gpx import find_hover_track
    directory = tmp_path / folder
    directory.mkdir(exist_ok=True)
    content = 'utc_time,presentation_time,latitude,longitude\n1789130516324,2862,49.13,9.07\n'
    (directory / 'HOVER_00010-flight.csv').write_text(content)
    assert find_hover_track(tmp_path / 'HOVER_0001.mp4') is None
    path = directory / 'HOVER_0001-flight.CSV'
    path.write_text(content)
    assert find_hover_track(tmp_path / 'HOVER_0001.mp4')[0] == path
