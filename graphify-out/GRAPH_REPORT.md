# Graph Report - hover-frame-extractor  (2026-11-08)

## Corpus Check
- Corpus is ~20,109 words - fits in a single context window. You may not need a graph.

## Summary
- 478 nodes · 1286 edges · 22 communities (12 shown, 10 thin omitted)
- Extraction: 90% EXTRACTED · 10% INFERRED · 0% AMBIGUOUS · INFERRED: 124 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- Desktop Interaction and Playback
- Video and Metadata Services
- CLI and Track Loading
- Track Synchronization and Presentation
- Frame Export and Manifests
- GoPro Color and Editability
- Camera Detection and Metadata
- Native Track Map Rendering
- Documented Workflow and Sync
- Web Map Bridge
- Map Panel Coordination
- Project State Persistence
- macOS Package Dependencies
- Application Launch and Runtime
- Source Application Bootstrap
- Project Package Metadata

## God Nodes (most connected - your core abstractions)
1. `DroneFrameExtractorWindow` - 78 edges
2. `GpxTrackIndex` - 50 edges
3. `GpxPoint` - 40 edges
4. `VideoMetadata` - 35 edges
5. `resolve_frame_time()` - 23 edges
6. `TrackMapWidget` - 21 edges
7. `export_frames()` - 19 edges
8. `inspect_video()` - 19 edges
9. `ensure_utc()` - 18 edges
10. `MapPanel` - 16 edges

## Surprising Connections (you probably didn't know these)
- `Visual individual-photo selection` --semantically_similar_to--> `Visual frame selection workflow`  [INFERRED] [semantically similar]
  docs/notes.md → README.md
- `GoPro color and WB telemetry` --references--> `VideoMetadata`  [EXTRACTED]
  docs/gopro_color_preservation_report.md → src/core/models.py
- `test_gpx_point_keeps_optional_altitude()` --uses--> `GpxPoint`  [INFERRED]
  tests/test_export.py → src/core/models.py
- `Fine sync and coarse hour shift` --semantically_similar_to--> `Export-only timestamp shift`  [INFERRED] [semantically similar]
  docs/notes.md → README.md
- `test_hover_csv_without_gps_is_rejected()` --uses--> `GpxError`  [INFERRED]
  tests/test_gpx.py → src/core/errors.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Lightroom editing stress suite** — docs_gopro_raw_vs_video_editability_experiment_highlight_recovery, docs_gopro_raw_vs_video_editability_experiment_shadow_lift, docs_gopro_raw_vs_video_editability_experiment_wb_flexibility, docs_gopro_raw_vs_video_editability_experiment_grading_headroom, docs_gopro_raw_vs_video_editability_experiment_adaptive_profile [EXTRACTED 1.00]

## Communities (22 total, 10 thin omitted)

### Community 0 - "Desktop Interaction and Playback"
Cohesion: 0.06
Nodes (3): DroneFrameExtractorWindow, _format_ms(), MarkerEntry

### Community 1 - "Video and Metadata Services"
Cohesion: 0.07
Nodes (42): _build_makedng_command(), export_linear_dng_from_tiff(), _format_white_balance(), DroneFrameExtractorError, FrameExtractionError, GpxError, SyncConfigurationError, ToolMissingError (+34 more)

### Community 2 - "CLI and Track Loading"
Cohesion: 0.06
Nodes (29): _build_preview_markers(), export_command(), inspect_gpx_command(), inspect_track_command(), inspect_video_command(), _load_track_for_video_sync(), _parse_frame_values(), _parse_iso_datetime() (+21 more)

### Community 3 - "Track Synchronization and Presentation"
Cohesion: 0.11
Nodes (28): Local-first desktop and CLI app, build_track_markers(), build_track_samples(), TrackMarker, TrackSample, GpxTrackIndex, GpxPoint, VideoMetadata (+20 more)

### Community 4 - "Frame Export and Manifests"
Cohesion: 0.11
Nodes (30): _apply_export_shift(), build_manifest_filename(), build_output_filename(), _build_output_path(), export_frames(), _find_candidate_manifests(), load_exported_frame_seconds(), _read_manifest_records() (+22 more)

### Community 5 - "GoPro Color and Editability"
Cohesion: 0.11
Nodes (16): Full-range BT.709 stream tags, GoPro color and WB telemetry, GoPro GPR sensor RAW, Original MP4 preservation master, 16-bit TIFF with metadata sidecar, Current versus corrected DNG prototype, GoPro HERO13 color preservation findings, Per-frame Auto WB telemetry (+8 more)

### Community 6 - "Camera Detection and Metadata"
Cohesion: 0.17
Nodes (18): CameraMetadata, detect_camera_metadata(), detect_camera_metadata_from_path(), _hover_metadata_for_resolution(), _looks_like_gopro_media_name(), _looks_like_hover_media_name(), _looks_like_hover_media_path(), _camera_metadata_args() (+10 more)

### Community 8 - "Documented Workflow and Sync"
Cohesion: 0.14
Nodes (10): Fine sync and coarse hour shift, Original workflow design notes, Derived sync offset, Hover trajectory CSV discovery, macOS application bundle, JSON or CSV export manifest, OpenStreetMap cursor alignment, EXIF timestamps and GPS (+2 more)

### Community 9 - "Web Map Bridge"
Cohesion: 0.15
Nodes (9): _web_map_enabled(), _leaflet_document(), _map_state_payload(), MapBridge, test_leaflet_document_includes_osm_and_satellite_layers(), test_map_state_payload_uses_javascript_keys(), test_web_map_can_be_disabled_with_env(), test_web_map_can_be_enabled_with_env() (+1 more)

### Community 10 - "Map Panel Coordination"
Cohesion: 0.18
Nodes (3): MapPanel, LeafletMapWidget, test_on_load_finished_replays_pending_state_with_python_argument_names()

### Community 11 - "Project State Persistence"
Cohesion: 0.31
Nodes (11): _find_state_by_path(), load_video_project_state(), _optional_float(), _optional_str(), _parse_video_project_state(), project_state_path_for_video(), save_video_project_state(), VideoProjectState (+3 more)

### Community 13 - "Application Launch and Runtime"
Cohesion: 0.48
Nodes (3): main(), _configure_qt_runtime(), run_ui()

## Knowledge Gaps
- **2 isolated node(s):** `drone-frame-extractor`, `Per-frame Auto WB telemetry`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 87 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **10 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `DroneFrameExtractorWindow` connect `Desktop Interaction and Playback` to `Video and Metadata Services`, `Track Synchronization and Presentation`, `Frame Export and Manifests`, `Map Panel Coordination`, `Project State Persistence`, `Application Launch and Runtime`?**
  _High betweenness centrality (0.247) - this node is a cross-community bridge._
- **Are the 6 inferred relationships involving `DroneFrameExtractorWindow` (e.g. with `MapPanel` and `DroneFrameExtractorError`) actually correct?**
  _`DroneFrameExtractorWindow` has 6 INFERRED edges - model-reasoned connections that need verification._
- **What connects `drone-frame-extractor`, `Per-frame Auto WB telemetry` to the rest of the system?**
  _2 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Desktop Interaction and Playback` be split into smaller, more focused modules?**
  _Cohesion score 0.06107594936708861 - nodes in this community are weakly interconnected._
- **Why does `VideoMetadata` connect `Track Synchronization and Presentation` to `Desktop Interaction and Playback`, `Video and Metadata Services`, `CLI and Track Loading`, `Frame Export and Manifests`, `GoPro Color and Editability`, `Camera Detection and Metadata`?**
  _High betweenness centrality (0.179) - this node is a cross-community bridge._
- **Are the 21 inferred relationships involving `GpxTrackIndex` (e.g. with `build_track_markers()` and `build_track_samples()`) actually correct?**
  _`GpxTrackIndex` has 21 INFERRED edges - model-reasoned connections that need verification._
- **Should `Video and Metadata Services` be split into smaller, more focused modules?**
  _Cohesion score 0.06606990622335891 - nodes in this community are weakly interconnected._
## Build limitations

- Semantic extraction used a host agent. Its token usage is unavailable; zero counters above are placeholders, not measured zero cost. AST extraction requires no LLM tokens.
- The detected video has no audio stream. No transcript was produced; faster-whisper is also not installed.
- Graph health diagnostic found 120 dangling-endpoint edges, 1 self-loop, and 80 same-endpoint edge collapses in the undirected graph. Relationships may be incomplete; verify source before relying on a path. See graph_health.json for details.
- graphify-out/ was written into the working tree and is not ignored; it will show in git status. You can ignore it or commit the outputs your team should share. See https://docs.graphify.com/guides/team-workflows.
