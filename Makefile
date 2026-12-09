PYTHON ?= .venv/bin/python
APP_NAME := Drone Frame Extractor.app
TMP_BUILD_DIR := /private/tmp/hover-frame-extractor-py2app

.PHONY: mac-app test clean

mac-app:
	rm -rf "$(TMP_BUILD_DIR)"
	mkdir -p "$(TMP_BUILD_DIR)" dist
	$(PYTHON) setup.py py2app --bdist-base "$(TMP_BUILD_DIR)/build" --dist-dir "$(TMP_BUILD_DIR)/dist"
	chmod +x "$(TMP_BUILD_DIR)/dist/$(APP_NAME)/Contents/Resources/lib/python3.14/PySide6/Qt/lib/QtWebEngineCore.framework/Helpers/QtWebEngineProcess.app/Contents/MacOS/QtWebEngineProcess"
	codesign --force --deep --sign - "$(TMP_BUILD_DIR)/dist/$(APP_NAME)"
	rm -rf "dist/$(APP_NAME)"
	mv "$(TMP_BUILD_DIR)/dist/$(APP_NAME)" "dist/$(APP_NAME)"
	codesign --verify --deep --strict "dist/$(APP_NAME)"
	rm -rf "$(TMP_BUILD_DIR)"

test:
	.venv/bin/pytest

clean:
	rm -rf build "$(TMP_BUILD_DIR)" "dist/$(APP_NAME)"
