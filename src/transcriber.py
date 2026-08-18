"""Real-time speech-to-text worker — CPU-optimized Moonshine via sherpa-onnx."""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass

from PyQt6.QtCore import QObject, pyqtSignal

from src.models import ensure_model


@dataclass
class TranscriberSettings:
    """CPU-only settings tuned for low latency on Windows without a GPU."""

    model: str = "moonshine-tiny"  # moonshine-tiny | moonshine-base
    language: str = "en"
    input_device_index: int | None = None
    num_threads: int = max(2, min(4, (os.cpu_count() or 4)))
    realtime_pause: float = 0.06
    silence_duration: float = 0.25


class TranscriberWorker(QObject):
    """Runs RealtimeSTT with sherpa-onnx Moonshine on CPU."""

    realtime_text = pyqtSignal(str)
    final_text = pyqtSignal(str)
    listening_changed = pyqtSignal(bool)
    status_message = pyqtSignal(str)
    error_occurred = pyqtSignal(str)

    def __init__(self, settings: TranscriberSettings | None = None) -> None:
        super().__init__()
        self.settings = settings or TranscriberSettings()
        self._running = False
        self._recorder = None

    def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._run_loop()

    def stop(self) -> None:
        self._running = False
        if self._recorder is not None:
            try:
                self._recorder.shutdown()
            except Exception:
                pass
            self._recorder = None
        self.listening_changed.emit(False)

    def _emit_realtime(self, text: str) -> None:
        if text.strip():
            self.realtime_text.emit(text)

    def _emit_final(self, text: str) -> None:
        if text.strip():
            self.final_text.emit(text.strip())

    def _run_loop(self) -> None:
        try:
            from RealtimeSTT import AudioToTextRecorder
        except ImportError:
            self.error_occurred.emit(
                'RealtimeSTT is not installed. Run: pip install "RealtimeSTT[sherpa-onnx,silero-onnx-cpu]"'
            )
            self._running = False
            return

        settings = self.settings

        try:
            self.status_message.emit("Preparing speech models (first run downloads ~34 MB)...")
            final_path = ensure_model(
                settings.model,
                on_progress=lambda msg: self.status_message.emit(msg),
            )
            # Fast live preview always uses the tiny model (~27M params).
            preview_path = (
                final_path
                if settings.model == "moonshine-tiny"
                else ensure_model(
                    "moonshine-tiny",
                    on_progress=lambda msg: self.status_message.emit(msg),
                )
            )
        except Exception as exc:
            self.error_occurred.emit(f"Failed to prepare models: {exc}")
            self._running = False
            return

        thread_opts = {
            "num_threads": settings.num_threads,
            "provider": "cpu",
        }
        preview_threads = max(2, settings.num_threads // 2)

        recorder_kwargs = {
            "transcription_engine": "sherpa_onnx_moonshine",
            "model": str(final_path),
            "device": "cpu",
            "language": settings.language,
            "input_device_index": settings.input_device_index,
            "transcription_engine_options": thread_opts,
            "enable_realtime_transcription": True,
            "realtime_transcription_engine": "sherpa_onnx_moonshine",
            "realtime_model_type": str(preview_path),
            "realtime_transcription_engine_options": {
                "num_threads": preview_threads,
                "provider": "cpu",
            },
            "realtime_processing_pause": settings.realtime_pause,
            "init_realtime_after_seconds": 0.05,
            "realtime_transcription_use_syllable_boundaries": True,
            "post_speech_silence_duration": settings.silence_duration,
            "min_length_of_recording": 0.15,
            "pre_recording_buffer_duration": 0.5,
            "early_transcription_on_silence": 150,
            "silero_deactivity_detection": True,
            "deactivity_silence_confirmation_duration": 0.1,
            "silero_use_onnx": True,
            "spinner": False,
            "level": logging.WARNING,
            "start_callback_in_new_thread": True,
            "on_realtime_transcription_update": self._emit_realtime,
        }

        self.status_message.emit("Loading Moonshine engine...")

        try:
            self._recorder = AudioToTextRecorder(**recorder_kwargs)
        except Exception as exc:
            self.error_occurred.emit(f"Failed to start recorder: {exc}")
            self._running = False
            return

        self.status_message.emit("Listening — speak into your microphone")
        self.listening_changed.emit(True)

        try:
            while self._running:
                self._recorder.text(self._emit_final)
        except Exception as exc:
            if self._running:
                self.error_occurred.emit(f"Transcription error: {exc}")
        finally:
            if self._recorder is not None:
                try:
                    self._recorder.shutdown()
                except Exception:
                    pass
                self._recorder = None
            self.listening_changed.emit(False)


def list_input_devices() -> list[tuple[int, str]]:
    """Return available microphone devices as (index, label) pairs."""
    try:
        import pyaudio
    except ImportError:
        return []

    audio = pyaudio.PyAudio()
    devices: list[tuple[int, str]] = []
    try:
        for index in range(audio.get_device_count()):
            info = audio.get_device_info_by_index(index)
            if info.get("maxInputChannels", 0) > 0:
                name = info.get("name", f"Device {index}")
                devices.append((index, name))
    finally:
        audio.terminate()
    return devices
