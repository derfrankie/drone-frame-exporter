from __future__ import annotations

import math
import re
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

HOVER_PRO_MAX_SENSOR_DIAGONAL_MM = 16.0 / 1.3
HOVER_PRO_MAX_DIAGONAL_FOV_DEGREES = 107.0

HOVER_PRO_MAX_METADATA = CameraMetadata(
    make="HOVERAir",
    model="Hover Pro Max",
    unique_camera_model="HOVERAir Hover Pro Max",
    lens_model="16mm wide-angle",
    focal_length_mm=round(
        HOVER_PRO_MAX_SENSOR_DIAGONAL_MM
        / (2 * math.tan(math.radians(HOVER_PRO_MAX_DIAGONAL_FOV_DEGREES / 2))),
        1,
    ),
    focal_length_35mm=16,
)

HOVER_X1_METADATA = CameraMetadata(
    make="HOVERAir",
    model="X1",
    unique_camera_model="HOVERAir X1",
)


def detect_camera_metadata(video_metadata: VideoMetadata) -> CameraMetadata | None:
    if _looks_like_hover_media_path(video_metadata.path):
        return _hover_metadata_for_resolution(video_metadata.width, video_metadata.height)
    return detect_camera_metadata_from_path(video_metadata.path)


def detect_camera_metadata_from_path(path: Path) -> CameraMetadata | None:
    name = path.name.upper()
    stem = path.stem.upper()
    parent_parts = {part.upper() for part in path.parts}

    if _looks_like_hover_media_name(stem):
        return HOVER_PRO_MAX_METADATA

    if any(re.fullmatch(r"(?:[0-9]{3})?GOPRO", part) for part in parent_parts) or _looks_like_gopro_media_name(name):
        return GOPRO_HERO13_METADATA

    return None


def _hover_metadata_for_resolution(width: int | None, height: int | None) -> CameraMetadata:
    if width is None or height is None:
        return HOVER_PRO_MAX_METADATA
    if max(width, height) > 2704:
        return HOVER_PRO_MAX_METADATA
    return HOVER_X1_METADATA


def _looks_like_hover_media_path(path: Path) -> bool:
    return _looks_like_hover_media_name(path.stem.upper())


def _looks_like_hover_media_name(stem: str) -> bool:
    return stem.startswith("HOVER_") or "X1PROMAX" in stem or "X1_PROMAX" in stem


def _looks_like_gopro_media_name(name: str) -> bool:
    if len(name) < 8:
        return False
    prefix = name[:2]
    if prefix not in {"GP", "GX", "GH"}:
        return False
    return name[2:8].isdigit()
