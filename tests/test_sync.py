from datetime import datetime, timezone
from pathlib import Path

import pytest

from core.gpx import GpxTrackIndex
from core.models import GpxPoint, VideoMetadata
from core.sync import (
    REFERENCE_GPX_FIRST,
    REFERENCE_VIDEO_FIRST,
    SYNC_MODE_OFFSET,
    SYNC_MODE_RELATIVE_START,
    resolve_frame_time,
)
from core.video import (
    apply_embedded_gps_start_time,
    _derive_as_shot_neutral,
    _parse_creation_time,
    _parse_embedded_gps_lines,
    _parse_embedded_gps_points,
    _parse_gopro_white_balance_rgb_payload,
    _rebase_gps_points,
    _select_timed_value,
    is_wide_gamut_source,
)
from app.main import _load_track_for_video_sync


def test_manual_offset_uses_video_creation_time_when_available() -> None:
    video = VideoMetadata(
        path=Path("video.mp4"),
        duration_seconds=60.0,
        width=1920,
        height=1080,
        fps=30.0,
        creation_time=datetime(2025, 1, 1, 12, 0, 0, tzinfo=timezone.utc),
        raw_format_name="mov,mp4",
    )
    gpx = GpxTrackIndex(
        [
            GpxPoint(datetime(2025, 1, 1, 12, 0, 9, tzinfo=timezone.utc), 48.1, 11.5, 500.0),
            GpxPoint(datetime(2025, 1, 1, 12, 0, 12, tzinfo=timezone.utc), 48.2, 11.6, 501.0),
        ]
    )

    resolved = resolve_frame_time(10.0, video, gpx, SYNC_MODE_OFFSET, offset_seconds=1.0)

    assert resolved.resolved_timestamp == datetime(2025, 1, 1, 12, 0, 11, tzinfo=timezone.utc)
    assert resolved.gpx_point.latitude == 48.2
    assert resolved.shift_hours == 0.0


def test_relative_start_maps_zero_to_requested_gpx_time() -> None:
    video = VideoMetadata(
        path=Path("video.mp4"),
        duration_seconds=60.0,
        width=1920,
        height=1080,
        fps=30.0,
        creation_time=None,
        raw_format_name="mov,mp4",
    )
    gpx = GpxTrackIndex(
        [
            GpxPoint(datetime(2025, 1, 1, 12, 0, 0, tzinfo=timezone.utc), 48.1, 11.5, 500.0),
            GpxPoint(datetime(2025, 1, 1, 12, 0, 5, tzinfo=timezone.utc), 48.2, 11.6, 501.0),
            GpxPoint(datetime(2025, 1, 1, 12, 0, 9, tzinfo=timezone.utc), 48.3, 11.7, 502.0),
        ]
    )

    resolved = resolve_frame_time(
        4.0,
        video,
        gpx,
        SYNC_MODE_RELATIVE_START,
        relative_start_time=datetime(2025, 1, 1, 12, 0, 5, tzinfo=timezone.utc),
    )

    assert resolved.resolved_timestamp == datetime(2025, 1, 1, 12, 0, 9, tzinfo=timezone.utc)
    assert resolved.gpx_point.longitude == 11.7


def test_shift_hours_no_longer_changes_sync_mapping() -> None:
    video = VideoMetadata(
        path=Path("video.mp4"),
        duration_seconds=60.0,
        width=1920,
        height=1080,
        fps=30.0,
        creation_time=datetime(2025, 1, 1, 14, 0, 0, tzinfo=timezone.utc),
        raw_format_name="mov,mp4",
    )
    gpx = GpxTrackIndex(
        [
            GpxPoint(datetime(2025, 1, 1, 12, 0, 0, tzinfo=timezone.utc), 48.1, 11.5, 500.0),
            GpxPoint(datetime(2025, 1, 1, 12, 0, 1, tzinfo=timezone.utc), 48.2, 11.6, 501.0),
        ]
    )

    resolved = resolve_frame_time(
        1.0,
        video,
        gpx,
        SYNC_MODE_OFFSET,
        offset_seconds=0.0,
        shift_hours=-2.0,
    )

    assert resolved.resolved_timestamp == datetime(2025, 1, 1, 14, 0, 1, tzinfo=timezone.utc)
    assert resolved.gpx_point.longitude == 11.6
    assert resolved.shift_hours == 0.0


def test_naive_video_creation_time_is_treated_as_local_time() -> None:
    local_tz = datetime.now().astimezone().tzinfo
    naive_creation = datetime(2025, 7, 19, 13, 41, 15)
    expected_utc = naive_creation.replace(tzinfo=local_tz).astimezone(timezone.utc)
    video = VideoMetadata(
        path=Path("video.mp4"),
        duration_seconds=45.0,
        width=7680,
        height=4320,
        fps=30.0,
        creation_time=naive_creation,
        raw_format_name="mov,mp4",
    )
    gpx = GpxTrackIndex(
        [
            GpxPoint(expected_utc, 48.1, 11.5, 500.0),
            GpxPoint(expected_utc.replace(second=(expected_utc.second + 1) % 60), 48.2, 11.6, 501.0),
        ]
    )

    resolved = resolve_frame_time(
        0.0,
        video,
        gpx,
        SYNC_MODE_OFFSET,
        offset_seconds=0.0,
    )

    assert resolved.resolved_timestamp == expected_utc


def test_offset_mode_uses_same_offset_direction_for_both_authorities() -> None:
    video = VideoMetadata(
        path=Path("video.mp4"),
        duration_seconds=60.0,
        width=1920,
        height=1080,
        fps=30.0,
        creation_time=datetime(2025, 1, 1, 12, 0, 10, tzinfo=timezone.utc),
        raw_format_name="mov,mp4",
    )
    gpx = GpxTrackIndex(
        [
            GpxPoint(datetime(2025, 1, 1, 12, 0, 0, tzinfo=timezone.utc), 48.1, 11.5, 500.0),
            GpxPoint(datetime(2025, 1, 1, 12, 0, 10, tzinfo=timezone.utc), 48.2, 11.6, 501.0),
        ]
    )

    video_first = resolve_frame_time(
        0.0,
        video,
        gpx,
        SYNC_MODE_OFFSET,
        offset_seconds=-10.0,
        reference_mode=REFERENCE_VIDEO_FIRST,
    )
    gpx_first = resolve_frame_time(
        0.0,
        video,
        gpx,
        SYNC_MODE_OFFSET,
        offset_seconds=10.0,
        reference_mode=REFERENCE_GPX_FIRST,
    )

    assert video_first.resolved_timestamp == datetime(2025, 1, 1, 12, 0, tzinfo=timezone.utc)
    assert gpx_first.resolved_timestamp == datetime(2025, 1, 1, 12, 0, 20, tzinfo=timezone.utc)


def test_wide_gamut_detection_prefers_tiff_like_workflow() -> None:
    video = VideoMetadata(
        path=Path("video.mp4"),
        duration_seconds=45.0,
        width=3840,
        height=2160,
        fps=30.0,
        creation_time=datetime(2025, 1, 1, 12, 0, 0, tzinfo=timezone.utc),
        raw_format_name="mov,mp4",
        codec_name="hevc",
        pixel_format="yuv420p10le",
        bit_depth=10,
        color_primaries="bt2020",
        color_transfer="arib-std-b67",
        color_space="bt2020nc",
    )
    assert is_wide_gamut_source(video) is True


def test_gopro_white_balance_payload_maps_to_as_shot_neutral() -> None:
    gains = _parse_gopro_white_balance_rgb_payload(
        b"2.24609375 1 1.390625 2.0 1 1.25"
    )

    assert gains == [(2.24609375, 1.0, 1.390625), (2.0, 1.0, 1.25)]
    neutral = _derive_as_shot_neutral(gains[0])
    assert neutral == pytest.approx((0.4452173913, 1.0, 0.7191011236))


def test_select_timed_white_balance_uses_nearest_10hz_sample() -> None:
    samples = [(1.0, 1.0, 1.0), (2.0, 1.0, 1.0), (3.0, 1.0, 1.0)]

    assert _select_timed_value(samples, 0.12, sample_rate_hz=10.0) == (2.0, 1.0, 1.0)
    assert _select_timed_value(samples, 99.0, sample_rate_hz=10.0) == (3.0, 1.0, 1.0)


def test_offset_mode_without_gpx_uses_video_timestamp_only() -> None:
    video = VideoMetadata(
        path=Path("video.mp4"),
        duration_seconds=60.0,
        width=1920,
        height=1080,
        fps=30.0,
        creation_time=datetime(2025, 1, 1, 12, 0, 0, tzinfo=timezone.utc),
        raw_format_name="mov,mp4",
    )

    resolved = resolve_frame_time(
        10.0,
        video,
        None,
        SYNC_MODE_OFFSET,
        offset_seconds=5.0,
    )

    assert resolved.resolved_timestamp == datetime(2025, 1, 1, 12, 0, 15, tzinfo=timezone.utc)
    assert resolved.gpx_point is None


def test_parse_creation_time_supports_mediainfo_utc_format() -> None:
    parsed = _parse_creation_time("2024-12-31 13:40:45 UTC")
    assert parsed == datetime(2024, 12, 31, 13, 40, 45, tzinfo=timezone.utc)


def test_parse_embedded_gps_points_reads_exiftool_json() -> None:
    points = _parse_embedded_gps_points(
        [
            {
                "GPSDateTime": "2025:07:19 09:12:43.100",
                "GPSLatitude": 48.5602,
                "GPSLongitude": 8.2202,
                "GPSAltitude": 959.66,
            }
        ]
    )
    assert len(points) == 1
    assert points[0].timestamp == datetime(2025, 7, 19, 9, 12, 43, 100000, tzinfo=timezone.utc)
    assert points[0].latitude == 48.5602


def test_parse_embedded_gps_lines_reads_multiple_points() -> None:
    points = _parse_embedded_gps_lines(
        "2025:07:19 09:12:43.000,48.560186,8.2201903,959.66\n"
        "2025:07:19 09:12:43.100,48.5601865,8.2201897,959.596\n"
    )
    assert len(points) == 2
    assert points[1].longitude == 8.2201897


def test_embedded_gps_offset_can_start_before_video_timestamp() -> None:
    video = VideoMetadata(
        path=Path("video.mp4"),
        duration_seconds=60.0,
        width=3840,
        height=2160,
        fps=59.94,
        creation_time=datetime(2025, 7, 19, 9, 13, 10, tzinfo=timezone.utc),
        raw_format_name="mov,mp4",
    )
    gpx = GpxTrackIndex(
        [
            GpxPoint(datetime(2025, 7, 19, 9, 12, 43, tzinfo=timezone.utc), 48.56, 8.22, 959.66),
            GpxPoint(datetime(2025, 7, 19, 9, 12, 44, tzinfo=timezone.utc), 48.57, 8.23, 958.0),
        ]
    )

    resolved = resolve_frame_time(
        0.0,
        video,
        gpx,
        SYNC_MODE_OFFSET,
        offset_seconds=-27.0,
    )

    assert resolved.gpx_point.timestamp == datetime(2025, 7, 19, 9, 12, 43, tzinfo=timezone.utc)


def test_embedded_gps_start_time_is_used_as_video_frame_zero() -> None:
    video = VideoMetadata(
        path=Path("GX010140.MP4"),
        duration_seconds=42.3,
        width=5312,
        height=4648,
        fps=29.97,
        creation_time=datetime(2026, 6, 5, 14, 38, 44, tzinfo=timezone.utc),
        raw_format_name="mov,mp4",
        has_embedded_gps=True,
        embedded_gps_format="gpmd",
        embedded_gps_start_time=datetime(2026, 6, 5, 14, 37, 28, tzinfo=timezone.utc),
    )
    external_track = GpxTrackIndex(
        [
            GpxPoint(datetime(2026, 6, 5, 14, 37, 28, tzinfo=timezone.utc), 51.1, 13.5, 100.0),
            GpxPoint(datetime(2026, 6, 5, 14, 37, 38, tzinfo=timezone.utc), 51.2, 13.6, 101.0),
        ]
    )

    resolved = resolve_frame_time(
        10.0,
        video,
        external_track,
        SYNC_MODE_OFFSET,
        offset_seconds=0.0,
    )

    assert resolved.resolved_timestamp == datetime(2026, 6, 5, 14, 37, 38, tzinfo=timezone.utc)
    assert resolved.gpx_point.latitude == 51.2
    assert resolved.gpx_point.longitude == 13.6


def test_stale_embedded_gps_time_does_not_override_video_creation_time() -> None:
    video = VideoMetadata(
        path=Path("GX011416.MP4"),
        duration_seconds=22.2,
        width=5312,
        height=4648,
        fps=29.97,
        creation_time=datetime(2026, 8, 6, 7, 32, 33, tzinfo=timezone.utc),
        raw_format_name="mov,mp4",
        has_embedded_gps=True,
    )
    stale_embedded_track = GpxTrackIndex(
        [GpxPoint(datetime(2021, 3, 7, 0, 0, 3, 800000, tzinfo=timezone.utc), 50.0, 12.0)]
    )

    apply_embedded_gps_start_time(video, stale_embedded_track)

    assert video.embedded_gps_start_time is None


def test_external_track_does_not_load_embedded_gps_time(tmp_path: Path, monkeypatch) -> None:
    video = VideoMetadata(
        path=Path("GX011416.MP4"),
        duration_seconds=22.2,
        width=5312,
        height=4648,
        fps=29.97,
        creation_time=datetime(2026, 8, 6, 7, 32, 33, tzinfo=timezone.utc),
        raw_format_name="mov,mp4",
        has_embedded_gps=True,
    )
    external_track_path = tmp_path / "ride.gpx"
    external_track_path.write_text(
        """<?xml version=\"1.0\"?><gpx version=\"1.1\" creator=\"test\" xmlns=\"http://www.topografix.com/GPX/1/1\"><trk><trkseg><trkpt lat=\"50\" lon=\"12\"><time>2026-08-06T07:14:35Z</time></trkpt></trkseg></trk></gpx>"""
    )

    monkeypatch.setattr("app.main.load_embedded_gps_track", lambda _: pytest.fail("must not read embedded GPS"))

    track = _load_track_for_video_sync(video.path, video, external_track_path)

    assert track.start_time == datetime(2026, 8, 6, 7, 14, 35, tzinfo=timezone.utc)
    assert video.embedded_gps_start_time is None


def test_rebase_gps_points_aligns_embedded_track_to_video_start() -> None:
    points = [
        GpxPoint(datetime(2025, 4, 3, 16, 0, 14, 99000, tzinfo=timezone.utc), 49.08, 9.19, 196.0),
        GpxPoint(datetime(2025, 4, 3, 16, 0, 15, 99000, tzinfo=timezone.utc), 49.09, 9.20, 197.0),
    ]
    rebased = _rebase_gps_points(
        points,
        datetime(2024, 8, 16, 14, 8, 59, tzinfo=timezone.utc),
    )
    assert rebased[0].timestamp == datetime(2024, 8, 16, 14, 8, 59, tzinfo=timezone.utc)
    assert rebased[1].timestamp == datetime(2024, 8, 16, 14, 9, 0, tzinfo=timezone.utc)


def test_hover_csv_sync_preserves_delayed_gps_fix(tmp_path):
    video_path = tmp_path / 'HOVER_X1PROMAX_0001.mp4'
    csv_path = tmp_path / 'HOVER_X1PROMAX_0001-flight.csv'
    csv_path.write_text('utc_time,presentation_time,latitude,longitude,altitude\n'
                        '1789130514324,862,,,\n'
                        '1789130516324,2862,49.13,9.07,236.4\n')
    video = VideoMetadata(video_path, 20, 1920, 1080, 30, None, 'mp4')
    track = _load_track_for_video_sync(video_path, video, None)
    resolved = resolve_frame_time(2.862, video, track, SYNC_MODE_OFFSET, offset_seconds=0)
    assert resolved.resolved_timestamp == datetime.fromtimestamp(1789130516.324, timezone.utc)
    assert (track.start_time - video.embedded_gps_start_time).total_seconds() == 2.862


@pytest.fixture
def sync_window(tmp_path, monkeypatch):
    # Exercise the real UI slots without native display services or video decoding.
    monkeypatch.setenv('QT_QPA_PLATFORM', 'offscreen')
    monkeypatch.setenv('DRONE_FRAME_EXTRACTOR_WEB_MAP', '0')
    from PySide6.QtCore import QSettings
    from PySide6.QtMultimedia import QMediaPlayer
    from PySide6.QtWidgets import QApplication
    from app.ui import main_window

    app = QApplication.instance() or QApplication([])
    monkeypatch.setattr(main_window, 'QSettings', lambda *args: QSettings(str(tmp_path / 'settings.ini'), QSettings.IniFormat))
    monkeypatch.setattr(QMediaPlayer, 'setSource', lambda *args: None)
    monkeypatch.setattr(main_window, 'inspect_video', lambda path: VideoMetadata(
        path, 60.0, 1920, 1080, 30.0,
        datetime(2026, 9, 1, 12, 0, tzinfo=timezone.utc), 'mp4',
    ))
    window = main_window.DroneFrameExtractorWindow()
    yield window
    window.close()
    del window
    # Keep the application alive until after the window has been closed.
    assert app is not None


def _hover_video_pair(tmp_path):
    paths = [tmp_path / f'HOVER_X1PROMAX_{number:04d}.mp4' for number in (1, 2)]
    for number, path in enumerate(paths):
        path.touch()
        base = 1789130514324 + number * 60000
        path.with_name(path.stem + '-flight.csv').write_text(
            'utc_time,presentation_time,latitude,longitude,altitude\n'
            f'{base},1000,49.13,9.07,236.4\n'
            f'{base + 1000},2000,49.14,9.08,236.5\n'
        )
    return paths


@pytest.mark.parametrize('saved_target', [False, True])
def test_switch_hover_video_keeps_manual_time_adjustments(sync_window, tmp_path, saved_target):
    from core.project_state import VideoProjectState, save_video_project_state, load_video_project_state

    first, second = _hover_video_pair(tmp_path)
    if saved_target:
        save_video_project_state(second, VideoProjectState(
            video_path=str(second), frame_seconds=[4.0], gpx_source='hover-csv',
            offset_seconds=90.0, shift_hours=-1.0,
        ))
    window = sync_window
    window._load_video(first)
    window.offset_spin.setValue(-2.375)
    window._set_shift_hours(2.0)
    first_start = window.video_metadata.embedded_gps_start_time
    window._load_adjacent_video(1)

    assert window.video_metadata.path == second
    assert window._gpx_source == 'hover-csv'
    assert window.video_metadata.embedded_gps_start_time != first_start
    assert window.offset_spin.value() == -2.375
    assert window._selected_shift_hours() == 2.0
    resolved = window._resolve_frame(1.0)
    from datetime import timedelta
    assert resolved.resolved_timestamp == window.video_metadata.embedded_gps_start_time + timedelta(seconds=-1.375)
    if saved_target:
        assert [marker.frame_seconds for marker in window.marker_entries] == [4.0]
        state = load_video_project_state(second)
        assert state.frame_seconds == [4.0]
        assert state.offset_seconds == -2.375
        assert state.shift_hours == 2.0
    window._load_adjacent_video(-1)
    assert window.video_metadata.path == first
    assert window.offset_spin.value() == -2.375
    assert window._selected_shift_hours() == 2.0


def test_first_hover_video_restores_saved_time_adjustments(sync_window, tmp_path):
    from core.project_state import VideoProjectState, save_video_project_state

    first, _ = _hover_video_pair(tmp_path)
    save_video_project_state(first, VideoProjectState(
        video_path=str(first), frame_seconds=[3.0], gpx_source='hover-csv',
        offset_seconds=7.125, shift_hours=-2.0,
    ))
    sync_window._load_video(first)
    assert sync_window.offset_spin.value() == 7.125
    assert sync_window._selected_shift_hours() == -2.0
    assert [marker.frame_seconds for marker in sync_window.marker_entries] == [3.0]


def test_loaded_gpx_is_not_overridden_by_automatic_gps_until_requested(sync_window, tmp_path, monkeypatch):
    from app.ui import main_window
    from core.project_state import VideoProjectState, save_video_project_state

    gpx_path = tmp_path / "external.gpx"
    gpx_path.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<gpx version="1.1" creator="test"><trk><trkseg>'
        '<trkpt lat="49.10" lon="9.01"><ele>200</ele><time>2026-09-01T12:00:00Z</time></trkpt>'
        '<trkpt lat="49.11" lon="9.02"><ele>201</ele><time>2026-09-01T12:01:00Z</time></trkpt>'
        '</trkseg></trk></gpx>\n',
        encoding="utf-8",
    )
    video_path = tmp_path / "GX010001.MP4"
    video_path.touch()
    save_video_project_state(
        video_path,
        VideoProjectState(video_path=str(video_path), frame_seconds=[], gpx_source="embedded"),
    )

    monkeypatch.setattr(
        main_window,
        "inspect_video",
        lambda path: VideoMetadata(
            path,
            60.0,
            1920,
            1080,
            30.0,
            datetime(2026, 9, 1, 12, 0, tzinfo=timezone.utc),
            "mp4",
            has_embedded_gps=True,
            embedded_gps_format="gpmd",
        ),
    )
    embedded_track = GpxTrackIndex(
        points=[
            GpxPoint(datetime(2026, 9, 1, 12, 0, 0, tzinfo=timezone.utc), 48.0, 8.0, 100.0),
            GpxPoint(datetime(2026, 9, 1, 12, 1, 0, tzinfo=timezone.utc), 48.01, 8.01, 101.0),
        ]
    )
    embedded_calls = 0

    def fake_load_embedded(_path: Path) -> GpxTrackIndex:
        nonlocal embedded_calls
        embedded_calls += 1
        return embedded_track

    monkeypatch.setattr(main_window, "load_embedded_gps_track", fake_load_embedded)

    sync_window._load_gpx(gpx_path)
    sync_window._load_video(video_path)

    assert embedded_calls == 0
    assert sync_window._gpx_source == "external"
    assert sync_window.gpx_path_edit.text() == str(gpx_path)

    sync_window._use_automatic_track()

    assert embedded_calls == 1
    assert sync_window._gpx_source == "embedded"
    assert sync_window.gpx_index is embedded_track
