# 🎙 Audio Format Standardization Utility

Convert any audio file (MP3, WAV, FLAC, OGG, AAC) into a clean, standardized WAV file optimised for AI, speech recognition, and cross-device compatibility.

**Target output standard:**

| Property    | Value        |
|-------------|--------------|
| Format      | WAV          |
| Sample rate | 16 000 Hz    |
| Channels    | Mono (1 ch)  |
| Bit depth   | PCM 16-bit   |

---

## 📁 Project Structure

```
AudioFormatter/
│
├── main.py              ← Entry point (CLI + GUI + batch API)
├── requirements.txt     ← Python dependencies
├── README.md            ← This file
│
├── input/               ← Drop source audio files here
├── output/              ← Converted WAV files appear here
├── logs/                ← Log files (auto-created)
│
└── organs/              ← Core modules
    ├── __init__.py
    ├── logger.py        ← Centralized logging (file + console)
    ├── validator.py     ← File validation (exists, size, extension, decodable)
    ├── loader.py        ← Format detection + pydub loading
    ├── normalizer.py    ← Sample rate / channel / bit-depth conversion
    ├── exporter.py      ← WAV export
    └── converter.py     ← Single-file pipeline orchestrator
```

---

## ⚙️ Installation

### 1 — Install ffmpeg

ffmpeg is the backend decoder/encoder used by pydub.

#### macOS (Homebrew)
```bash
brew install ffmpeg
```

#### Ubuntu / Debian
```bash
sudo apt update && sudo apt install ffmpeg -y
```

#### Windows
1. Download a build from <https://ffmpeg.org/download.html> (e.g. the "essentials" build from gyan.dev).
2. Extract the archive to a permanent folder (e.g. `C:\ffmpeg`).
3. Add `C:\ffmpeg\bin` to your **System PATH** environment variable.
4. Open a new terminal and run `ffmpeg -version` to verify.

---

### 2 — Set up Python environment

```bash
# Clone / download the project, then enter the folder
cd AudioFormatter

# Create a virtual environment (recommended)
python -m venv .venv

# Activate it
# macOS / Linux:
source .venv/bin/activate
# Windows (cmd):
.venv\Scripts\activate.bat
# Windows (PowerShell):
.venv\Scripts\Activate.ps1

# Install Python dependencies
pip install -r requirements.txt
```

---

## 🚀 Usage

### Convert all files in the `input/` folder
```bash
python main.py
# or explicitly:
python main.py --input input/ --output output/
```

### Convert one or more specific files
```bash
python main.py --file interview.mp3
python main.py --file a.mp3 b.flac c.ogg --output custom_output/
```

### Launch the Tkinter GUI
```bash
python main.py --gui
```

The GUI lets you:
- Browse and select input / output folders
- See live progress for each file
- View a scrollable log window in real time

---

## 🛠 Supported Input Formats

| Format | Extension | Notes                          |
|--------|-----------|-------------------------------|
| MP3    | `.mp3`    | Requires ffmpeg                |
| WAV    | `.wav`    | Natively supported             |
| FLAC   | `.flac`   | Requires ffmpeg                |
| OGG    | `.ogg`    | Vorbis; requires ffmpeg        |
| AAC    | `.aac`    | Requires ffmpeg                |

---

## 📋 Example Session

```
$ python main.py --input input/ --output output/

2025-01-15 10:22:01 | INFO     | logger         | Logger initialized — log file: logs/audio_formatter_20250115_102201.log
2025-01-15 10:22:01 | INFO     | converter      | Found 3 audio file(s) in 'input/'.
2025-01-15 10:22:01 | INFO     | converter      | =====================================================
2025-01-15 10:22:01 | INFO     | converter      | Converting: podcast_episode.mp3
2025-01-15 10:22:01 | INFO     | loader         | Loaded  : podcast_episode.mp3 | MP3 | 42.3s | 2ch | 44100 Hz
2025-01-15 10:22:02 | INFO     | normalizer     | Sample rate: 44100 Hz → 16000 Hz
2025-01-15 10:22:02 | INFO     | normalizer     | Channels: stereo → mono
2025-01-15 10:22:02 | INFO     | exporter       | Exported: podcast_episode_standardized.wav (1347.2 KB | 16000 Hz | 1ch | 16-bit)
2025-01-15 10:22:02 | INFO     | converter      | Done ✓  podcast_episode.mp3 → podcast_episode_standardized.wav (1.43s)

============================================================
  CONVERSION SUMMARY
============================================================
  Total processed : 3
  ✓  Succeeded    : 3
  ⚠  Skipped      : 0
  ✗  Failed       : 0
------------------------------------------------------------
  ✓  podcast_episode.mp3          → podcast_episode_standardized.wav  (1.43s)
  ✓  interview.flac               → interview_standardized.wav        (0.87s)
  ✓  voice_note.ogg               → voice_note_standardized.wav       (0.31s)
============================================================
  Output folder: /home/user/AudioFormatter/output
============================================================
```

---

## 🧱 Architecture

```
main.py
  └── BatchProcessor
        └── AudioConverter (converter.py)
              ├── AudioValidator  (validator.py)  — validate
              ├── AudioLoader     (loader.py)      — load
              ├── AudioNormalizer (normalizer.py)  — normalize
              └── AudioExporter   (exporter.py)    — export
```

Each class is independent, fully documented, and has its own error handling.
The `AudioLogger` (logger.py) is shared across all modules via a singleton-style
`logging.getLogger("AudioFormatter")` call.

---

## 🧩 Use as a Library

```python
from organs.converter import AudioConverter
from main import BatchProcessor

# Single file
converter = AudioConverter(output_dir="output")
result = converter.convert("my_audio.mp3")
print(result.output_path, result.duration_s)

# Folder
bp = BatchProcessor(output_dir="output")
results = bp.process_folder("input/")
bp.print_summary(results)

# Custom list
results = bp.process_files(["a.mp3", "b.flac", "c.ogg"])
```

---

## ⚠️ Error Handling

| Situation                   | Behaviour                                    |
|-----------------------------|----------------------------------------------|
| File not found              | Logged + skipped, batch continues            |
| Empty file (0 bytes)        | Logged + skipped, batch continues            |
| Unsupported extension       | Logged + skipped, batch continues            |
| Corrupted / unreadable file | Logged + skipped, batch continues            |
| ffmpeg not installed        | Error logged with install instructions       |
| Permission denied on export | Error logged, file skipped                   |

---

## 🐛 Troubleshooting

**`CouldntDecodeError` or `FileNotFoundError: ffmpeg`**
→ ffmpeg is not installed or not on PATH. Follow the ffmpeg installation guide above.

**`No supported audio files found`**
→ Make sure your files have one of the supported extensions (`.mp3`, `.wav`, `.flac`, `.ogg`, `.aac`).

**Tkinter not available**
→ Install the system package: `sudo apt install python3-tk` (Linux) or reinstall Python with "tcl/tk" checked (Windows).

---

## 📄 License

MIT — free for personal and commercial use.
