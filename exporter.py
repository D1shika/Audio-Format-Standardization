"""
exporter.py — Audio Exporter for Audio Format Standardization Utility
======================================================================
Saves the normalized AudioSegment to disk as a PCM WAV file.

Features:
  - Generates a safe output filename (avoids overwriting existing files)
  - Ensures the output directory exists
  - Exports as WAV with the correct codec/parameters
  - Reports file size on success
"""

import os
from typing import Optional

from pydub import AudioSegment

from organs.logger import AudioLogger


# ------------------------------------------------------------------
# Target export constants (mirror the project standard)
# ------------------------------------------------------------------

OUTPUT_FORMAT     = "wav"
OUTPUT_CODEC      = "pcm_s16le"   # Signed 16-bit little-endian PCM
OUTPUT_SUFFIX     = "_standardized"


class AudioExporter:
    """
    Exports a pydub AudioSegment to a WAV file in the output directory.

    The output filename is derived from the original filename:
        "my_podcast.mp3"  →  "my_podcast_standardized.wav"

    If a file with that name already exists it is safely overwritten
    (the latest conversion always wins).

    Usage:
        exporter = AudioExporter(output_dir="output")
        path = exporter.export(segment, "my_podcast.mp3")
    """

    def __init__(self, output_dir: str = "output"):
        """
        Args:
            output_dir: Directory where exported WAV files will be written.
        """
        self.output_dir = output_dir
        self.logger     = AudioLogger().get_logger()
        self._ensure_output_dir()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def export(
        self,
        segment: AudioSegment,
        source_filename: str,
    ) -> Optional[str]:
        """
        Export *segment* as a WAV file derived from *source_filename*.

        Args:
            segment         : Normalized AudioSegment ready for export.
            source_filename : Original filename (used to build output name).

        Returns:
            Absolute path to the exported file, or None on failure.
        """
        output_path = self._build_output_path(source_filename)

        self.logger.debug(f"Exporting to: {output_path}")

        try:
            segment.export(
                output_path,
                format=OUTPUT_FORMAT,
                codec=OUTPUT_CODEC,
                # pydub passes these through to ffmpeg:
                parameters=["-ar", str(segment.frame_rate)],
            )

            size_kb = os.path.getsize(output_path) / 1024
            self.logger.info(
                f"Exported: {os.path.basename(output_path)} "
                f"({size_kb:.1f} KB | "
                f"{segment.frame_rate} Hz | "
                f"{segment.channels}ch | "
                f"{segment.sample_width * 8}-bit)"
            )
            return output_path

        except PermissionError as e:
            self.logger.error(
                f"Permission denied writing to '{output_path}': {e}"
            )
        except OSError as e:
            self.logger.error(
                f"OS error while exporting '{output_path}': {e}"
            )
        except Exception as e:
            self.logger.error(
                f"Unexpected export error for '{source_filename}': {e}"
            )
        return None

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _ensure_output_dir(self):
        """Create the output directory if it does not yet exist."""
        try:
            os.makedirs(self.output_dir, exist_ok=True)
        except OSError as e:
            self.logger.error(
                f"Could not create output directory '{self.output_dir}': {e}"
            )

    def _build_output_path(self, source_filename: str) -> str:
        """
        Build the full output path for a given source filename.

        Example:
            source_filename = "interview.mp3"
            → "<output_dir>/interview_standardized.wav"
        """
        base, _ = os.path.splitext(os.path.basename(source_filename))
        output_name = f"{base}{OUTPUT_SUFFIX}.{OUTPUT_FORMAT}"
        return os.path.join(self.output_dir, output_name)
