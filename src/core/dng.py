from __future__ import annotations

import subprocess
from pathlib import Path

from core.errors import FrameExtractionError
from core.utils import require_tool

EXPERIMENTAL_DNG_FORMAT = "dng"


def export_linear_dng_from_tiff(
    tiff_path: Path,
    output_path: Path,
    as_shot_neutral: tuple[float, float, float] | None = None,
) -> None:
    dnglab = require_tool("dnglab")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    command = _build_makedng_command(dnglab, tiff_path, output_path, as_shot_neutral)
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise FrameExtractionError(
            result.stderr.strip() or f"dnglab failed to export DNG: {output_path}"
        )


def _build_makedng_command(
    dnglab: str,
    tiff_path: Path,
    output_path: Path,
    as_shot_neutral: tuple[float, float, float] | None = None,
) -> list[str]:
    command = [
        dnglab,
        "makedng",
        "--input",
        str(tiff_path),
        "--output",
        str(output_path),
        "--dng-backward-version",
        "1.4",
        "--colorimetric-reference",
        "scene",
        "--unique-camera-model",
        "Hover Frame Extractor Linear RGB",
        "--make",
        "Hover Frame Extractor",
        "--model",
        "Video Frame",
        "--matrix1",
        "XYZ_sRGB_D65",
        "--illuminant1",
        "D65",
        "--linearization",
        "16bit_sRGB_invert",
    ]
    if as_shot_neutral is not None:
        command.extend(["--wb", _format_white_balance(as_shot_neutral)])
    command.append("-f")
    return command


def _format_white_balance(as_shot_neutral: tuple[float, float, float]) -> str:
    return ",".join(f"{channel:.6g}" for channel in as_shot_neutral)
