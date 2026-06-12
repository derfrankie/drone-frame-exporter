from core.camera import GOPRO_HERO13_METADATA, HOVER_PRO_MAX_METADATA, HOVER_X1_METADATA
from core.metadata import _camera_metadata_args


def test_camera_metadata_args_include_gopro_fields() -> None:
    args = _camera_metadata_args(GOPRO_HERO13_METADATA)

    assert "-Make=GoPro" in args
    assert "-Model=HERO13 Black" in args
    assert "-UniqueCameraModel=GoPro HERO13 Black" in args
    assert "-LensModel=Standard" in args
    assert "-FocalLength=2.7" in args
    assert "-FocalLengthIn35mmFormat=16" in args


def test_camera_metadata_args_include_hover_pro_max_fields() -> None:
    args = _camera_metadata_args(HOVER_PRO_MAX_METADATA)

    assert "-Make=HOVERAir" in args
    assert "-Model=Hover Pro Max" in args
    assert "-UniqueCameraModel=HOVERAir Hover Pro Max" in args
    assert "-LensModel=16mm wide-angle" in args
    assert "-FocalLength=4.6" in args
    assert "-FocalLengthIn35mmFormat=16" in args


def test_camera_metadata_args_include_hover_x1_fields() -> None:
    args = _camera_metadata_args(HOVER_X1_METADATA)

    assert "-Make=HOVERAir" in args
    assert "-Model=X1" in args
    assert "-UniqueCameraModel=HOVERAir X1" in args
