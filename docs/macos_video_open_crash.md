# macOS crash when opening a video

The supplied macOS report (2026-11-08 11:33:37, incident
2411D29B-BFC4-4AD7-AC03-564060A0438F) shows a main-thread SIGSEGV in:

```
QGuiApplication::setOverrideCursor
libqcocoa -> NSCursor set -> SLSRegisterCursorWithImages
CGImageGetNumberOfColorComponents
```

The video-opening path called `QApplication.setOverrideCursor(Qt.WaitCursor)`
before `inspect_video`. This is the matching native crash trigger; a Python
exception handler cannot catch a segmentation fault in Cocoa.

Removed native wait-cursor overrides from video inspection, track loading,
embedded GPS loading, and export. Busy feedback uses the existing status bar;
export now also reports that it is running. Timestamp and export semantics are
unchanged.

Validation with Python 3.14.7 and PySide6 6.11.0:

- `.venv/bin/python -m pytest`: 64 passed.
- Inspected all 15 non-hidden MP4 files in the supplied Felixer Weiher folder.
  All returned valid duration/metadata; 14 had usable matching Hover CSV tracks.
  `HOVER_X1PROMAX_0434.mp4` had no usable matching track.
- A native Cocoa UI smoke test loaded `HOVER_X1PROMAX_0422.mp4`, selected its
  matching Hover CSV automatically, and decoded a valid video frame without
  crashing. Test settings were redirected to a temporary directory and project
  persistence was disabled to keep the user's video directory read-only.

Bundled-app validation also passed:

- Rebuilt with py2app in `/private/tmp/hover-frame-extractor-fixed` and copied
  the finished app to `dist/fixed/Drone Frame Extractor.app`.
- `codesign --verify --deep --strict` passed on the copied app.
- The app executable remained running during a six-second launch smoke test.
- Repeated the video/GPS/frame smoke test using the copied bundle's Python,
  packaged source modules, and Qt libraries: valid decoded frame, exit code 0.

Building directly into the Syncthing working tree failed with a permission
error while macholib tried to change the bundled Linguist executable's mode.
The temporary build directory avoided that error. The old app in `dist/` was
preserved; use the fixed app under `dist/fixed/`.

