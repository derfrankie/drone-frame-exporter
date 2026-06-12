from __future__ import annotations

from datetime import datetime
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from app.services.presentation import build_track_markers
from core.errors import DroneFrameExtractorError
from core.export import export_frames
from core.gpx import load_track
from core.map_preview import write_track_preview_html
from core.models import ExportFrameRequest
from core.sync import (
    REFERENCE_VIDEO_FIRST,
    SYNC_MODE_ABSOLUTE_VIDEO,
    SYNC_MODE_OFFSET,
    SYNC_MODE_RELATIVE_START,
)
from core.video import apply_embedded_gps_start_time, inspect_video, is_wide_gamut_source, load_embedded_gps_track

app = typer.Typer(help="Extract frames from local drone videos and sync them with GPX/FIT tracks.")
console = Console()


@app.command("inspect-video")
def inspect_video_command(video: Path = typer.Option(..., exists=True, dir_okay=False, file_okay=True)) -> None:
    """Show detected video metadata from ffprobe."""
    metadata = inspect_video(video)
    table = Table(title="Video Metadata")
    table.add_column("Field")
    table.add_column("Value")
    table.add_row("Path", str(metadata.path))
    table.add_row("Duration", f"{metadata.duration_seconds or 'unknown'}")
    table.add_row("Dimensions", f"{metadata.width or '?'}x{metadata.height or '?'}")
    table.add_row("FPS", f"{metadata.fps or 'unknown'}")
    table.add_row("Creation Time", metadata.creation_time.isoformat() if metadata.creation_time else "missing")
    table.add_row("Format", metadata.raw_format_name or "unknown")
    table.add_row("Codec", metadata.codec_name or "unknown")
    table.add_row("Pixel Format", metadata.pixel_format or "unknown")
    table.add_row("Bit Depth", str(metadata.bit_depth or "unknown"))
    table.add_row("Color Primaries", metadata.color_primaries or "unknown")
    table.add_row("Color Transfer", metadata.color_transfer or "unknown")
    table.add_row("Recommended Export", "tiff" if is_wide_gamut_source(metadata) else "jpg")
    table.add_row("Embedded GPS", metadata.embedded_gps_format or "none")
    console.print(table)


@app.command("inspect-track")
def inspect_track_command(track: Path = typer.Option(..., exists=True, dir_okay=False, file_okay=True)) -> None:
    """Show basic GPX/FIT timing information."""
    index = load_track(track)
    table = Table(title="Track Info")
    table.add_column("Field")
    table.add_column("Value")
    table.add_row("Path", str(track))
    table.add_row("Start", index.start_time.isoformat())
    table.add_row("End", index.end_time.isoformat())
    table.add_row("Point Count", str(len(index.points)))
    console.print(table)


@app.command("inspect-gpx")
def inspect_gpx_command(gpx: Path = typer.Option(..., exists=True, dir_okay=False, file_okay=True)) -> None:
    """Show basic GPX/FIT timing information."""
    inspect_track_command(gpx)


@app.command("export")
def export_command(
    video: Path = typer.Option(..., exists=True, dir_okay=False, file_okay=True),
    gpx: Path | None = typer.Option(None, exists=True, dir_okay=False, file_okay=True, help="Optional .gpx or .fit track."),
    output_dir: Path = typer.Option(..., "--out", file_okay=False, dir_okay=True),
    times: str | None = typer.Option(
        None,
        help="Comma-separated video times in seconds, for example 12.5,44.2,91.0.",
    ),
    frame: list[float] = typer.Option(
        None,
        help="Optional compatibility mode: repeat --frame for each video position in seconds.",
    ),
    sync_mode: str = typer.Option(
        SYNC_MODE_OFFSET,
        help="offset, relative-start, or absolute-video",
    ),
    offset_seconds: float | None = typer.Option(None, help="Used in manual-offset mode."),
    shift_hours: float = typer.Option(
        0.0,
        help="Shift video timestamps by whole or fractional hours to match GPX UTC timing.",
    ),
    reference_mode: str = typer.Option(REFERENCE_VIDEO_FIRST, help="video-first or gpx-first"),
    start_time: str | None = typer.Option(
        None, help="ISO-8601 timestamp for relative-start mode, for example 2025-06-01T08:30:00Z."
    ),
    jpg_quality: int = typer.Option(10, min=2, max=31, help="Lower means better quality in ffmpeg."),
    export_format: str = typer.Option("jpg", help="jpg, tiff, or experimental dng"),
    manifest_format: str = typer.Option("json", help="json or csv"),
) -> None:
    """Export selected frames, write EXIF, and generate a manifest."""
    try:
        frame_values = _parse_frame_values(times=times, frame=frame)
        video_metadata = inspect_video(video)
        gpx_index = _load_track_for_video_sync(video, video_metadata, gpx)
        relative_start_time = _parse_iso_datetime(start_time) if start_time else None
        frame_requests = [ExportFrameRequest(frame_seconds=value) for value in frame_values]
        records, manifest_path = export_frames(
            video_metadata=video_metadata,
            gpx_index=gpx_index,
            output_dir=output_dir,
            frames=frame_requests,
            sync_mode=sync_mode,
            offset_seconds=offset_seconds,
            relative_start_time=relative_start_time,
            shift_hours=shift_hours,
            reference_mode=reference_mode,
            jpg_quality=jpg_quality,
            export_format=export_format,
            manifest_format=manifest_format,
        )
    except typer.BadParameter as exc:
        console.print(f"[red]Argument error:[/red] {exc}")
        raise typer.Exit(code=2) from exc
    except DroneFrameExtractorError as exc:
        console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(code=1) from exc
    except Exception as exc:  # pragma: no cover - last-resort UX guard
        console.print(f"[red]Unexpected error:[/red] {exc}")
        raise typer.Exit(code=1) from exc

    table = Table(title="Exported Frames")
    table.add_column("Frame (s)")
    table.add_column("Resolved Time")
    table.add_column("GPS")
    table.add_column("Output")
    for record in records:
        gps = (
            f"{record.latitude:.6f}, {record.longitude:.6f}"
            if record.latitude is not None and record.longitude is not None
            else "n/a"
        )
        table.add_row(
            f"{record.frame_seconds:.3f}",
            record.resolved_timestamp,
            gps,
            record.output_file,
        )
    console.print(table)
    console.print(f"Manifest written to {manifest_path}")


@app.command("preview-map")
def preview_map_command(
    video: Path = typer.Option(..., exists=True, dir_okay=False, file_okay=True),
    gpx: Path = typer.Option(..., exists=True, dir_okay=False, file_okay=True, help=".gpx or .fit track."),
    out: Path = typer.Option(..., file_okay=True, dir_okay=False),
    times: str | None = typer.Option(
        None,
        help="Comma-separated video times in seconds to mark as candidate photo frames.",
    ),
    sync_mode: str = typer.Option(SYNC_MODE_OFFSET, help="offset, relative-start, or absolute-video"),
    offset_seconds: float | None = typer.Option(None, help="Used in offset mode."),
    shift_hours: float = typer.Option(
        0.0,
        help="Shift video timestamps by whole or fractional hours to match GPX UTC timing.",
    ),
    reference_mode: str = typer.Option(REFERENCE_VIDEO_FIRST, help="video-first or gpx-first"),
    start_time: str | None = typer.Option(
        None, help="ISO-8601 timestamp for relative-start mode, for example 2025-06-01T08:30:00Z."
    ),
) -> None:
    """Create a local HTML preview that places the video and selected frames on the track."""
    try:
        video_metadata = inspect_video(video)
        _load_embedded_start_time_for_sync(video, video_metadata)
        gpx_index = load_track(gpx)
        relative_start_time = _parse_iso_datetime(start_time) if start_time else None
        frame_values = _parse_frame_values(times=times, frame=None) if times else []
        markers = _build_preview_markers(
            video_metadata=video_metadata,
            gpx_index=gpx_index,
            frame_values=frame_values,
            sync_mode=sync_mode,
            offset_seconds=offset_seconds,
            relative_start_time=relative_start_time,
            shift_hours=shift_hours,
            reference_mode=reference_mode,
        )
        output_path = write_track_preview_html(
            output_path=out,
            gpx_index=gpx_index,
            markers=markers,
            title="Video Placement Preview",
        )
    except typer.BadParameter as exc:
        console.print(f"[red]Argument error:[/red] {exc}")
        raise typer.Exit(code=2) from exc
    except DroneFrameExtractorError as exc:
        console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(code=1) from exc

    console.print(f"Preview written to {output_path}")


@app.command("ui")
def ui_command(
    video: Path | None = typer.Option(None, exists=True, dir_okay=False, file_okay=True),
    gpx: Path | None = typer.Option(None, exists=True, dir_okay=False, file_okay=True, help="Optional .gpx or .fit track."),
    out: Path | None = typer.Option(None, file_okay=False, dir_okay=True),
) -> None:
    """Launch the desktop UI for visual photo selection."""
    from app.ui.launcher import run_ui

    raise typer.Exit(code=run_ui(initial_video=video, initial_gpx=gpx, initial_output_dir=out))


def _parse_iso_datetime(value: str) -> datetime:
    normalized = value.replace("Z", "+00:00")
    return datetime.fromisoformat(normalized)


def _parse_frame_values(times: str | None, frame: list[float] | None) -> list[float]:
    if times:
        try:
            values = [float(part.strip()) for part in times.split(",") if part.strip()]
        except ValueError as exc:
            raise typer.BadParameter("--times must contain only comma-separated numbers.") from exc
        if values:
            return values

    if frame:
        return frame

    raise typer.BadParameter("Provide either --times or one or more --frame values.")


def _build_preview_markers(
    video_metadata,
    gpx_index,
    frame_values: list[float],
    sync_mode: str,
    offset_seconds: float | None,
    relative_start_time: datetime | None,
    shift_hours: float,
    reference_mode: str,
) -> list[dict]:
    markers: list[dict] = []
    for marker in build_track_markers(
        video_metadata=video_metadata,
        gpx_index=gpx_index,
        frame_values=frame_values,
        sync_mode=sync_mode,
        offset_seconds=offset_seconds,
        relative_start_time=relative_start_time,
        shift_hours=shift_hours,
        reference_mode=reference_mode,
    ):
        markers.append(
            {
                "label": marker.label,
                "kind": marker.kind,
                "color": marker.color,
                "frame_seconds": marker.frame_seconds,
                "timestamp": marker.timestamp,
                "latitude": marker.latitude,
                "longitude": marker.longitude,
            }
        )
    return markers


def _load_track_for_video_sync(
    video: Path,
    video_metadata,
    gpx: Path | None,
):
    if gpx is not None:
        _load_embedded_start_time_for_sync(video, video_metadata)
        return load_track(gpx)
    embedded_track = load_embedded_gps_track(video)
    apply_embedded_gps_start_time(video_metadata, embedded_track)
    return embedded_track


def _load_embedded_start_time_for_sync(video: Path, video_metadata) -> None:
    if not video_metadata.has_embedded_gps:
        return
    try:
        embedded_track = load_embedded_gps_track(video)
    except DroneFrameExtractorError:
        return
    apply_embedded_gps_start_time(video_metadata, embedded_track)


def main() -> None:
    app()


if __name__ == "__main__":
    main()
