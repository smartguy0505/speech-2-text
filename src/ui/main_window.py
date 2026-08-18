"""Main application window."""

from __future__ import annotations

from PyQt6.QtCore import Qt, QThread
from PyQt6.QtGui import QAction, QFont, QGuiApplication, QKeySequence
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QPlainTextEdit,
    QSplitter,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from src.transcriber import TranscriberSettings, TranscriberWorker, list_input_devices


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Audio to Text")
        self.resize(900, 640)
        self.setMinimumSize(640, 480)

        self._thread: QThread | None = None
        self._worker: TranscriberWorker | None = None
        self._finalized_text = ""
        self._live_line = ""

        self._build_ui()
        self._populate_devices()
        self._apply_styles()

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(12)

        header = QLabel("Real-time speech to text")
        header.setObjectName("header")
        subtitle = QLabel(
            "CPU-optimized Moonshine engine — lightweight, offline, no GPU required."
        )
        subtitle.setObjectName("subtitle")
        subtitle.setWordWrap(True)
        root.addWidget(header)
        root.addWidget(subtitle)

        splitter = QSplitter(Qt.Orientation.Vertical)
        root.addWidget(splitter, stretch=1)

        transcript_box = QGroupBox("Transcript")
        transcript_layout = QVBoxLayout(transcript_box)
        self.transcript = QPlainTextEdit()
        self.transcript.setReadOnly(True)
        self.transcript.setPlaceholderText("Click Start Listening, then speak...")
        font = QFont("Segoe UI", 13)
        self.transcript.setFont(font)
        transcript_layout.addWidget(self.transcript)
        splitter.addWidget(transcript_box)

        settings_box = QGroupBox("Settings")
        settings_layout = QFormLayout(settings_box)
        settings_layout.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self.device_combo = QComboBox()
        self.device_combo.setMinimumWidth(280)
        settings_layout.addRow("Microphone:", self.device_combo)

        self.model_combo = QComboBox()
        self.model_combo.addItems(
            [
                "Moonshine Tiny — fast, ~34 MB (recommended)",
                "Moonshine Base — higher accuracy, ~80 MB",
            ]
        )
        self.model_combo.setCurrentIndex(0)
        settings_layout.addRow("Model:", self.model_combo)
        splitter.addWidget(settings_box)
        splitter.setStretchFactor(0, 4)
        splitter.setStretchFactor(1, 1)

        button_row = QHBoxLayout()
        self.start_btn = QPushButton("Start Listening")
        self.start_btn.setObjectName("primaryButton")
        self.start_btn.clicked.connect(self._toggle_listening)
        self.clear_btn = QPushButton("Clear")
        self.clear_btn.clicked.connect(self._clear_transcript)
        self.copy_btn = QPushButton("Copy All")
        self.copy_btn.clicked.connect(self._copy_transcript)
        button_row.addWidget(self.start_btn)
        button_row.addWidget(self.clear_btn)
        button_row.addWidget(self.copy_btn)
        button_row.addStretch()
        root.addLayout(button_row)

        self.status = QStatusBar()
        self.setStatusBar(self.status)
        self.status.showMessage("Ready")

        copy_action = QAction("Copy", self)
        copy_action.setShortcut(QKeySequence.StandardKey.Copy)
        copy_action.triggered.connect(self._copy_transcript)
        self.addAction(copy_action)

    def _apply_styles(self) -> None:
        self.setStyleSheet(
            """
            QMainWindow, QWidget {
                background: #0f1117;
                color: #e8eaed;
            }
            QLabel#header {
                font-size: 22px;
                font-weight: 600;
            }
            QLabel#subtitle {
                color: #9aa0a6;
                font-size: 13px;
            }
            QGroupBox {
                border: 1px solid #2d3139;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 12px;
                font-weight: 600;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 12px;
                padding: 0 6px;
            }
            QPlainTextEdit {
                background: #171a21;
                border: 1px solid #2d3139;
                border-radius: 8px;
                padding: 12px;
            }
            QComboBox, QPushButton {
                background: #1c2028;
                border: 1px solid #2d3139;
                border-radius: 6px;
                padding: 8px 12px;
            }
            QPushButton:hover {
                background: #252a34;
            }
            QPushButton#primaryButton {
                background: #3b82f6;
                border: none;
                color: white;
                font-weight: 600;
                min-width: 140px;
            }
            QPushButton#primaryButton:hover {
                background: #2563eb;
            }
            QPushButton#primaryButton[active="true"] {
                background: #dc2626;
            }
            QStatusBar {
                background: #0f1117;
                color: #9aa0a6;
            }
            """
        )

    def _populate_devices(self) -> None:
        self.device_combo.clear()
        devices = list_input_devices()
        if not devices:
            self.device_combo.addItem("Default microphone", None)
            return
        for index, name in devices:
            self.device_combo.addItem(name, index)

    def _current_settings(self) -> TranscriberSettings:
        model_map = {
            0: "moonshine-tiny",
            1: "moonshine-base",
        }
        device_index = self.device_combo.currentData()
        return TranscriberSettings(
            model=model_map[self.model_combo.currentIndex()],
            input_device_index=device_index,
        )

    def _toggle_listening(self) -> None:
        if self._thread is not None and self._thread.isRunning():
            self._stop_listening()
        else:
            self._start_listening()

    def _start_listening(self) -> None:
        self._live_line = ""
        # Keep existing transcript; only reset live preview state.
        self.device_combo.setEnabled(False)
        self.model_combo.setEnabled(False)

        self._thread = QThread()
        self._worker = TranscriberWorker(self._current_settings())
        self._worker.moveToThread(self._thread)

        self._thread.started.connect(self._worker.start)
        self._worker.realtime_text.connect(self._on_realtime)
        self._worker.final_text.connect(self._on_final)
        self._worker.listening_changed.connect(self._on_listening_changed)
        self._worker.status_message.connect(self.status.showMessage)
        self._worker.error_occurred.connect(self._on_error)

        self._thread.start()
        self.start_btn.setText("Stop Listening")
        self.start_btn.setProperty("active", True)
        self.start_btn.style().unpolish(self.start_btn)
        self.start_btn.style().polish(self.start_btn)

    def _stop_listening(self) -> None:
        if self._worker is not None:
            self._worker.stop()
        if self._thread is not None:
            self._thread.quit()
            self._thread.wait(5000)
        self._thread = None
        self._worker = None
        self._on_listening_changed(False)

    def _on_listening_changed(self, listening: bool) -> None:
        self.device_combo.setEnabled(not listening)
        self.model_combo.setEnabled(not listening)
        if not listening:
            self.start_btn.setText("Start Listening")
            self.start_btn.setProperty("active", False)
            self.start_btn.style().unpolish(self.start_btn)
            self.start_btn.style().polish(self.start_btn)
            if self.status.currentMessage().startswith("Listening"):
                self.status.showMessage("Stopped")

    def _on_realtime(self, text: str) -> None:
        self._live_line = text
        self._refresh_display()

    def _on_final(self, text: str) -> None:
        if self._finalized_text and not self._finalized_text.endswith("\n"):
            self._finalized_text += "\n"
        self._finalized_text += text + "\n"
        self._live_line = ""
        self._refresh_display()

    def _refresh_display(self) -> None:
        preview = self._finalized_text
        if self._live_line:
            if preview and not preview.endswith("\n"):
                preview += "\n"
            preview += self._live_line
        self.transcript.blockSignals(True)
        self.transcript.setPlainText(preview)
        self.transcript.blockSignals(False)
        cursor = self.transcript.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        self.transcript.setTextCursor(cursor)

    def _clear_transcript(self) -> None:
        self._finalized_text = ""
        self._live_line = ""
        self.transcript.clear()

    def _copy_transcript(self) -> None:
        text = (self._finalized_text + self._live_line).strip()
        if text:
            QGuiApplication.clipboard().setText(text)
            self.status.showMessage("Copied to clipboard", 2000)

    def _on_error(self, message: str) -> None:
        self._stop_listening()
        QMessageBox.critical(self, "Error", message)

    def closeEvent(self, event) -> None:
        self._stop_listening()
        super().closeEvent(event)


def run_app() -> None:
    app = QApplication([])
    app.setApplicationName("Audio to Text")
    app.setOrganizationName("AudioToText")
    window = MainWindow()
    window.show()
    app.exec()
