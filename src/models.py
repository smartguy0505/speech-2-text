"""Download and cache CPU-optimized Moonshine INT8 models (sherpa-onnx)."""

from __future__ import annotations

import os
import tarfile
import urllib.request
from collections.abc import Callable
from pathlib import Path


MODEL_CATALOG = {
    "moonshine-tiny": {
        "dir_name": "sherpa-onnx-moonshine-tiny-en-int8",
        "url": (
            "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/"
            "sherpa-onnx-moonshine-tiny-en-int8.tar.bz2"
        ),
        "size_mb": 34,
        "label": "Moonshine Tiny",
    },
    "moonshine-base": {
        "dir_name": "sherpa-onnx-moonshine-base-en-int8",
        "url": (
            "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/"
            "sherpa-onnx-moonshine-base-en-int8.tar.bz2"
        ),
        "size_mb": 80,
        "label": "Moonshine Base",
    },
}

REQUIRED_FILES = (
    "tokens.txt",
    "encode.int8.onnx",
    "preprocess.onnx",
    "uncached_decode.int8.onnx",
    "cached_decode.int8.onnx",
)


def models_dir() -> Path:
    base = os.environ.get("LOCALAPPDATA") or os.environ.get("XDG_CACHE_HOME")
    if base:
        return Path(base) / "AudioToText" / "models"
    return Path.home() / ".cache" / "audio-to-text" / "models"


def _model_path(key: str) -> Path:
    if key not in MODEL_CATALOG:
        raise ValueError(f"Unknown model: {key}")
    return models_dir() / MODEL_CATALOG[key]["dir_name"]


def is_model_ready(key: str) -> bool:
    path = _model_path(key)
    return path.is_dir() and all((path / name).exists() for name in REQUIRED_FILES)


def ensure_model(key: str, on_progress: Callable[[str], None] | None = None) -> Path:
    """Return model directory, downloading and extracting if needed."""
    path = _model_path(key)
    if is_model_ready(key):
        return path

    models_dir().mkdir(parents=True, exist_ok=True)
    info = MODEL_CATALOG[key]
    archive = models_dir() / f"{info['dir_name']}.tar.bz2"

    if on_progress:
        on_progress(f"Downloading {info['label']} (~{info['size_mb']} MB)...")

    def _report(block_num: int, block_size: int, total_size: int) -> None:
        if on_progress and total_size > 0:
            pct = min(100, int(block_num * block_size * 100 / total_size))
            on_progress(f"Downloading {info['label']}... {pct}%")

    urllib.request.urlretrieve(info["url"], archive, reporthook=_report)

    if on_progress:
        on_progress(f"Extracting {info['label']}...")

    with tarfile.open(archive, "r:bz2") as tar:
        tar.extractall(models_dir())

    archive.unlink(missing_ok=True)

    if not is_model_ready(key):
        raise RuntimeError(f"Model files incomplete after download: {path}")

    return path
