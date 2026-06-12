from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

PROJECT_STATE_FILENAME = ".drone-frame-extractor-state.json"
PROJECT_STATE_VERSION = 1


@dataclass(frozen=True, slots=True)
class VideoProjectState:
    video_path: str
    frame_seconds: list[float]
    gpx_path: str | None = None
    gpx_source: str | None = None
    sync_mode: str = "offset"
    reference_mode: str = "video-first"
    offset_seconds: float | None = None
    relative_start_time: str | None = None
    shift_hours: float = 0.0
    output_dir: str | None = None
    export_format: str = "jpg"
    manifest_format: str = "json"
    filename_middle: str = ""


def project_state_path_for_video(video_path: Path) -> Path:
    return video_path.parent / PROJECT_STATE_FILENAME


def load_video_project_state(video_path: Path) -> VideoProjectState | None:
    state_path = project_state_path_for_video(video_path)
    if not state_path.exists():
        return None
    try:
        payload = json.loads(state_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    videos = payload.get("videos")
    if not isinstance(videos, dict):
        return None
    raw_state = videos.get(video_path.name)
    if not isinstance(raw_state, dict):
        raw_state = _find_state_by_path(videos, video_path)
    if not isinstance(raw_state, dict):
        return None
    return _parse_video_project_state(raw_state)


def save_video_project_state(video_path: Path, state: VideoProjectState) -> Path:
    state_path = project_state_path_for_video(video_path)
    payload: dict[str, Any] = {"version": PROJECT_STATE_VERSION, "videos": {}}
    if state_path.exists():
        try:
            loaded = json.loads(state_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            loaded = {}
        if isinstance(loaded, dict):
            payload["version"] = loaded.get("version", PROJECT_STATE_VERSION)
            videos = loaded.get("videos")
            if isinstance(videos, dict):
                payload["videos"] = videos
    payload["videos"][video_path.name] = asdict(state)
    state_path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    return state_path


def _find_state_by_path(videos: dict, video_path: Path) -> dict | None:
    for value in videos.values():
        if not isinstance(value, dict):
            continue
        raw_path = value.get("video_path")
        if not raw_path:
            continue
        try:
            candidate = Path(str(raw_path))
        except TypeError:
            continue
        if candidate == video_path or candidate.name == video_path.name:
            return value
    return None


def _parse_video_project_state(raw_state: dict) -> VideoProjectState | None:
    raw_frames = raw_state.get("frame_seconds", [])
    if not isinstance(raw_frames, list):
        return None
    frames: list[float] = []
    for value in raw_frames:
        try:
            frames.append(round(float(value), 3))
        except (TypeError, ValueError):
            continue
    video_path = raw_state.get("video_path")
    if not video_path:
        return None
    return VideoProjectState(
        video_path=str(video_path),
        frame_seconds=sorted(set(frames)),
        gpx_path=_optional_str(raw_state.get("gpx_path")),
        gpx_source=_optional_str(raw_state.get("gpx_source")),
        sync_mode=str(raw_state.get("sync_mode") or "offset"),
        reference_mode=str(raw_state.get("reference_mode") or "video-first"),
        offset_seconds=_optional_float(raw_state.get("offset_seconds")),
        relative_start_time=_optional_str(raw_state.get("relative_start_time")),
        shift_hours=_optional_float(raw_state.get("shift_hours")) or 0.0,
        output_dir=_optional_str(raw_state.get("output_dir")),
        export_format=str(raw_state.get("export_format") or "jpg"),
        manifest_format=str(raw_state.get("manifest_format") or "json"),
        filename_middle=str(raw_state.get("filename_middle") or ""),
    )


def _optional_str(value: object) -> str | None:
    if value in (None, ""):
        return None
    return str(value)


def _optional_float(value: object) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None
