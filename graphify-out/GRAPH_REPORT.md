# Graph Report - hover-frame-extractor  (2026-12-10)

## Corpus Check
- 49 files · ~22,938 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 7 file(s) not represented in the graph (top: (none) 4, .command 2, .gpx 1)

## Summary
- 533 nodes · 1436 edges · 19 communities (12 shown, 7 thin omitted)
- Extraction: 89% EXTRACTED · 11% INFERRED · 0% AMBIGUOUS · INFERRED: 165 edges (avg confidence: 0.89)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `94850ba5`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Desktop Interaction and Playback
- Video and Metadata Services
- CLI and Track Loading
- Track Synchronization and Presentation
- Frame Export and Manifests
- GoPro Color and Editability
- Camera Detection and Metadata
- launcher.py
- Web Map Bridge
- footage_import.py
- ._persist_project_state_if_ready
- macOS Package Dependencies
- main.py
- Project Package Metadata

## God Nodes (most connected - your core abstractions)
1. `DroneFrameExtractorWindow` - 74 edges
2. `GpxTrackIndex` - 50 edges
3. `GpxPoint` - 41 edges
4. `VideoMetadata` - 36 edges
5. `resolve_frame_time()` - 23 edges
6. `TrackMapWidget` - 21 edges
7. `inspect_video()` - 20 edges
8. `ImportDialog` - 19 edges
9. `export_frames()` - 19 edges
10. `ensure_utc()` - 18 edges

## Surprising Connections (you probably didn't know these)
- `macOS crash when opening a video` --references--> `inspect_video()`  [INFERRED]
  docs/macos_video_open_crash.md → src/core/video.py
- `Visual individual-photo selection` --semantically_similar_to--> `Visual frame selection workflow`  [INFERRED] [semantically similar]
  docs/notes.md → README.md
- `test_gpx_point_keeps_optional_altitude()` --uses--> `GpxPoint`  [INFERRED]
  tests/test_export.py → src/core/models.py
- `GoPro color and WB telemetry` --references--> `VideoMetadata`  [EXTRACTED]
  docs/gopro_color_preservation_report.md → src/core/models.py
- `Fine sync and coarse hour shift` --semantically_similar_to--> `Export-only timestamp shift`  [INFERRED] [semantically similar]
  docs/notes.md → README.md

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Lightroom editing stress suite** — docs_gopro_raw_vs_video_editability_experiment_highlight_recovery, docs_gopro_raw_vs_video_editability_experiment_shadow_lift, docs_gopro_raw_vs_video_editability_experiment_wb_flexibility, docs_gopro_raw_vs_video_editability_experiment_grading_headroom, docs_gopro_raw_vs_video_editability_experiment_adaptive_profile [EXTRACTED 1.00]

## Communities (19 total, 7 thin omitted)

### Community 0 - "Desktop Interaction and Playback"
Cohesion: 0.06
Nodes (4): DroneFrameExtractorWindow, _format_ms(), MarkerEntry, is_wide_gamut_source()

### Community 1 - "Video and Metadata Services"
Cohesion: 0.07
Nodes (40): macOS crash when opening a video, _build_makedng_command(), export_linear_dng_from_tiff(), _format_white_balance(), FrameExtractionError, ToolMissingError, VideoInspectionError, write_image_metadata() (+32 more)

### Community 2 - "CLI and Track Loading"
Cohesion: 0.11
Nodes (17): GpxError, find_hover_track(), _first_present(), load_fit_track(), load_gpx_track(), load_hover_csv_track(), load_track(), _normalize_fit_coordinate() (+9 more)

### Community 3 - "Track Synchronization and Presentation"
Cohesion: 0.09
Nodes (32): Local-first desktop and CLI app, _load_track_for_video_sync(), build_track_markers(), build_track_samples(), TrackMarker, TrackSample, SyncConfigurationError, GpxTrackIndex (+24 more)

### Community 4 - "Frame Export and Manifests"
Cohesion: 0.11
Nodes (30): _apply_export_shift(), build_manifest_filename(), build_output_filename(), _build_output_path(), export_frames(), _find_candidate_manifests(), load_exported_frame_seconds(), _read_manifest_records() (+22 more)

### Community 5 - "GoPro Color and Editability"
Cohesion: 0.06
Nodes (26): Full-range BT.709 stream tags, GoPro color and WB telemetry, GoPro GPR sensor RAW, Original MP4 preservation master, 16-bit TIFF with metadata sidecar, Current versus corrected DNG prototype, GoPro HERO13 color preservation findings, Per-frame Auto WB telemetry (+18 more)

### Community 6 - "Camera Detection and Metadata"
Cohesion: 0.17
Nodes (18): CameraMetadata, detect_camera_metadata(), detect_camera_metadata_from_path(), _hover_metadata_for_resolution(), _looks_like_gopro_media_name(), _looks_like_hover_media_name(), _looks_like_hover_media_path(), _camera_metadata_args() (+10 more)

### Community 7 - "launcher.py"
Cohesion: 0.29
Nodes (5): _bootstrap(), main(), main(), _configure_qt_runtime(), run_ui()

### Community 9 - "Web Map Bridge"
Cohesion: 0.06
Nodes (13): MapPanel, _web_map_enabled(), TrackMapWidget, _leaflet_document(), LeafletMapWidget, _map_state_payload(), MapBridge, test_leaflet_document_includes_osm_and_satellite_layers() (+5 more)

### Community 10 - "footage_import.py"
Cohesion: 0.10
Nodes (19): ImportDialog, ImportTask, _check_cancelled(), _copy_file(), copy_footage(), advance(), CopyResult, Footage (+11 more)

### Community 11 - "._persist_project_state_if_ready"
Cohesion: 0.21
Nodes (14): _find_state_by_path(), load_video_project_state(), _optional_float(), _optional_str(), _parse_video_project_state(), project_state_path_for_video(), save_video_project_state(), VideoProjectState (+6 more)

### Community 13 - "main.py"
Cohesion: 0.13
Nodes (12): _build_preview_markers(), export_command(), inspect_gpx_command(), inspect_track_command(), inspect_video_command(), _parse_frame_values(), _parse_iso_datetime(), preview_map_command() (+4 more)

## Knowledge Gaps
- **2 isolated node(s):** `drone-frame-extractor`, `Per-frame Auto WB telemetry`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 96 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **7 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `DroneFrameExtractorWindow` connect `Desktop Interaction and Playback` to `._persist_project_state_if_ready`, `footage_import.py`, `Track Synchronization and Presentation`, `launcher.py`?**
  _High betweenness centrality (0.190) - this node is a cross-community bridge._
- **Are the 21 inferred relationships involving `GpxTrackIndex` (e.g. with `build_track_markers()` and `build_track_samples()`) actually correct?**
  _`GpxTrackIndex` has 21 INFERRED edges - model-reasoned connections that need verification._
- **What connects `drone-frame-extractor`, `Per-frame Auto WB telemetry` to the rest of the system?**
  _2 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Desktop Interaction and Playback` be split into smaller, more focused modules?**
  _Cohesion score 0.05886075949367089 - nodes in this community are weakly interconnected._
- **Why does `VideoMetadata` connect `Track Synchronization and Presentation` to `Desktop Interaction and Playback`, `Video and Metadata Services`, `Frame Export and Manifests`, `GoPro Color and Editability`, `Camera Detection and Metadata`?**
  _High betweenness centrality (0.142) - this node is a cross-community bridge._
- **Are the 17 inferred relationships involving `GpxPoint` (e.g. with `TrackMapWidget` and `GpxTrackIndex`) actually correct?**
  _`GpxPoint` has 17 INFERRED edges - model-reasoned connections that need verification._
- **Should `Video and Metadata Services` be split into smaller, more focused modules?**
  _Cohesion score 0.07373271889400922 - nodes in this community are weakly interconnected._