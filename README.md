# Drone Frame Extractor

Local-first desktop app for picking individual still frames from drone videos, aligning them against GPX or FIT tracks, and exporting the selected images with timestamp and GPS metadata.

The main workflow is visual:

1. load a video
2. optionally load a GPX or FIT track
3. scrub to the exact frames you want
4. align video time against GPX time when needed
5. export only the selected photos

No uploads or cloud processing are required.

## Hover Pro / Pro Max trajectory CSV

Matching Hover CSV files are loaded automatically from the video's folder or its
`Trajectory` subfolder. Filenames must match the video stem, optionally followed
by `-<identifier>` (for example `HOVER_X1PROMAX_0398-ed66ce49-9343.csv`).
Files without usable coordinates are skipped; embedded GPS remains the fallback.
An explicitly selected track takes priority. Use **Use automatic GPS** to return
to automatic selection, or **Choose…** beside Track to select a Hover CSV manually.
CLI export also discovers CSVs automatically; `--gpx path/to/flight.csv` selects
one explicitly, and `inspect-track --track path/to/flight.csv` inspects it.

Hover's `utc_time` and `presentation_time` columns provide the video start time
(in milliseconds), independently of when the first GPS fix arrives. As with other
tracks, frame locations use nearest-point matching, including outside GPS coverage.

## Status

This repository is an MVP with a working desktop UI and CLI.

What already works:

- local video loading
- optional GPX/FIT loading
- visual frame selection in a PySide6 UI
- play/pause, scrubbing, and `1` / `5` frame stepping
- `Video` and `GPX` timestamp authority modes
- derived sync offset and export-only time shift controls
- GPX/FIT cursor alignment on a zoomable OpenStreetMap view
- JPG export for standard footage
- TIFF export for wide-gamut / HDR-like footage
- EXIF timestamp writing and GPS tagging through `exiftool`
- JSON or CSV manifest export
- remembered last output folder in the UI

Current limitations:

- playback performance depends heavily on Qt Multimedia codec support on the local machine
- GPX matching uses nearest-point matching, not interpolation
- macOS is the main tested platform right now
- the map baselayer uses online OpenStreetMap tiles, so internet access is needed for the basemap

## Features

- Local-first workflow
  - no uploads
  - no cloud dependency
  - local file selection and local export
- Visual still selection
  - video scrubber
  - play / pause toggle
  - `-1`, `+1`, `-5`, `+5` frame stepping
  - marker-based selection of individual photos
- Flexible sync workflow
  - `offset`
  - `relative-start`
  - `absolute-video`
  - choose whether `Video` or `GPX` is the authoritative timeline
  - second-level sync offset
  - separate export-only time shift from `-5 h` to `+5 h`
- Map-based positioning
  - zoomable OpenStreetMap-based track view
  - current video position on the track
  - track cursor scrubbing
  - align current frame to the track cursor
- Export pipeline
  - automatic export format selection
  - `jpg` for standard footage
  - `tiff` for detected wide-gamut / HDR-like footage
  - EXIF timestamp writing
  - optional GPS metadata when a track is loaded
  - JSON or CSV manifest
  - custom filename middle segment

## Tech Stack

- Python 3.11+
- PySide6
- ffmpeg / ffprobe
- fitparse
- gpxpy
- exiftool
- typer
- rich

## Installation

### 1. Install system tools

On macOS with Homebrew:

```bash
brew install ffmpeg exiftool
```

### 2. Clone the repository

```bash
git clone https://github.com/derfrankie/drone-frame-exporter.git
cd drone-frame-exporter
```

### 3. Create a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

### 4. Verify the installation

```bash
drone-frame-extractor --help
.venv/bin/pytest
```

## Launching The App

After `pip install -e .`, the easiest way to launch the GUI is:

```bash
drone-frame-extractor ui
```

You can also launch it directly through Python:

```bash
python -m app.main ui
```

To open the UI with files preloaded:

```bash
drone-frame-extractor ui \
  --video /path/to/video.mp4 \
  --gpx /path/to/track.gpx \
  --out /path/to/output
```

`--gpx` accepts `.gpx` and `.fit` tracks and is optional. If no track is loaded, exports still work and use the resolved video timestamp plus the configured sync offset. `Export Time Shift` still affects only the written export time, not the map matching.

## Desktop UI Workflow

### 1. Load your files

- choose a video
- optionally choose a GPX or FIT file
- choose an output folder

The UI remembers the last output folder you used.

### 2. Check sync settings

The Sync panel exposes:

- `Mode`
  - `offset`
  - `relative-start`
  - `absolute-video`
- `Timestamp Authority`
  - `Video`
  - `GPX`
- `Derived Offset`
  - fine adjustment in seconds
  - this is the computed or manually refined time delta between the two timelines
  - this controls sync, not export-only clock correction
- `Export Time Shift`
  - optional export-only correction from `-5 h` to `+5 h`
  - default is `0 h`
  - does not move the GPX mapping on the map
- `Relative Start`
  - used only in `relative-start` mode

When switching videos, `Derived Offset` and `Export Time Shift` carry over from the current video, including when the next video automatically loads its own Hover CSV. These current corrections take priority over older saved corrections for the next video; its saved photo markers still restore. The first video opened restores its own saved sync settings.

### 3. Scrub to the exact frame

- drag the playhead
- use `Play` / `Pause`
- use `-1 Frame`, `+1 Frame`, `-5 Frames`, `+5 Frames`
- click `Add Current Frame` to mark a photo candidate

Only marked frames are exported.

### 4. Align on the map

When a GPX or FIT file is loaded, the map shows:

- the track on a real OpenStreetMap basemap
- the current resolved video position
- the GPX cursor position
- marker locations for selected photos

You can scrub on the track and use `Sync Current Video Frame To GPX Cursor` to align the current frame against the GPX cursor.

The intended semantics are:

- `Timestamp Authority = GPX`
  - GPX is treated as the correct timeline
  - syncing derives the video start relative to the chosen GPX point
- `Timestamp Authority = Video`
  - the video timestamp is treated as the correct timeline
  - syncing derives the required offset against the GPX track

### 5. Export

The Export panel supports:

- `JPG Quality`
  - default `10`
- `Export Format`
  - automatically switches to `tiff` for detected wide-gamut / HDR-like sources
  - otherwise defaults to `jpg`
- `Manifest`
  - `json` or `csv`
- `Filename Middle`
  - inserted between the original filename stem and the export timestamp

Example output filename:

```text
HOVER_X1PROMAX_0080_hero_2024-12-31_13-40-55.tiff
```

Example manifest filename:

```text
HOVER_X1PROMAX_0080_hero_export.json
```

## CLI Usage

The CLI is useful for inspection, scripted export, and debugging the sync pipeline.

### Inspect video metadata

```bash
drone-frame-extractor inspect-video --video /path/to/video.mp4
```

### Inspect track timing

```bash
drone-frame-extractor inspect-track --track /path/to/track.gpx
```

`inspect-gpx --gpx /path/to/track.gpx` remains available as a compatibility alias and also accepts `.fit` files.

### Export selected frames with a track

```bash
drone-frame-extractor export \
  --video /path/to/video.mp4 \
  --gpx /path/to/track.fit \
  --out /path/to/output \
  --times 12.5,44.2,91.0 \
  --sync-mode offset \
  --reference-mode video-first \
  --shift-hours 0 \
  --offset-seconds 37 \
  --export-format jpg \
  --jpg-quality 10 \
  --manifest-format json
```

### Export selected frames without GPX

```bash
drone-frame-extractor export \
  --video /path/to/video.mp4 \
  --out /path/to/output \
  --times 12.5,44.2 \
  --sync-mode offset \
  --shift-hours 0 \
  --offset-seconds 37
```

Without a GPX file, the exported image still receives `DateTimeOriginal`, but no GPS fields are written.

### Export with relative-start mode

```bash
drone-frame-extractor export \
  --video /path/to/video.mp4 \
  --gpx /path/to/track.gpx \
  --out /path/to/output \
  --times 8.0,12.0 \
  --sync-mode relative-start \
  --reference-mode gpx-first \
  --shift-hours 0 \
  --start-time 2025-06-01T08:30:00Z
```

### Create a preview map HTML

```bash
drone-frame-extractor preview-map \
  --video /path/to/video.mp4 \
  --gpx /path/to/track.gpx \
  --out preview/video-placement.html \
  --times 4.0,18.5,33.2 \
  --sync-mode offset \
  --reference-mode video-first \
  --shift-hours 0 \
  --offset-seconds 37
```

## How Export Timing Works

This project is designed for the reality that drone-camera timestamps can be wrong.

The important rule is:

- with GPX loaded, the sync result determines the map-matched time
- without GPX, the sync result falls back to the resolved video time plus sync offset
- `Export Time Shift` is applied afterward only to the written export timestamp

Video metadata such as `creation_time`, `encoded_date`, or `tagged_date` is mainly used as an initial reference, not as absolute truth.

## Color And Export Format Detection

The app inspects the video stream and automatically prefers `tiff` when footage looks like wide-gamut / HDR-like material, for example:

- `10-bit` video
- `BT.2020` primaries
- `HLG` / `arib-std-b67`
- `PQ` / `smpte2084`

For standard footage such as typical `8-bit` AVC / BT.601 or BT.709 files, `jpg` remains the default.

## Output Metadata

For each exported still, the app can write:

- `DateTimeOriginal`
- GPS latitude / longitude
- optional altitude

The manifest also includes values such as:

- source video filename
- frame time in the source video
- resolved export timestamp
- GPX timestamp, if available
- latitude / longitude / altitude, if available
- sync mode
- offset seconds
- export time shift

## Repository Layout

```text
drone-frame-exporter/
  README.md
  pyproject.toml
  src/
    app/
      main.py
      services/
      ui/
    core/
      export.py
      gpx.py
      metadata.py
      sync.py
      video.py
  tests/
```

## Development

Run tests:

```bash
.venv/bin/pytest
```

Run the UI directly from source:

```bash
PYTHONPATH=src python -m app.main ui
```

## macOS App Bundle

Build a local `.app` bundle with `py2app`:

```bash
source .venv/bin/activate
python -m pip install -e ".[macos-app]"
make mac-app
```

`make mac-app` stages the `py2app` build under `/private/tmp` and moves the signed bundle into `dist/` to avoid macOS/Syncthing permission errors when modifying bundled `.app` binaries in place.

The built app will be placed in:

```text
dist/Drone Frame Extractor.app
```

Notes:

- the bundle uses `src/app/macos_bundle.py` as the GUI entrypoint
- Qt WebEngine helper/resource paths are configured at runtime in `src/app/ui/launcher.py`
- the basemap still requires internet access for OpenStreetMap or satellite tiles
- `ffmpeg` and `exiftool` are still expected on the target Mac unless you bundle them separately

## Roadmap

- better playback performance for difficult codecs
- timeline thumbnails
- GPX interpolation between track points
- packaging as a distributable macOS app bundle
- more visible timestamp-source diagnostics in the UI
