# GoPro HERO13 Color Preservation Report

## Scope

Test material inspected from:

`/Users/fneu3006/Documents/00-Zwischen/goprotest`

The folder contains:

- 4 video clips:
  - `GX010225.MP4`: GoPro Log, Native white balance
  - `GX010226.MP4`: GoPro Log, Auto white balance
  - `GX010227.MP4`: Natural color, Native white balance
  - `GX010228.MP4`: Natural color, Auto white balance
- 10 GoPro RAW/JPEG photo pairs:
  - `GP010229` through `GP010233`: Native white balance
  - `GP010234` through `GP010238`: Auto white balance

The user notes that the stills correspond roughly to the video lighting situations around:

- 4 s: shadow
- 13 s: sun/shadow mix
- 20 s: sun, looking into shadows
- 25 s: full sun on concrete
- 32 s: shadows

## Metadata Findings

### Video Files

All four videos are encoded with the same container/video color tags:

| File | Color Mode | WB | Codec | Pixel Format | Range | Primaries | Transfer | Matrix |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `GX010225.MP4` | LOG | NATIVE | HEVC Main 10 | `yuv420p10le` | full / `pc` | `bt709` | `bt709` | `bt709` |
| `GX010226.MP4` | LOG | AUTO | HEVC Main 10 | `yuv420p10le` | full / `pc` | `bt709` | `bt709` | `bt709` |
| `GX010227.MP4` | NATURAL | NATIVE | HEVC Main 10 | `yuv420p10le` | full / `pc` | `bt709` | `bt709` | `bt709` |
| `GX010228.MP4` | NATURAL | AUTO | HEVC Main 10 | `yuv420p10le` | full / `pc` | `bt709` | `bt709` | `bt709` |

The GoPro metadata differs by mode:

| File | Protune | HDR | Sharpness | EV | Color Temperature Telemetry | WhiteBalanceRGB |
| --- | --- | --- | --- | --- | --- | --- |
| `GX010225.MP4` | On | No | MED | -0.5 | 6500-6500 K | repeated binary/ASCII RGB gains |
| `GX010226.MP4` | On | No | MED | -0.5 | 4721-5495 K | repeated binary/ASCII RGB gains |
| `GX010227.MP4` | On | No | LOW | -0.5 | 6500-6500 K | repeated binary/ASCII RGB gains |
| `GX010228.MP4` | On | No | LOW | -0.5 | 4735-5337 K | repeated binary/ASCII RGB gains |

For Native WB clips, the decoded `WhiteBalanceRGB` values are stable around:

```text
R = 2.24609375
G = 1.0
B = 1.390625
```

That aligns with the RAW stills' `AsShotNeutral` for Native WB:

```text
AsShotNeutral = 0.445217 1 0.719101
```

Those are essentially reciprocal relationships:

```text
1 / 0.445217 ~= 2.246
1 / 1        = 1.0
1 / 0.719101 ~= 1.3906
```

So the video metadata and GoPro RAW metadata agree on the Native white balance multipliers.

### GoPro RAW/GPR Files

The `.GPR` files are real DNG-style RAW files, not merely rendered RGB images. They include:

```text
DNGVersion: 1.3.0.0
DNGBackwardVersion: 1.1.0.0
CalibrationIlluminant1: Tungsten (Incandescent)
CalibrationIlluminant2: D50
ColorMatrix1: 1.8331 -0.8166 -0.2478 0.1391 0.8961 -0.0367 0.0822 0.0662 0.2597
ColorMatrix2: 1.0344 -0.421 -0.062 -0.2315 1.0625 0.1948 0.0093 0.1058 0.5541
BlackLevel: 12 12 12 12
WhiteLevel: 4095
CFA pattern: [Green,Blue][Red,Green]
OpcodeList2: GainMap, GainMap, GainMap, GainMap
```

Native WB GPR files use:

```text
WhiteBalance: Manual
AsShotNeutral: 0.445217 1 0.719101
```

Auto WB GPR files vary by scene:

```text
GP010234.GPR: 0.468007 1 0.567627
GP010235.GPR: 0.475836 1 0.551724
GP010236.GPR: 0.499025 1 0.518219
GP010237.GPR: 0.4803   1 0.542373
GP010238.GPR: 0.472325 1 0.549356
```

This is valuable: GoPro RAW exposes a real HERO13 camera color model and scene-specific white-balance neutral. The current app's experimental DNG export does not.

## Interpretation

### BT.709 Tags Do Not Mean GoPro Fully Normalized The Color

All videos are tagged as full-range BT.709 for primaries, transfer, and matrix. That is the correct metadata for normal video decoders and ffmpeg's YUV-to-RGB conversion path.

However, the GoPro metadata shows additional capture intent:

- `ColorMode=LOG` or `NATURAL`
- `WhiteBalance=NATIVE` or `AUTO`
- per-time `ColorTemperatures`
- per-time `WhiteBalanceRGB`

So the MP4 stream is interoperable BT.709-tagged video, but the GoPro metadata carries extra camera-side color information that should be preserved if the goal is archival extraction.

GoPro Labs also documents a related concept for `WIDE=1`: it describes the result as similar to setting white balance to Native and says it is sensor-native, not Rec.709 or Rec.2020, "just what the sensor sees." Source: <https://gopro.github.io/labs/control/extensions/>

That does not mean these exact files are `WIDE=1`; they are not tagged that way in the inspected metadata. It does support the broader interpretation that GoPro's Native white-balance path is meant to preserve a less display-normalized camera response.

### GoPro Log Is Not Signaled As A Standard Transfer Curve

The Log clips still report:

```text
color_transfer=bt709
color_primaries=bt709
color_space=bt709
```

They do not advertise HLG, PQ, BT.2020, ACES, or a known standard log transfer through the container tags.

Therefore, a generic color-management pipeline cannot infer the correct GoPro Log-to-display transform from ffprobe metadata alone. It needs an explicit GoPro Log transform/LUT/profile decision.

### Native WB Is Reconstructable As Metadata, Not As A Full Raw State

For Native WB, the relationship between video `WhiteBalanceRGB` and GPR `AsShotNeutral` is strong:

```text
Video WhiteBalanceRGB: 2.24609375 1 1.390625
GPR AsShotNeutral:    0.445217 1 0.719101
```

This means the extractor can preserve useful WB intent in sidecar metadata and, if needed, compute an `AsShotNeutral`-like value for exported frames.

But that does not make video frames equivalent to GoPro RAW. The MP4 is already demosaiced, processed, stabilized, sharpened according to mode, tone/log encoded, chroma subsampled, and compressed.

## Implications For The Extractor

### Current DNG Export Is Not Suitable As An Archival Representation

The app's current experimental DNG path converts a video frame to RGB TIFF, then creates a synthetic DNG labeled roughly as linear sRGB/D65.

That is not equivalent to GoPro GPR because real GoPro GPR includes:

- CFA raw data
- HERO13-specific dual-illuminant color matrices
- `AsShotNeutral`
- black/white levels
- gain-map opcodes
- real camera model/profile metadata

The synthetic DNG should not be presented as preserving GoPro RAW-like data. It is a rendered RGB frame wrapped in DNG.

### 10-Bit Alone Should Not Trigger DNG Recommendation

All four test videos are 10-bit. But they are still tagged as full-range BT.709 MP4s, with GoPro-specific color mode/WB metadata.

The app currently treats 10-bit as a reason to recommend DNG. That is too broad. A better recommendation would distinguish:

- 10-bit BT.709 Natural: preserve as TIFF/PNG16 plus metadata sidecar.
- 10-bit BT.709 GoPro Log: preserve as TIFF/PNG16 plus metadata sidecar; optionally offer an explicit GoPro Log display transform.
- HDR/HLG/PQ/BT.2020: handle separately if those tags appear.

## Recommended Export Strategy

### 1. Keep The Original MP4 As The Preservation Master

The original MP4 is the only artifact containing all of:

- original 10-bit HEVC samples
- full-range BT.709 stream tags
- GoPro GPMF metadata
- ColorMode
- WhiteBalance mode
- ColorTemperature telemetry
- WhiteBalanceRGB telemetry
- stabilization/lens/camera metadata

Extracted stills should be treated as derivatives.

### 2. Add A "Preservation TIFF" Export Mode

For frame extraction, prefer a 16-bit TIFF derivative:

```text
ffmpeg decode -> RGB 16-bit TIFF
```

The export should preserve accompanying metadata in JSON:

```json
{
  "source_video": "GX010225.MP4",
  "frame_seconds": 13.0,
  "video_color_range": "pc",
  "video_color_primaries": "bt709",
  "video_color_transfer": "bt709",
  "video_color_matrix": "bt709",
  "gopro_color_mode": "LOG",
  "gopro_white_balance": "NATIVE",
  "gopro_color_temperature": 6500,
  "gopro_white_balance_rgb": [2.24609375, 1.0, 1.390625],
  "derived_as_shot_neutral": [0.445217, 1.0, 0.719101],
  "camera_make": "GoPro",
  "camera_model": "HERO13 Black"
}
```

This preserves the relevant camera intent without falsely representing the frame as RAW.

### 3. Do Not Auto-Apply White Balance For Preservation

For preservation exports:

- Native WB should stay native.
- Auto WB should preserve the camera's time-varying WB metadata.
- The extractor should not normalize everything to D65 or sRGB unless the user explicitly chooses a display-rendered export.

For rendered exports:

- Natural/Auto can be exported as visually normal JPEG/TIFF.
- Natural/Native can optionally receive a WB correction if the user wants a neutral display image.
- GoPro Log should require an explicit transform choice.

### 4. Treat GoPro Log As A Separate Transform Problem

Because the Log files are tagged BT.709 in the container, the app should not infer log conversion from `color_transfer`.

Instead, detect:

```text
GoPro ColorMode = LOG
```

and expose one of these modes:

- `preserve`: no display transform; export decoded frame and sidecar metadata.
- `preview/rendered`: apply an explicit GoPro Log-to-display LUT or transform.
- `manual`: allow a user-provided LUT.

The default for archival extraction should be `preserve`.

### 5. Keep DNG Disabled Or Clearly Marked Experimental

Suggested UI language:

```text
DNG export is experimental and creates a rendered RGB DNG, not a GoPro RAW/GPR file.
For preserving GoPro Log or Native WB video frames, use 16-bit TIFF plus sidecar metadata.
```

If DNG remains available, it should embed the HERO13 matrices and `AsShotNeutral` only if the semantics are correct for rendered-linear video frames. That requires more validation; copying RAW camera matrices into rendered RGB DNGs may be misleading.

## Suggested App Changes

### Metadata Extraction

Extend `VideoMetadata` or a GoPro-specific metadata object with:

- `gopro_model`
- `gopro_color_mode`
- `gopro_white_balance`
- `gopro_color_temperature_min`
- `gopro_color_temperature_max`
- `gopro_white_balance_rgb`
- `derived_as_shot_neutral`

Use ExifTool/GPMF metadata for these fields when available.

### Export Manifest

Add the GoPro color metadata to each frame record, ideally sampled at or near the exported frame time:

- for Native WB, values are constant
- for Auto WB, values vary and should be sampled per frame time

### Export Recommendation Logic

Replace:

```text
10-bit source -> recommend DNG
```

with:

```text
GoPro Log or Native WB -> recommend TIFF + sidecar metadata
HDR/HLG/PQ/BT.2020 -> recommend color-managed TIFF workflow
ordinary 8-bit/video -> JPEG or TIFF depending on user goal
```

### UI Copy

When loading files like these, show something like:

```text
10-bit full-range BT.709 GoPro video
GoPro Color: LOG
White Balance: NATIVE
Recommended preservation export: 16-bit TIFF + metadata sidecar
```

For Natural/Native:

```text
10-bit full-range BT.709 GoPro video
GoPro Color: NATURAL
White Balance: NATIVE
Recommended preservation export: 16-bit TIFF + metadata sidecar
```

## Final Recommendation

For this project, the most defensible Lightroom-oriented workflow is:

1. Export selected frames into an edit-friendly high-bit-depth format.
2. Prefer a corrected linear DNG path if the extracted pixels can be made truly scene-linear before DNG packaging.
3. Keep 16-bit TIFF as a fallback and diagnostic export.
4. Write a sidecar JSON manifest that preserves:
   - BT.709/full-range stream tags
   - GoPro ColorMode
   - GoPro WhiteBalance
   - ColorTemperature telemetry
   - WhiteBalanceRGB telemetry
   - derived `AsShotNeutral`
   - source frame time and GPS/time metadata
5. Only apply display/rendering transforms when the user asks for a rendered preview/export.

## Lightroom Linear DNG Strategy

### Updated Goal

The target is not a neutral archive master. The target is an extracted still that opens in Lightroom with the broadest practical edit latitude and access to Lightroom's stronger raw/DNG editing path, including Adaptive Profile behavior where Lightroom allows it for linear DNG.

That changes the recommendation:

```text
Best candidate for editing: correctly built linear DNG
Fallback for diagnostics: 16-bit TIFF
Avoid as final answer: current synthetic DNG path
```

The current experiment was promising because Lightroom treated the output as a DNG-like editable file. The problem is that the current pipeline bends the pixels to get there.

### Why The Current DNG Bends Pixels

The current path is roughly:

```text
GoPro HEVC frame
-> ffmpeg RGB/TIFF
-> dnglab makedng
-> linearization = 16bit_sRGB_invert
-> DNG tagged as sRGB/D65-ish linear raw
```

That is risky because the RGB/TIFF coming out of ffmpeg is not guaranteed to be scene-linear camera data. For Log clips especially, it is decoded video RGB that still carries the GoPro Log tonal encoding. Applying a generic sRGB inverse or declaring a D65/sRGB camera model can reshape the tonal values in a way that Lightroom then edits as if they were honest linear data.

So the issue is not "linear DNG is bad." The issue is:

```text
wrong transfer into linear DNG = bent pixels
```

### Correct Linear DNG Principle

For Lightroom-friendly extraction, the DNG pixel payload should be:

```text
linear RGB values
wide enough gamut/container to avoid clipping
correct white balance metadata
clear camera/profile metadata
no baked creative look
```

For GoPro Log clips, that means the extractor needs a technical transform:

```text
GP-Log2 encoded video values -> scene-linear RGB
```

For Natural clips, the transform is different:

```text
BT.709/full-range video values -> linear RGB
```

Those two should not share the same linearization path.

### Role Of GP-Log2 LUTs

The GP-Log2 LUTs are useful, but their exact role depends on what kind of LUT they are.

If the LUT is:

```text
GP-Log2 -> Rec.709 display look
```

then it is useful for previews and rendered exports, but it is probably not ideal as the linear DNG conversion transform. A display LUT usually includes contrast, tone mapping, saturation decisions, and highlight rolloff. Baking that before Lightroom reduces edit latitude.

If the LUT or transform is:

```text
GP-Log2 -> scene-linear / camera-linear / neutral working space
```

then it is directly useful for the linear DNG path.

If only display LUTs are available, they can still help as references:

- compare GoPro's intended display rendering
- build a Lightroom profile for display preview
- validate color appearance against GoPro-rendered JPEG/video
- derive a gentler technical transform if the LUT is not too stylized

But the default edit-friendly DNG should avoid baking a contrasty Rec.709 display LUT into the pixels.

### Recommended Export Modes

Add explicit modes:

#### 1. Linear DNG For Lightroom

Purpose:

```text
maximum Lightroom editability
Adaptive Profile compatibility where Lightroom allows it
best practical dynamic range from video
```

Behavior:

- decode source frame at high precision
- preserve full-range handling
- for `ColorMode=LOG`, apply a GP-Log2-to-linear technical transform
- for `ColorMode=NATURAL`, apply BT.709/video-to-linear transform
- write linear RGB DNG
- set WB metadata from GoPro telemetry
- do not bake creative LUT, contrast, saturation, or final look

#### 2. Linear DNG Plus GoPro Preview

Purpose:

```text
same editable DNG, plus a good embedded/sidecar preview reference
```

Behavior:

- DNG pixels stay neutral/linear
- preview JPEG can use GP-Log2 display LUT
- manifest records which preview LUT was used

#### 3. Rendered TIFF/JPEG

Purpose:

```text
quick output or reference render
```

Behavior:

- apply GoPro display LUT or preferred look
- export ordinary TIFF/JPEG
- not the main Lightroom editing path

### White Balance Handling

Native WB can be mapped cleanly into DNG-style metadata:

```text
Video WhiteBalanceRGB: 2.24609375 1 1.390625
Derived AsShotNeutral: 0.445217 1 0.719101
```

This matches the Native GPR files. The linear DNG should use the derived neutral value instead of baking a white-balance correction into pixels.

For Auto WB, sample the GoPro telemetry near the selected frame time:

```text
WhiteBalanceRGB(frame_time) -> AsShotNeutral(frame_time)
ColorTemperature(frame_time) -> optional metadata/reference
```

Then write the DNG so Lightroom starts from the camera's intended WB but still lets the user edit it.

### Dynamic Range Expectations

A correct linear DNG can make Lightroom editing friendlier, but it cannot create true RAW latitude.

Limits that remain:

- source is 10-bit HEVC, not 12-bit CFA raw
- chroma is 4:2:0 subsampled
- image has already passed through GoPro video processing
- clipped highlights in the video cannot be recovered
- GoPro Log preserves more grading room than Natural, but it is still video

Still, a proper linear DNG can be meaningfully better than JPEG/TIFF for Lightroom because Lightroom treats the tonal data through its raw/DNG-oriented pipeline and can expose features unavailable or weaker for ordinary rendered files.

### Implementation Direction

The next implementation should prototype two outputs from the same Log/Native test frames:

```text
A. current DNG path
B. corrected linear DNG path
```

Then compare in Lightroom at the known test seconds:

- 4 s shadow
- 13 s sun/shadow mix
- 20 s sun looking into shadows
- 25 s full sun on concrete
- 32 s shadows

Evaluation criteria:

- Adaptive Profile availability
- highlight recovery behavior
- shadow lift behavior
- color stability after WB changes
- whether concrete/sunlit areas clip or posterize
- whether Native WB remains editable without strong color casts
- whether GP-Log2 footage has more useful headroom than Natural footage

### Revised Recommendation

Use linear DNG as the primary goal, but fix the transform before trusting it.

The best path is:

```text
GoPro Log / Natural video frame
-> high precision decode
-> mode-specific conversion to true linear RGB
-> linear DNG with GoPro-derived WB metadata
-> Lightroom Adaptive/Profile editing
```

Do not use:

```text
decoded RGB frame
-> generic sRGB inverse
-> DNG pretending to be camera-linear
```

That is the path that bends pixels.
