from __future__ import annotations

from bisect import bisect_left
import csv
import math
from statistics import median
from datetime import datetime, timezone
from importlib import import_module
from pathlib import Path

import gpxpy

from core.errors import GpxError
from core.models import GpxPoint
from core.utils import ensure_utc


class GpxTrackIndex:
    def __init__(self, points: list[GpxPoint]) -> None:
        if not points:
            raise GpxError("GPX file contains no timestamped track points.")
        self.video_start_time: datetime | None = None
        self.points = sorted(points, key=lambda point: point.timestamp)
        self._timestamps = [point.timestamp for point in self.points]

    @property
    def start_time(self) -> datetime:
        return self.points[0].timestamp

    @property
    def end_time(self) -> datetime:
        return self.points[-1].timestamp

    def contains_time(self, target_time: datetime) -> bool:
        normalized = ensure_utc(target_time)
        return self.start_time <= normalized <= self.end_time

    def distance_to_range_seconds(self, target_time: datetime) -> float:
        normalized = ensure_utc(target_time)
        if normalized < self.start_time:
            return (self.start_time - normalized).total_seconds()
        if normalized > self.end_time:
            return (normalized - self.end_time).total_seconds()
        return 0.0

    def nearest_point(self, target_time: datetime) -> GpxPoint:
        normalized = ensure_utc(target_time)
        position = bisect_left(self._timestamps, normalized)
        if position <= 0:
            return self.points[0]
        if position >= len(self.points):
            return self.points[-1]

        before = self.points[position - 1]
        after = self.points[position]
        before_delta = abs((normalized - before.timestamp).total_seconds())
        after_delta = abs((after.timestamp - normalized).total_seconds())
        return before if before_delta <= after_delta else after

    def point_at_index(self, index: int) -> GpxPoint:
        bounded = min(max(index, 0), len(self.points) - 1)
        return self.points[bounded]

    def point_at_ratio(self, ratio: float) -> tuple[int, GpxPoint]:
        bounded_ratio = min(max(ratio, 0.0), 1.0)
        index = int(round((len(self.points) - 1) * bounded_ratio))
        return index, self.points[index]

    def downsampled_points(self, max_points: int = 1400) -> list[tuple[int, GpxPoint]]:
        if len(self.points) <= max_points:
            return list(enumerate(self.points))
        step = max(1, len(self.points) // max_points)
        samples = [(index, self.points[index]) for index in range(0, len(self.points), step)]
        if samples[-1][0] != len(self.points) - 1:
            samples.append((len(self.points) - 1, self.points[-1]))
        return samples

    def sampled_points_by_seconds(self, interval_seconds: float = 5.0) -> list[tuple[int, GpxPoint]]:
        if not self.points:
            return []
        samples: list[tuple[int, GpxPoint]] = [(0, self.points[0])]
        last_timestamp = self.points[0].timestamp
        for index, point in enumerate(self.points[1:], start=1):
            if (point.timestamp - last_timestamp).total_seconds() >= interval_seconds:
                samples.append((index, point))
                last_timestamp = point.timestamp
        if samples[-1][0] != len(self.points) - 1:
            samples.append((len(self.points) - 1, self.points[-1]))
        return samples


def load_track(track_path: Path) -> GpxTrackIndex:
    suffix = track_path.suffix.lower()
    if suffix == ".gpx":
        return load_gpx_track(track_path)
    if suffix == ".fit":
        return load_fit_track(track_path)
    if suffix == ".csv":
        return load_hover_csv_track(track_path)
    raise GpxError(f"Unsupported track file type: {track_path.suffix or 'none'}. Use .gpx, .fit or Hover .csv.")


def load_gpx_track(gpx_path: Path) -> GpxTrackIndex:
    if not gpx_path.exists():
        raise GpxError(f"GPX file does not exist: {gpx_path}")

    with gpx_path.open("r", encoding="utf-8") as handle:
        parsed = gpxpy.parse(handle)

    points: list[GpxPoint] = []
    for track in parsed.tracks:
        for segment in track.segments:
            for point in segment.points:
                if point.time is None:
                    continue
                points.append(
                    GpxPoint(
                        timestamp=ensure_utc(point.time),
                        latitude=point.latitude,
                        longitude=point.longitude,
                        elevation=point.elevation,
                    )
                )

    if not points:
        raise GpxError("GPX file has no usable points with timestamps.")

    return GpxTrackIndex(points)


def load_fit_track(fit_path: Path) -> GpxTrackIndex:
    if not fit_path.exists():
        raise GpxError(f"FIT file does not exist: {fit_path}")

    try:
        fitparse = import_module("fitparse")
    except ImportError as exc:
        raise GpxError("FIT support requires the optional dependency 'fitparse'. Reinstall the app dependencies.") from exc

    points: list[GpxPoint] = []
    try:
        fit_file = fitparse.FitFile(str(fit_path))
        for record in fit_file.get_messages("record"):
            timestamp = record.get_value("timestamp")
            latitude = _normalize_fit_coordinate(record.get_value("position_lat"))
            longitude = _normalize_fit_coordinate(record.get_value("position_long"))
            if timestamp is None or latitude is None or longitude is None:
                continue
            points.append(
                GpxPoint(
                    timestamp=ensure_utc(timestamp),
                    latitude=latitude,
                    longitude=longitude,
                    elevation=_first_present(
                        record.get_value("enhanced_altitude"),
                        record.get_value("altitude"),
                    ),
                )
            )
    except GpxError:
        raise
    except Exception as exc:
        raise GpxError(f"Could not read FIT file: {fit_path}") from exc

    if not points:
        raise GpxError("FIT file has no usable points with timestamps and coordinates.")

    return GpxTrackIndex(points)


def _normalize_fit_coordinate(value) -> float | None:
    if value is None:
        return None
    coordinate = float(value)
    if abs(coordinate) > 180.0:
        coordinate = coordinate * (180.0 / 2**31)
    return coordinate


def _first_present(*values):
    for value in values:
        if value is not None:
            return value
    return None


def load_hover_csv_track(path: Path) -> GpxTrackIndex:
    """Read Hover telemetry; UTC and presentation times are milliseconds.

    Derive video zero independently of GPS availability, so a delayed first
    fix does not shift the flight track to the start of the video.
    """
    points: list[GpxPoint] = []
    starts: list[float] = []
    try:
        with path.open(encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            required = {"utc_time", "presentation_time", "latitude", "longitude"}
            if not required.issubset(reader.fieldnames or []):
                raise GpxError("Hover CSV requires utc_time, presentation_time, latitude and longitude columns.")
            for row in reader:
                try:
                    utc_ms = float(row["utc_time"])
                    presentation_ms = float(row["presentation_time"])
                    if not math.isfinite(utc_ms) or not math.isfinite(presentation_ms) or utc_ms <= 0 or presentation_ms < 0:
                        continue
                    timestamp = datetime.fromtimestamp(utc_ms / 1000, timezone.utc)
                    starts.append((utc_ms - presentation_ms) / 1000)
                    latitude = float(row["latitude"])
                    longitude = float(row["longitude"])
                    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
                        continue
                except (ValueError, TypeError, OverflowError, OSError):
                    continue
                try:
                    elevation = float(row.get("altitude") or "nan")
                except (ValueError, TypeError):
                    elevation = float("nan")
                points.append(GpxPoint(timestamp, latitude, longitude, elevation if math.isfinite(elevation) else None))
    except (OSError, UnicodeError, csv.Error) as exc:
        raise GpxError(f"Could not read Hover CSV: {path}") from exc
    if not points:
        raise GpxError("Hover CSV has no usable GPS points with timestamps and coordinates.")
    track = GpxTrackIndex(points)
    track.video_start_time = datetime.fromtimestamp(median(starts), timezone.utc)
    return track


def find_hover_track(video_path: Path) -> tuple[Path, GpxTrackIndex] | None:
    """Find a usable matching sidecar beside the video or in Trajectory.

    Exact stems take precedence over Hover's stem-identifier filenames.
    Never pick an unrelated flight merely because it shares a directory.
    """
    try:
        directories = [video_path.parent] + sorted(
            p for p in video_path.parent.iterdir() if p.is_dir() and p.name.lower() == "trajectory"
        )
        stem = video_path.stem.lower()
        for directory in directories:
            candidates = sorted(
                (p for p in directory.iterdir() if p.is_file() and p.suffix.lower() == ".csv"
                 and (p.stem.lower() == stem or p.stem.lower().startswith(stem + "-"))),
                key=lambda p: (p.stem.lower() != stem, p.name.lower()),
            )
            for path in candidates:
                try:
                    return path, load_hover_csv_track(path)
                except GpxError:
                    continue
    except OSError:
        return None
    return None
