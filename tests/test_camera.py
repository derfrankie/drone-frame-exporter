from pathlib import Path

from core.camera import (
    GOPRO_HERO13_METADATA,
    HOVER_X1_PROMAX_METADATA,
    detect_camera_metadata_from_path,
)


def test_detect_camera_metadata_from_hover_filename() -> None:
    metadata = detect_camera_metadata_from_path(Path("/Volumes/a/HOVER_X1PROMAX_0008.mp4"))

    assert metadata == HOVER_X1_PROMAX_METADATA


def test_detect_camera_metadata_from_gopro_folder() -> None:
    metadata = detect_camera_metadata_from_path(Path("/Volumes/a/100GOPRO/GX010195.MP4"))

    assert metadata == GOPRO_HERO13_METADATA


def test_detect_camera_metadata_from_gopro_filename() -> None:
    metadata = detect_camera_metadata_from_path(Path("/Volumes/a/GP010198.JPG"))

    assert metadata == GOPRO_HERO13_METADATA


def test_detect_camera_metadata_ignores_unknown_paths() -> None:
    metadata = detect_camera_metadata_from_path(Path("/Volumes/a/video.mp4"))

    assert metadata is None
