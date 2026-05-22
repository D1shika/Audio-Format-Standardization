"""
converter.py — Audio Converter for Audio Format Standardization Utility
========================================================================
Orchestrates the full conversion of a single audio file:
  1.  Validate  (via AudioValidator)
  2.  Load      (via AudioLoader)
  3.  Normalize (via AudioNormalizer)
  4.  Export    (via AudioExporter)

Also provides a ConversionResult dataclass for structured reporting.
"""

import os
import time
from dataclasses import dataclass, field
from typing import Optional

from organs.logger    import AudioLogger
from organs.loader    import AudioLoader, AudioMetadata
from organs.normalizer import AudioNormalizer
from organs.validator  import AudioValidator
from organs.exporter   import AudioExporter


# ------------------------------------------------------------------
# Result data-transfer object
# ------------------------------------------------------------------

@dataclass
class ConversionResult:
    """
    Captures the outcome of converting a single audio file.

    Attributes:
        source_path    : Absolute path to the input file.
        output_path    : Absolute path to the exported file (empty on failure).
        success        : True if the file was converted and exported.
        message        : Human-readable status message.
        duration_s     : Wall-clock seconds the conversion took.
        source_metadata: Metadata of the loaded source file (if available).
        skipped        : True if the file was intentionally skipped (not an error).
    """
    source_path:     str = ""
    output_path:     str = ""
    success:         bool = False
    message:         str = ""
    duration_s:      float = 0.0
    source_metadata: Optional[AudioMetadata] = None
    skipped:         bool = False


# ------------------------------------------------------------------
# Converter class
# ------------------------------------------------------------------

class AudioConverter:
    """
    Converts a single audio file to the project's target standard:
      WAV | 16 000 Hz | Mono | PCM 16-bit

    Usage:
        converter = AudioConverter(output_dir="output")
        result = converter.convert("/path/to/file.mp3")
        if result.success:
            print("Saved to:", result.output_path)
    """

    def __init__(self, output_dir: str = "output"):
        """
        Args:
            output_dir: Directory where converted WAV files will be saved.
        """
        self.output_dir = output_dir
        self.logger     = AudioLogger().get_logger()
        self.validator  = AudioValidator()
        self.loader     = AudioLoader()
        self.normalizer = AudioNormalizer()
        self.exporter   = AudioExporter(output_dir=output_dir)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def convert(self, file_path: str) -> ConversionResult:
        """
        Convert *file_path* to the standard WAV format.

        The conversion pipeline is:
            validate → load → normalize → export

        Args:
            file_path: Path to the audio file to convert.

        Returns:
            ConversionResult with success flag, paths, timing, and message.
        """
        start = time.perf_counter()
        result = ConversionResult(source_path=os.path.abspath(file_path))

        self.logger.info(f"{'='*55}")
        self.logger.info(f"Converting: {os.path.basename(file_path)}")

        # ---- Step 1: Validate ------------------------------------------
        valid, reason = self.validator.validate(file_path)
        if not valid:
            result.message  = f"Validation failed — {reason}"
            result.skipped  = True
            result.duration_s = time.perf_counter() - start
            self.logger.warning(f"Skipping '{os.path.basename(file_path)}': {reason}")
            return result

        # ---- Step 2: Load ----------------------------------------------
        segment, metadata = self.loader.load(file_path)
        if segment is None:
            result.message    = "Failed to load audio file."
            result.duration_s = time.perf_counter() - start
            self.logger.error(f"Load failed for: {os.path.basename(file_path)}")
            return result

        result.source_metadata = metadata

        # ---- Step 3: Normalize -----------------------------------------
        try:
            normalized = self.normalizer.normalize(segment)
        except Exception as e:
            result.message    = f"Normalization error: {e}"
            result.duration_s = time.perf_counter() - start
            self.logger.error(f"Normalization failed for '{metadata.file_name}': {e}")
            return result

        # ---- Step 4: Export --------------------------------------------
        output_path = self.exporter.export(normalized, metadata.file_name)
        if output_path is None:
            result.message    = "Export failed — check logs for details."
            result.duration_s = time.perf_counter() - start
            return result

        # ---- All done --------------------------------------------------
        result.success    = True
        result.output_path = output_path
        result.duration_s  = time.perf_counter() - start
        result.message     = "Conversion successful."

        self.logger.info(
            f"Done ✓  {metadata.file_name} → {os.path.basename(output_path)} "
            f"({result.duration_s:.2f}s)"
        )
        return result
