from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QThread, Qt, Signal
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QProgressBar,
    QPushButton,
)

from core.footage_import import (
    IMPORT_PROGRESS_MAX,
    CopyResult,
    Footage,
    ImportCancelled,
    ImportProgress,
    copy_footage,
    scan_footage,
)


class ImportTask(QThread):
    progress = Signal(object)

    def __init__(self, parent: QDialog, operation: Callable[[ImportTask], Footage | CopyResult]) -> None:
        super().__init__(parent)
        self.operation = operation
        self.result: Footage | CopyResult | None = None
        self.error: Exception | None = None

    def run(self) -> None:
        try:
            self.result = self.operation(self)
        except Exception as error:
            self.error = error


class ImportDialog(QDialog):
    def __init__(self, parent) -> None:
        super().__init__(parent)
        self.setWindowTitle("Import Footage")
        self.setMinimumWidth(540)
        self._task: ImportTask | None = None
        self._footage: Footage | None = None
        self._cancelling = False

        layout = QFormLayout(self)
        self.source = QLineEdit()
        self.video_target = QLineEdit()
        self._source_button = self._folder_row(layout, "Import base folder", self.source)
        self._target_button = self._folder_row(layout, "Video target folder", self.video_target)
        self._status = QLabel()
        self._status.setTextFormat(Qt.TextFormat.PlainText)
        self._status.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self._status.setWordWrap(True)
        self._type_progress = QProgressBar()
        self._type_progress.setRange(0, IMPORT_PROGRESS_MAX)
        self._type_progress.setTextVisible(False)
        self._type_progress.hide()
        self._overall_label = QLabel()
        self._overall_label.hide()
        self._progress = QProgressBar()
        self._progress.setTextVisible(False)
        self._progress.hide()
        layout.addRow(self._status)
        layout.addRow(self._type_progress)
        layout.addRow(self._overall_label)
        layout.addRow(self._progress)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        self._cancel_button = buttons.button(QDialogButtonBox.StandardButton.Cancel)
        self._import_button = buttons.addButton("Import", QDialogButtonBox.ButtonRole.AcceptRole)
        self._import_button.setDefault(True)
        buttons.accepted.connect(self._scan)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)
        self.source.textChanged.connect(self._refresh_buttons)
        self.video_target.textChanged.connect(self._refresh_buttons)
        self._refresh_buttons()

    def _folder_row(self, layout: QFormLayout, label: str, field: QLineEdit) -> QPushButton:
        row = QHBoxLayout()
        row.addWidget(field)
        button = QPushButton("Choose…")
        button.clicked.connect(lambda: self._choose_folder(label, field))
        row.addWidget(button)
        layout.addRow(label, row)
        return button

    def _choose_folder(self, title: str, field: QLineEdit) -> None:
        folder = QFileDialog.getExistingDirectory(self, f"Choose {title.lower()}", field.text().strip())
        if folder:
            field.setText(folder)

    def _refresh_buttons(self) -> None:
        idle = self._task is None
        for widget in (self.source, self.video_target, self._source_button, self._target_button):
            widget.setEnabled(idle)
        self._import_button.setEnabled(idle and bool(self.source.text().strip() and self.video_target.text().strip()))
        self._cancel_button.setEnabled(not self._cancelling)

    def _scan(self) -> None:
        source = Path(self.source.text().strip()).expanduser()
        target = Path(self.video_target.text().strip()).expanduser()
        if not source.is_dir() or not target.is_dir():
            QMessageBox.warning(self, "Choose Folders", "Choose an existing import base folder and video target folder.")
            return
        self._status.setText("Scanning for Hover and GoPro footage…")
        self._progress.setRange(0, 0)
        self._start_task(lambda task: scan_footage(source, target, task.isInterruptionRequested))

    def _start_task(self, operation: Callable[[ImportTask], Footage | CopyResult]) -> None:
        self._task = ImportTask(self, operation)
        self._task.progress.connect(self._update_progress)
        self._task.finished.connect(self._finish_task)
        self._progress.show()
        self._refresh_buttons()
        self._task.start()

    def _update_progress(self, update: ImportProgress) -> None:
        if self._task is not None and not self._cancelling:
            type_percent = update.type_value * 100 // IMPORT_PROGRESS_MAX
            overall_percent = update.overall_value * 100 // IMPORT_PROGRESS_MAX
            self._status.setText(
                f"{update.file_type} · File {update.file_index} of {update.file_count} · {type_percent}%\n"
                f"{update.filename}\nTo {update.destination}"
            )
            self._type_progress.setValue(update.type_value)
            self._type_progress.show()
            self._overall_label.setText(f"Overall · {overall_percent}%")
            self._overall_label.show()
            self._progress.setValue(update.overall_value)

    def _finish_task(self) -> None:
        task = self._task
        self._task = None
        cancelling = self._cancelling
        self._cancelling = False
        task.deleteLater()
        self._type_progress.hide()
        self._overall_label.hide()
        self._progress.hide()
        self._refresh_buttons()
        if isinstance(task.error, ImportCancelled):
            self._status.setText("Import cancelled. Any completed files are available at their destinations.")
        elif task.error is not None:
            self._status.setText("Import failed.")
            QMessageBox.critical(self, "Import Failed", str(task.error))
        elif isinstance(task.result, Footage):
            if cancelling:
                self._status.setText("Import cancelled.")
            else:
                self._start_copy(task.result)
        elif isinstance(task.result, CopyResult):
            message = f"Copied {task.result.copied} files."
            if task.result.already_present:
                message += f" {task.result.already_present} identical files were already present."
            if self._footage is not None and self._footage.unknown_videos:
                message += f" Skipped {len(self._footage.unknown_videos)} MP4s with an unrecognized camera."
            destinations = "\n".join(str(path) for path in task.result.destinations)
            summary = QMessageBox(QMessageBox.Icon.Information, "Import Complete", message, parent=self)
            summary.setTextFormat(Qt.TextFormat.PlainText)
            summary.setInformativeText(destinations)
            summary.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            summary.exec()
            self.accept()

    def _start_copy(self, footage: Footage) -> None:
        if not (footage.hover_videos or footage.hover_csvs or footage.gopro_videos or footage.raw_images):
            self._status.setText("No Hover or GoPro footage found in this folder.")
            return

        image_target = None
        if footage.raw_images:
            folder = QFileDialog.getExistingDirectory(
                self, f"Choose destination for {len(footage.raw_images)} GPR images", self.video_target.text().strip()
            )
            if not folder:
                self._status.setText("Import cancelled. Choose a GPR destination to import these files.")
                return
            image_target = Path(folder)

        self._footage = footage
        video_target = Path(self.video_target.text().strip()).expanduser()
        self._status.setText("Preparing to copy…")
        self._progress.setRange(0, IMPORT_PROGRESS_MAX)
        self._progress.setValue(0)
        self._start_task(
            lambda task: copy_footage(
                footage, video_target, image_target, task.progress.emit, task.isInterruptionRequested
            )
        )

    def reject(self) -> None:
        if self._task is None:
            super().reject()
            return
        self._cancelling = True
        self._task.requestInterruption()
        self._status.setText("Cancelling…")
        self._refresh_buttons()
