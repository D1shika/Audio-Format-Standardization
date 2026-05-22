"""
loader.py — Audio File Loader for Audio Format Standardization Utility
=======================================================================
Responsible for:
  - Detecting the format of an audio file from its extension
  - Loading the audio file into a pydub AudioSegment object
  - Extracting and returning file metadata (duration, channels, sample rate, etc.)
"""

import os
from dataclasses import dataclass, field
from typing import Optional

from pydub import AudioSegment
from pydub.exceptions import CouldntDecodeError

from organs.logger import AudioLogger


# ------------------------------------------------------------------
# Data transfer object for audio metadata
# ------------------------------------------------------------------

@dataclass
class AudioMetadata:
    """
    Holds descriptive information about a loaded audio file.

    Attributes:
        file_path    : Absolute path to the source file.
        file_name    : Base name of the file (e.g. "song.mp3").
        format       : Detected format string (e.g. "mp3", "wav").
        duration_ms  : Duration in milliseconds.
        channels     : Number of audio channels (1 = mono, 2 = stereo).
        sample_rate  : Sample rate in Hz (e.g. 44100).
        bit_depth    : Bit depth / sample width in bits (e.g. 16).
        file_size_kb : File size in kilobytes.
        extra        : Any additional key-value metadata (e.g. ID3 tags).
    """
    file_path: str = ""
    file_name: str = ""
    format: str = ""
    duration_ms: int = 0
    channels: int = 0
    sample_rate: int = 0
    bit_depth: int = 0
    file_size_kb: float = 0.0
    extra: dict = field(default_factory=dict)


# ------------------------------------------------------------------
# Main loader class
# ------------------------------------------------------------------

class AudioLoader:
    """
    Loads audio files from disk and returns an (AudioSegment, AudioMetadata) pair.

    Supported formats: mp3, wav, flac, ogg, aac
    All decoding is delegated to pydub + ffmpeg.

    Usage:
        loader = AudioLoader()
        segment, metadata = loader.load("/path/to/file.mp3")
    """

    # Map lowercase extensions → pydub format strings
    FORMAT_MAP: dict[str, str] = {
        ".mp3":  "mp3",
        ".wav":  "wav",
        ".flac": "flac",
        ".ogg":  "ogg",
        ".aac":  "aac",
    }

    def __init__(self):
        self.logger = AudioLogger().get_logger()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def load(self, file_path: str) -> tuple[Optional[AudioSegment], Optional[AudioMetadata]]:
        """
        Load an audio file from *file_path*.

        Returns:
            (AudioSegment, AudioMetadata)  — on success
            (None, None)                   — on any failure
        """
        self.logger.info(f"Loading: {os.path.basename(file_path)}")

        fmt = self.detect_format(file_path)
        if fmt is None:
            self.logger.error(f"Cannot detect format for: {file_path}")
            return None, None

        segment = self._load_segment(file_path, fmt)
        if segment is None:
            return None, None

        metadata = self._build_metadata(file_path, fmt, segment)
        self.logger.info(
            f"Loaded  : {metadata.file_name} | "
            f"{metadata.format.upper()} | "
            f"{metadata.duration_ms / 1000:.1f}s | "
            f"{metadata.channels}ch | "
            f"{metadata.sample_rate} Hz"
        )
        return segment, metadata

    def detect_format(self, file_path: str) -> Optional[str]:
        """
        Detect the audio format from the file extension.

        Returns:
            Format string (e.g. "mp3") or None if unsupported.
        """
        try:
            _, ext = os.path.splitext(file_path)
            fmt = self.FORMAT_MAP.get(ext.lower())
            if fmt is None:
                self.logger.warning(
                    f"Unknown extension '{ext}' for file: {os.path.basename(file_path)}"
                )
            return fmt
        except Exception as e:
            self.logger.error(f"Format detection error for '{file_path}': {e}")
            return None

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _load_segment(self, file_path: str, fmt: str) -> Optional[AudioSegment]:
        """Attempt to load the file into a pydub AudioSegment."""
        try:
            segment = AudioSegment.from_file(file_path, format=fmt)
            return segment
        except CouldntDecodeError as e:
            self.logger.error(f"Decode failed for '{os.path.basename(file_path)}': {e}")
        except FileNotFoundError as e:
            # This usually means ffmpeg is missing
            self.logger.error(f"ffmpeg not found — install it and add to PATH: {e}")
        except Exception as e:
            self.logger.error(f"Unexpected load error for '{os.path.basename(file_path)}': {e}")
        return None

    def _build_metadata(
        self, file_path: str, fmt: str, segment: AudioSegment
    ) -> AudioMetadata:
        """Extract metadata from the loaded AudioSegment and the filesystem."""
        try:
            file_size_kb = os.path.getsize(file_path) / 1024
        except OSError:
            file_size_kb = 0.0

        return AudioMetadata(
            file_path=os.path.abspath(file_path),
            file_name=os.path.basename(file_path),
            format=fmt,
            duration_ms=len(segment),              # pydub: len() → ms
            channels=segment.channels,
            sample_rate=segment.frame_rate,
            bit_depth=segment.sample_width * 8,    # sample_width in bytes → bits
            file_size_kb=round(file_size_kb, 2),
        )
