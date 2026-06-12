from pathlib import Path

from core.project_state import (
    PROJECT_STATE_FILENAME,
    VideoProjectState,
    load_video_project_state,
    project_state_path_for_video,
    save_video_project_state,
)


def test_project_state_path_lives_next_to_video() -> None:
    assert (
        project_state_path_for_video(Path("/videos/GX010195.MP4"))
        == Path("/videos") / PROJECT_STATE_FILENAME
    )


def test_save_and_load_video_project_state_round_trips(tmp_path) -> None:
    video = tmp_path / "GX010195.MP4"
    state = VideoProjectState(
        video_path=str(video),
        frame_seconds=[8.0, 11.0],
        gpx_path="/tracks/ride.gpx",
        gpx_source="external",
        sync_mode="offset",
        reference_mode="gpx-first",
        offset_seconds=1.25,
        relative_start_time=None,
        shift_hours=0.0,
        output_dir="/exports",
        export_format="dng",
        manifest_format="json",
        filename_middle="hero",
    )

    save_video_project_state(video, state)

    assert load_video_project_state(video) == state


def test_save_video_project_state_preserves_other_video_entries(tmp_path) -> None:
    first_video = tmp_path / "GX010195.MP4"
    second_video = tmp_path / "GX010196.MP4"

    save_video_project_state(
        first_video,
        VideoProjectState(video_path=str(first_video), frame_seconds=[1.0]),
    )
    save_video_project_state(
        second_video,
        VideoProjectState(video_path=str(second_video), frame_seconds=[2.0]),
    )

    assert load_video_project_state(first_video).frame_seconds == [1.0]
    assert load_video_project_state(second_video).frame_seconds == [2.0]
