from pathlib import Path

from core.camera import (
    GOPRO_HERO13_METADATA,
    HOVER_PRO_MAX_METADATA,
    HOVER_X1_METADATA,
    detect_camera_metadata,
    detect_camera_metadata_from_path,
)
from core.models import VideoMetadata


def test_detect_camera_metadata_from_hover_filename_defaults_to_pro_max() -> None:
    metadata = detect_camera_metadata_from_path(Path("/Volumes/a/HOVER_X1PROMAX_0008.mp4"))

    assert metadata == HOVER_PRO_MAX_METADATA


def test_detect_camera_metadata_uses_hover_pro_max_above_2_7k() -> None:
    metadata = detect_camera_metadata(
        _video_metadata(Path("/Volumes/a/HOVER_X1PROMAX_0008.mp4"), width=3840, height=2160)
    )

    assert metadata == HOVER_PRO_MAX_METADATA


def test_detect_camera_metadata_uses_hover_x1_at_2_7k_or_below() -> None:
    metadata = detect_camera_metadata(
        _video_metadata(Path("/Volumes/a/HOVER_X1_0008.mp4"), width=2704, height=1520)
    )

    assert metadata == HOVER_X1_METADATA


def test_detect_camera_metadata_from_gopro_folder() -> None:
    metadata = detect_camera_metadata_from_path(Path("/Volumes/a/100GOPRO/GX010195.MP4"))

    assert metadata == GOPRO_HERO13_METADATA


def test_detect_camera_metadata_from_gopro_filename() -> None:
    metadata = detect_camera_metadata_from_path(Path("/Volumes/a/GP010198.JPG"))

    assert metadata == GOPRO_HERO13_METADATA


def test_detect_camera_metadata_ignores_unknown_paths() -> None:
    metadata = detect_camera_metadata_from_path(Path("/Volumes/a/video.mp4"))

    assert metadata is None


def _video_metadata(path: Path, width: int, height: int) -> VideoMetadata:
    return VideoMetadata(
        path=path,
        duration_seconds=1.0,
        width=width,
        height=height,
        fps=30.0,
        creation_time=None,
        raw_format_name="mov,mp4",
    )
