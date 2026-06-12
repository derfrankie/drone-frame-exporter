from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from core.models import VideoMetadata


@dataclass(frozen=True, slots=True)
class CameraMetadata:
    make: str
    model: str
    unique_camera_model: str | None = None
    lens_model: str | None = None
    focal_length_mm: float | None = None
    focal_length_35mm: int | None = None


GOPRO_HERO13_METADATA = CameraMetadata(
    make="GoPro",
    model="HERO13 Black",
    unique_camera_model="GoPro HERO13 Black",
    lens_model="Standard",
    focal_length_mm=2.7,
    focal_length_35mm=16,
)

HOVER_X1_PROMAX_METADATA = CameraMetadata(
    make="HOVERAir",
    model="Hoxer PRO Max",
    unique_camera_model="HOVERAir Hoxer PRO Max",
    lens_model="16mm wide-angle",
    focal_length_35mm=16,
)


def detect_camera_metadata(video_metadata: VideoMetadata) -> CameraMetadata | None:
    return detect_camera_metadata_from_path(video_metadata.path)


def detect_camera_metadata_from_path(path: Path) -> CameraMetadata | None:
    name = path.name.upper()
    stem = path.stem.upper()
    parent_parts = {part.upper() for part in path.parts}

    if stem.startswith("HOVER_") or "X1PROMAX" in stem or "X1_PROMAX" in stem:
        return HOVER_X1_PROMAX_METADATA

    if "GOPRO" in parent_parts or _looks_like_gopro_media_name(name):
        return GOPRO_HERO13_METADATA

    return None


def _looks_like_gopro_media_name(name: str) -> bool:
    if len(name) < 8:
        return False
    prefix = name[:2]
    if prefix not in {"GP", "GX", "GH"}:
        return False
    return name[2:8].isdigit()
