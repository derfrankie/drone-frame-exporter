from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from core.dng import _build_makedng_command, export_linear_dng_from_tiff
from core.errors import FrameExtractionError


def test_build_makedng_command_uses_linear_dng_metadata() -> None:
    command = _build_makedng_command(
        "/usr/local/bin/dnglab",
        Path("frame.tiff"),
        Path("frame.dng"),
    )

    assert command[:2] == ["/usr/local/bin/dnglab", "makedng"]
    assert "--input" in command
    assert "frame.tiff" in command
    assert "--output" in command
    assert "frame.dng" in command
    assert "--unique-camera-model" in command
    assert "Hover Frame Extractor Linear RGB" in command
    assert "--matrix1" in command
    assert "XYZ_sRGB_D65" in command
    assert "--linearization" in command
    assert "16bit_sRGB_invert" in command
    assert "--wb" not in command


def test_build_makedng_command_writes_as_shot_white_balance() -> None:
    command = _build_makedng_command(
        "/usr/local/bin/dnglab",
        Path("frame.tiff"),
        Path("frame.dng"),
        as_shot_neutral=(0.445217, 1.0, 0.719101),
    )

    assert "--wb" in command
    assert command[command.index("--wb") + 1] == "0.445217,1,0.719101"


def test_export_linear_dng_from_tiff_wraps_dnglab_failure(tmp_path, monkeypatch) -> None:
    def fake_require_tool(name: str) -> str:
        assert name == "dnglab"
        return "/usr/local/bin/dnglab"

    def fake_run(command, capture_output, text, check):
        return subprocess.CompletedProcess(command, returncode=1, stderr="unsupported input")

    monkeypatch.setattr("core.dng.require_tool", fake_require_tool)
    monkeypatch.setattr("core.dng.subprocess.run", fake_run)

    with pytest.raises(FrameExtractionError, match="unsupported input"):
        export_linear_dng_from_tiff(tmp_path / "frame.tiff", tmp_path / "frame.dng")
