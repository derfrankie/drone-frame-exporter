# GoPro RAW vs Extracted Video Frame Editability Experiment

## Question

Can still frames extracted from GoPro video give a Lightroom editing range similar enough to shooting GoPro RAW photos?

This is the core question. The experiment should not try to prove that video frames are RAW. They are not. It should answer whether, in practical Lightroom editing, extracted frames are close enough for the intended photo workflow.

Second question:

```text
Is GoPro Native white balance an advantage over Auto white balance for extracted-frame editing?
```

Native WB may look worse before editing, but it may preserve a more consistent camera-native color state. Auto WB may look better immediately, but it can bake scene-dependent color decisions into each frame.

## Test Material

Folder:

`/Users/fneu3006/Documents/00-Zwischen/goprotest`

Available material:

- GoPro Log + Native WB video: `GX010225.MP4`
- GoPro Log + Auto WB video: `GX010226.MP4`
- Natural + Native WB video: `GX010227.MP4`
- Natural + Auto WB video: `GX010228.MP4`
- GoPro RAW/JPEG photo pairs: `GP010229` through `GP010238`

Scene points to compare:

| Approx Time | Scene |
| --- | --- |
| 4 s | shadow |
| 13 s | sun/shadow mix |
| 20 s | sun, looking into shadows |
| 25 s | full sun on concrete |
| 32 s | shadows |

## Known Technical Difference

GoPro RAW photos:

- Bayer/CFA raw data
- 12-bit white level in inspected files: `4095`
- camera color matrices
- `AsShotNeutral`
- Lightroom raw controls
- stronger recovery/editing pipeline

Video frames:

- 10-bit HEVC
- 4:2:0 chroma subsampling
- already demosaiced and processed by GoPro
- full-range BT.709-tagged video
- GoPro Log or Natural tone/color processing
- can potentially be wrapped as linear DNG for Lightroom

So the question is not whether video equals RAW. It is:

```text
Is the practical Lightroom editing latitude close enough?
```

## Outputs To Compare

For each test scene, produce:

1. GoPro RAW photo opened normally in Lightroom.
2. GoPro-rendered JPEG reference from the same photo.
3. Extracted frame from GoPro Log video as the best candidate linear DNG.
4. Extracted frame from Natural video as a secondary candidate.
5. Optional diagnostic TIFFs from the same frames.

The most important comparison is:

```text
GoPro RAW photo
vs
GoPro Log extracted frame as linear DNG
```

Natural video is useful as a baseline, but GoPro Log is the likely best candidate for edit latitude.

The most important white-balance comparison is:

```text
GoPro Log Native WB extracted frame
vs
GoPro Log Auto WB extracted frame
```

The Natural Native/Auto pair is useful as a secondary check.

## Lightroom Test Criteria

For each scene, test the same edit operations on RAW and extracted-frame DNG.

### Highlight Recovery

Test:

- reduce exposure
- reduce highlights
- inspect bright concrete, sky, sunlit edges, and specular areas

Pass if:

- the video-frame DNG keeps useful texture/color in highlights
- highlight rolloff does not look harsh or clipped
- color does not shift badly in recovered highlights

Expected:

- RAW should win
- GoPro Log video may be acceptable if highlights were not clipped in-camera
- Natural video will likely lose sooner

### Shadow Lift

Test:

- raise exposure
- raise shadows
- inspect foliage, deep shade, tire/ground detail, and transition areas

Pass if:

- lifted shadows remain clean enough
- color does not break apart
- compression artifacts are not distracting

Expected:

- RAW should have cleaner shadows
- GoPro Log video may be usable
- 10-bit HEVC may show compression/chroma artifacts before RAW does

### White Balance Flexibility

Test:

- push WB warmer/cooler
- adjust tint
- compare Native WB and Auto WB material

Pass if:

- neutral areas can be corrected without ugly color separation
- Native WB video can be made natural-looking
- skin/green/concrete colors remain plausible

Expected:

- RAW should tolerate larger WB changes
- Native WB video may still edit well if the linear DNG uses correct neutral metadata
- Auto WB video may be easier initially but less consistent across frames

### Native WB Advantage Test

This is the specific test for whether Native WB is worth using.

For each scene, compare:

```text
LOG + NATIVE
LOG + AUTO
NATURAL + NATIVE
NATURAL + AUTO
```

Apply the same Lightroom edit to all four, then evaluate:

- Can the Native file be corrected to a pleasing neutral look?
- Does Native WB preserve more highlight color detail?
- Does Native WB preserve more usable shadow color separation?
- Does Auto WB create better defaults but less grading room?
- Does Auto WB shift color differently between scenes?
- Does Native WB make a consistent preset easier across the whole sequence?
- Do strong WB pushes reveal banding, posterization, or compression artifacts?

Native WB should be considered an advantage if:

- one preset/edit works across more scenes
- WB corrections feel predictable
- color does not drift from frame to frame
- highlight and shadow color survive stronger edits
- the final edited results are at least as good as Auto WB

Auto WB should be considered better if:

- Native WB requires large corrections that expose artifacts
- Native WB produces persistent color casts after correction
- Auto WB gives equal edit latitude with less work
- Auto WB matches the RAW/JPEG references more reliably

### Native WB Metadata Check

The inspected test files show a useful Native WB relationship:

```text
Video WhiteBalanceRGB: 2.24609375 1 1.390625
GPR AsShotNeutral:    0.445217 1 0.719101
```

These are reciprocal:

```text
1 / 2.24609375 ~= 0.445217
1 / 1.0        = 1.0
1 / 1.390625   ~= 0.719101
```

That means Native WB is not just a vague label. The video metadata contains WB gains that map cleanly to DNG-style neutral metadata. This makes Native WB a strong candidate for linear-DNG extraction because the DNG can start with a GoPro-consistent neutral value instead of baking the correction into pixels.

### Color Grading Headroom

Test:

- increase/decrease contrast
- apply preferred profile/preset
- adjust HSL/color mixer
- push saturation/vibrance

Pass if:

- colors remain stable
- greens and concrete do not become plastic or posterized
- GoPro Log frame accepts a normal photo-style edit

Expected:

- RAW should be smoother
- Log video may be close enough for many web/print uses
- Natural video may already have too much baked look

### Adaptive Profile Behavior

Test:

- check whether Lightroom Adaptive Profile is available on the generated linear DNG
- apply it to RAW and video-derived DNG
- compare resulting edit latitude

Pass if:

- Adaptive Profile is available
- it improves the video-derived DNG without exaggerating artifacts
- the result feels editable rather than pre-baked

This is a key reason to test linear DNG rather than only TIFF.

## Decision Matrix

Use this scoring table per scene:

| Criterion | RAW | Log Linear DNG | Natural Linear DNG | Notes |
| --- | --- | --- | --- | --- |
| Highlight recovery |  |  |  |  |
| Shadow lift |  |  |  |  |
| WB flexibility |  |  |  |  |
| Native WB advantage |  |  |  |  |
| Auto WB consistency |  |  |  |  |
| Color grading |  |  |  |  |
| Adaptive Profile usefulness |  |  |  |  |
| Artifacts/noise |  |  |  |  |
| Overall editability |  |  |  |  |

Suggested score:

```text
5 = RAW-like / no practical concern
4 = close enough
3 = usable with care
2 = visibly limited
1 = not acceptable
```

The experiment succeeds if GoPro Log linear DNG scores mostly `4` or better for the intended output size and editing style.

## Likely Outcome

Expected ranking:

```text
1. GoPro RAW photo
2. GoPro Log Native WB extracted frame as correctly built linear DNG
3. GoPro Log Auto WB extracted frame as correctly built linear DNG
4. GoPro Log extracted frame as 16-bit TIFF
5. Natural extracted frame as linear DNG/TIFF
5. JPEG/rendered frame
```

The critical unknown is how close item 2 gets to item 1 in Lightroom.

Native WB is expected to be better for consistency and controlled grading. Auto WB is expected to be easier for quick defaults. The experiment should decide whether Native's consistency outweighs the extra correction work.

## What The Experiment Must Avoid

Do not judge only by default appearance.

Default appearance answers:

```text
Which file looks better before editing?
```

The experiment asks:

```text
Which file survives editing better?
```

Do not use a DNG path that bends pixels with the wrong transform. If the linear DNG is made incorrectly, Lightroom may allow better tools but the underlying data will already be distorted.

## Best Next Step

Create a controlled comparison set:

```text
raw-vs-video-test/
  04_shadow/
    raw.gpr
    raw_rendered.jpg
    log_native_linear.dng
    log_auto_linear.dng
    natural_native_linear.dng
    natural_auto_linear.dng
  13_sun_shadow_mix/
  20_sun_to_shadow/
  25_full_sun_concrete/
  32_shadow/
```

Then import all into Lightroom and apply the same stress edits.

The answer should be based on the edited results, not on metadata alone.
