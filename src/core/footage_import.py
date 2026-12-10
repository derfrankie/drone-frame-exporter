from __future__ import annotations

import os
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile
from unicodedata import normalize

from core.camera import GOPRO_HERO13_METADATA, HOVER_PRO_MAX_METADATA, detect_camera_metadata_from_path

IMPORT_PROGRESS_MAX = 1000


@dataclass(frozen=True)
class Footage:
    hover_videos: tuple[Path, ...]
    hover_csvs: tuple[Path, ...]
    gopro_videos: tuple[Path, ...]
    raw_images: tuple[Path, ...]
    unknown_videos: tuple[Path, ...]


@dataclass(frozen=True)
class CopyResult:
    copied: int
    already_present: int
    destinations: tuple[Path, ...]


@dataclass(frozen=True)
class ImportProgress:
    file_type: str
    file_index: int
    file_count: int
    filename: str
    destination: Path
    type_value: int
    overall_value: int


class ImportCancelled(Exception):
    pass


def _check_cancelled(cancelled: Callable[[], bool]) -> None:
    if cancelled():
        raise ImportCancelled


def _raise_walk_error(error: OSError) -> None:
    raise error


def scan_footage(source: Path, video_target: Path, cancelled: Callable[[], bool]) -> Footage:
    source = source.resolve(strict=True)
    target = video_target.resolve(strict=True)
    outputs = {str(target / name).casefold() for name in ("hover", "goPro")}
    if str(source).casefold() in outputs:
        raise ValueError("Choose an import folder outside the hover or goPro destination.")

    hover_videos: list[Path] = []
    hover_csvs: list[Path] = []
    adjacent_csvs: list[Path] = []
    gopro_videos: list[Path] = []
    raw_images: list[Path] = []
    unknown_videos: list[Path] = []
    hover_folders: set[Path] = set()
    for folder, directories, filenames in os.walk(source, onerror=_raise_walk_error):
        _check_cancelled(cancelled)
        directory = Path(folder)
        if any(name.casefold() == ".hover" for name in directories):
            hover_folders.add(directory)
        directories[:] = sorted(
            name for name in directories
            if (not name.startswith(".") or name.casefold() == ".hover")
            and str(directory / name).casefold() not in outputs
        )
        telemetry_folder = any(
            part.casefold() in {".hover", "trajectory"}
            for part in directory.relative_to(source).parts
        ) or directory.name.casefold() in {".hover", "trajectory"}
        for name in sorted(filenames):
            path = directory / name
            if name.startswith(".") or path.is_symlink():
                continue
            suffix = path.suffix.casefold()
            if suffix == ".mp4":
                camera = detect_camera_metadata_from_path(path)
                if camera == GOPRO_HERO13_METADATA:
                    gopro_videos.append(path)
                elif camera == HOVER_PRO_MAX_METADATA or any(parent in hover_folders for parent in path.parents):
                    hover_videos.append(path)
                else:
                    unknown_videos.append(path)
            elif suffix == ".csv":
                (hover_csvs if telemetry_folder else adjacent_csvs).append(path)
            elif suffix == ".gpr":
                raw_images.append(path)

    hover_clips = {(path.parent, path.stem.casefold()) for path in hover_videos}
    for path in adjacent_csvs:
        stem = path.stem.casefold()
        if (path.parent, stem) in hover_clips or any(
            (path.parent, stem[:index]) in hover_clips for index, character in enumerate(stem) if character == "-"
        ):
            hover_csvs.append(path)
    return Footage(
        tuple(hover_videos), tuple(hover_csvs), tuple(gopro_videos), tuple(raw_images), tuple(unknown_videos)
    )


def copy_footage(
    footage: Footage,
    video_target: Path,
    image_target: Path | None,
    progress: Callable[[ImportProgress], None],
    cancelled: Callable[[], bool],
) -> CopyResult:
    video_target = video_target.resolve(strict=True)
    groups = [
        ("Hover CSV", footage.hover_csvs, video_target / "hover"),
        ("Hover MP4", footage.hover_videos, video_target / "hover"),
        ("GoPro MP4", footage.gopro_videos, video_target / "goPro"),
    ]
    if footage.raw_images:
        if image_target is None:
            raise ValueError("Choose a destination for the GPR images.")
        groups.append(("GoPro GPR", footage.raw_images, image_target.resolve(strict=True)))

    batches: dict[str, list[tuple[Path, Path, int]]] = {}
    seen: dict[str, Path] = {}
    for file_type, files, folder in groups:
        if not files:
            continue
        transfers = batches[file_type] = []
        folder = folder.resolve()
        for source in files:
            _check_cancelled(cancelled)
            target = folder / source.name
            key = normalize("NFC", str(target)).casefold()
            if key in seen:
                raise ValueError(f"Two source files would copy to {target}:\n{seen[key]}\n{source}")
            seen[key] = source
            transfers.append((source, target, source.stat().st_size))

    total = sum(size for transfers in batches.values() for _, _, size in transfers)
    processed = copied = already_present = 0
    for batch_index, (file_type, transfers) in enumerate(batches.items(), 1):
        batch_size = sum(size for _, _, size in transfers)
        batch_processed = 0
        for index, (source, target, size) in enumerate(transfers, 1):
            last_update: ImportProgress | None = None

            def advance(byte_count: int, *, file_complete: bool = False) -> None:
                nonlocal processed, batch_processed, last_update
                processed += byte_count
                batch_processed += byte_count
                type_complete = file_complete and index == len(transfers)
                overall_complete = type_complete and batch_index == len(batches)
                update = ImportProgress(
                    file_type, index, len(transfers), source.name, target.parent,
                    _progress_value(batch_processed, batch_size, type_complete),
                    _progress_value(processed, total, overall_complete),
                )
                if update != last_update:
                    progress(update)
                    last_update = update

            _check_cancelled(cancelled)
            advance(0)
            target.parent.mkdir(parents=True, exist_ok=True)
            if _copy_file(source, target, size, advance, cancelled):
                copied += 1
            else:
                already_present += 1
            advance(0, file_complete=True)
    destinations = tuple(dict.fromkeys(transfers[0][1].parent for transfers in batches.values()))
    return CopyResult(copied, already_present, destinations)


def _progress_value(processed: int, total: int, complete: bool) -> int:
    if complete:
        return IMPORT_PROGRESS_MAX
    return min(IMPORT_PROGRESS_MAX - 1, processed * IMPORT_PROGRESS_MAX // max(1, total))


def _copy_file(
    source: Path,
    target: Path,
    size: int,
    advance: Callable[[int], None],
    cancelled: Callable[[], bool],
) -> bool:
    chunk_size = 4 * 1024 * 1024
    if target.is_symlink():
        raise FileExistsError(f"The destination is a symbolic link. Choose another folder: {target}")
    if target.exists():
        if target.samefile(source):
            advance(size)
            return False
        if target.is_file() and target.stat().st_size == size:
            with source.open("rb") as original, target.open("rb") as existing:
                while chunk := original.read(chunk_size):
                    _check_cancelled(cancelled)
                    if chunk != existing.read(chunk_size):
                        break
                    advance(len(chunk))
                else:
                    if not existing.read(1):
                        return False
        raise FileExistsError(f"A different file already exists at {target}. Choose another folder.")

    temporary_path: Path | None = None
    try:
        with source.open("rb") as original, NamedTemporaryFile(
            mode="wb", prefix=".footage-import-", suffix=".part", dir=target.parent, delete=False
        ) as temporary:
            temporary_path = Path(temporary.name)
            while chunk := original.read(chunk_size):
                _check_cancelled(cancelled)
                temporary.write(chunk)
                advance(len(chunk))
            if temporary.tell() != size:
                raise OSError(f"The source file changed during import: {source}")
        source_stat = source.stat()
        os.utime(temporary_path, ns=(source_stat.st_atime_ns, source_stat.st_mtime_ns))
        _check_cancelled(cancelled)
        # Reserve the name exclusively, then publish the complete file on the same filesystem.
        with target.open("xb"):
            pass
        try:
            temporary_path.replace(target)
        except OSError:
            target.unlink()
            raise
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
    return True
