# Audio to Text

Real-time speech-to-text for **Windows without a GPU**. Uses the **Moonshine** engine via sherpa-onnx — a 27M-parameter model that matches Whisper quality at a fraction of the CPU cost.

## Why Moonshine?

| | Moonshine Tiny | Whisper tiny.en |
|---|---|---|
| Parameters | 27M | 39M |
| Disk size | ~34 MB (INT8) | ~75 MB |
| CPU compute | ~5× less | baseline |
| Accuracy | Beats Whisper tiny | baseline |

Everything runs **locally on CPU** — no cloud, no GPU, no network delay.

## Features

- **Low latency on CPU** — Moonshine is built for live transcription on edge devices
- **Tiny live preview + accurate final pass** — fast updates while you speak, refined text when you pause
- **Auto-downloads models** on first run (~34 MB for Tiny, ~80 MB for Base)
- **Windows desktop app** — PyQt6 UI, packaged as `.exe` with optional installer

## Requirements

- Windows 10 or 11 (64-bit)
- Microphone
- **Python 3.11+** (for development)
- ~300 MB RAM for Tiny model, ~500 MB for Base
- No GPU required

## Quick start

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python src\main.py
```

Or double-click `run_dev.bat`.

## Build installer

```powershell
build\build_windows.bat
```

Output: `dist\AudioToText\AudioToText.exe`

## Model choices

| Model | Size | Best for |
|-------|------|----------|
| **Moonshine Tiny** (default) | ~34 MB | Lowest latency, everyday use |
| **Moonshine Base** | ~80 MB | Higher accuracy, still CPU-friendly |

Models are cached in `%LOCALAPPDATA%\AudioToText\models`.

## How it works

```
Microphone → Silero VAD (ONNX, CPU) → Moonshine INT8 (sherpa-onnx)
                                              ↓
                              Live preview (Tiny, 27M params)
                                              ↓
                              Final transcript (Tiny or Base)
                                              ↓
                                         PyQt6 UI
```

## Troubleshooting

**Slow first start** — Models download once from GitHub (~34 MB). Wait for "Listening" in the status bar.

**No microphone** — Check Windows Settings → Privacy → Microphone.

**High CPU usage** — Use Moonshine Tiny. Close other heavy apps.

## License

MIT
