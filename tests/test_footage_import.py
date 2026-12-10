from pathlib import Path

import pytest

from core.footage_import import IMPORT_PROGRESS_MAX, ImportCancelled, copy_footage, scan_footage
from core.gpx import find_hover_track


def _write(path: Path, content: bytes = b"media") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return path


def _continue() -> bool:
    return False


def test_import_mixed_card_with_hidden_hover_trajectory(tmp_path):
    source = tmp_path / "source"
    hover = _write(source / "HOVER_X1" / "HOVER_X1PROMAX_0437.mp4", b"x" * 10_000)
    track = _write(
        hover.parent / ".HOVER" / "Trajectory" / "HOVER_X1PROMAX_0437-0b18abbb.CSV",
        b"utc_time,presentation_time,latitude,longitude\n1760000000000,0,48.5,8.5\n",
    )
    gopro = _write(source / "DCIM" / "100GOPRO" / "clip.MP4")
    gopro_second = _write(gopro.with_name("second.MP4"))
    raw = _write(gopro.parent / "GOPR0001.GPR")
    _write(gopro.parent / "GOPR0001.JPG")
    _write(source / ".Spotlight-V100" / "HOVER_ignored.mp4")
    unknown = _write(source / "unknown.mp4")
    video_target = tmp_path / "footage"
    video_target.mkdir()
    image_target = tmp_path / "images"
    image_target.mkdir()
    updates = []

    footage = scan_footage(source, video_target, _continue)
    assert footage.raw_images == (raw,)
    assert footage.unknown_videos == (unknown,)
    result = copy_footage(footage, video_target, image_target, updates.append, _continue)

    assert result.copied == 5
    imported_hover = video_target / "hover" / hover.name
    assert imported_hover.read_bytes() == hover.read_bytes()
    assert find_hover_track(imported_hover)[0] == imported_hover.with_name(track.name)
    assert {path.name for path in (video_target / "goPro").iterdir()} == {gopro.name, gopro_second.name}
    assert list(image_target.iterdir()) == [image_target / raw.name]
    destinations = (video_target / "hover", video_target / "goPro", image_target)
    assert result.destinations == destinations
    assert {update.destination for update in updates} == set(destinations)
    assert list(dict.fromkeys(update.file_type for update in updates)) == [
        "Hover CSV", "Hover MP4", "GoPro MP4", "GoPro GPR"
    ]
    assert updates[0].filename == track.name
    assert updates[0].file_index == updates[0].file_count == 1
    csv_complete = next(update for update in updates if update.type_value == IMPORT_PROGRESS_MAX)
    assert csv_complete.file_type == "Hover CSV"
    total_bytes = sum(path.stat().st_size for path in (hover, track, gopro, gopro_second, raw))
    assert csv_complete.overall_value == track.stat().st_size * IMPORT_PROGRESS_MAX // total_bytes
    gopro_updates = [update for update in updates if update.file_type == "GoPro MP4"]
    assert {update.file_count for update in gopro_updates} == {2}
    assert {update.file_index for update in gopro_updates} == {1, 2}
    assert next(update for update in gopro_updates if update.file_index == 2).type_value == IMPORT_PROGRESS_MAX // 2
    values = [update.overall_value for update in updates]
    assert values == sorted(values)
    assert values[-1] == IMPORT_PROGRESS_MAX
    retry = copy_footage(footage, video_target, image_target, lambda *_: None, _continue)
    assert (retry.copied, retry.already_present) == (0, 5)


def test_import_requires_image_destination_before_copying(tmp_path):
    source = tmp_path / "card"
    _write(source / "GX010195.MP4")
    _write(source / "GOPR0001.GPR")
    footage = scan_footage(source, tmp_path, _continue)

    with pytest.raises(ValueError, match="destination for the GPR images"):
        copy_footage(footage, tmp_path, None, lambda *_: None, _continue)
    assert not (tmp_path / "goPro").exists()


def test_import_keeps_different_existing_files(tmp_path):
    source = tmp_path / "card"
    _write(source / "HOVER_0001.mp4", b"first")
    existing = _write(tmp_path / "hover" / "HOVER_0001.mp4", b"other")
    footage = scan_footage(source, tmp_path, _continue)

    with pytest.raises(FileExistsError, match="different file"):
        copy_footage(footage, tmp_path, None, lambda *_: None, _continue)
    assert existing.read_bytes() == b"other"


def test_cancel_removes_partial_copy(tmp_path):
    source = tmp_path / "card"
    _write(source / "HOVER_0001.mp4", b"x" * (5 * 1024 * 1024))
    footage = scan_footage(source, tmp_path, _continue)
    cancelled = False

    def progress(update):
        nonlocal cancelled
        cancelled = update.overall_value > 0

    with pytest.raises(ImportCancelled):
        copy_footage(footage, tmp_path, None, progress, lambda: cancelled)
    assert list((tmp_path / "hover").iterdir()) == []
