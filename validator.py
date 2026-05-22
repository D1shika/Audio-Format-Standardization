"""
validator.py — File Validation for Audio Format Standardization Utility
========================================================================
Validates audio files before processing:
  - Checks file existence and non-zero size
  - Verifies the extension is in the supported list
  - Attempts to open the file with pydub to catch corrupted/unreadable files
"""

import os
from pydub import AudioSegment
from pydub.exceptions import CouldntDecodeError

from organs.logger import AudioLogger


# Extensions this utility knows how to handle
SUPPORTED_FORMATS = {".mp3", ".wav", ".flac", ".ogg", ".aac"}


class AudioValidator:
    """
    Validates audio files before they enter the conversion pipeline.

    A file passes validation when it:
      1. Exists on disk
      2. Has a non-zero byte size
      3. Has a supported extension
      4. Can actually be decoded (not corrupted / wrong codec)

    Usage:
        validator = AudioValidator()
        ok, msg = validator.validate("/path/to/file.mp3")
        if not ok:
            print(f"Skipping: {msg}")
    """

    def __init__(self):
        self.logger = AudioLogger().get_logger()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def validate(self, file_path: str) -> tuple[bool, str]:
        """
        Run all validation checks on *file_path*.

        Returns:
            (True,  "OK")            — file is valid and ready to process
            (False, "<reason>")      — file should be skipped; reason explains why
        """
        self.logger.debug(f"Validating: {file_path}")

        # --- 1. Existence -----------------------------------------------
        exists_ok, exists_msg = self._check_exists(file_path)
        if not exists_ok:
            return False, exists_msg

        # --- 2. Non-empty size ------------------------------------------
        size_ok, size_msg = self._check_size(file_path)
        if not size_ok:
            return False, size_msg

        # --- 3. Supported extension ------------------------------------
        ext_ok, ext_msg = self._check_extension(file_path)
        if not ext_ok:
            return False, ext_msg

        # --- 4. Decodable (not corrupted) ------------------------------
        decode_ok, decode_msg = self._check_decodable(file_path)
        if not decode_ok:
            return False, decode_msg

        self.logger.debug(f"Validation passed: {os.path.basename(file_path)}")
        return True, "OK"

    def is_supported_extension(self, file_path: str) -> bool:
        """Quick check — does the file have a supported extension?"""
        _, ext = os.path.splitext(file_path)
        return ext.lower() in SUPPORTED_FORMATS

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _check_exists(self, file_path: str) -> tuple[bool, str]:
        """Return (True, 'OK') if the file exists, else (False, reason)."""
        try:
            if not os.path.isfile(file_path):
                msg = f"File not found: {file_path}"
                self.logger.warning(msg)
                return False, msg
            return True, "OK"
        except Exception as e:
            msg = f"Existence check error for '{file_path}': {e}"
            self.logger.error(msg)
            return False, msg

    def _check_size(self, file_path: str) -> tuple[bool, str]:
        """Return (True, 'OK') if the file is non-empty, else (False, reason)."""
        try:
            size = os.path.getsize(file_path)
            if size == 0:
                msg = f"File is empty (0 bytes): {file_path}"
                self.logger.warning(msg)
                return False, msg
            return True, "OK"
        except OSError as e:
            msg = f"Size check error for '{file_path}': {e}"
            self.logger.error(msg)
            return False, msg

    def _check_extension(self, file_path: str) -> tuple[bool, str]:
        """Return (True, 'OK') if extension is supported, else (False, reason)."""
        try:
            _, ext = os.path.splitext(file_path)
            ext_lower = ext.lower()
            if ext_lower not in SUPPORTED_FORMATS:
                msg = (
                    f"Unsupported format '{ext_lower}' for '{os.path.basename(file_path)}'. "
                    f"Supported: {', '.join(sorted(SUPPORTED_FORMATS))}"
                )
                self.logger.warning(msg)
                return False, msg
            return True, "OK"
        except Exception as e:
            msg = f"Extension check error for '{file_path}': {e}"
            self.logger.error(msg)
            return False, msg

    def _check_decodable(self, file_path: str) -> tuple[bool, str]:
        """
        Try to decode the first chunk of the file with pydub.
        This catches corrupted files, wrong codecs, and DRM-protected content.
        """
        try:
            _, ext = os.path.splitext(file_path)
            fmt = ext.lower().lstrip(".")
            # pydub maps "ogg" → it handles natively; aac needs ffmpeg
            AudioSegment.from_file(file_path, format=fmt)
            return True, "OK"
        except CouldntDecodeError as e:
            msg = f"Corrupted or unreadable file '{os.path.basename(file_path)}': {e}"
            self.logger.warning(msg)
            return False, msg
        except FileNotFoundError:
            msg = "ffmpeg not found. Please install ffmpeg and add it to your PATH."
            self.logger.error(msg)
            return False, msg
        except Exception as e:
            msg = f"Decode check failed for '{os.path.basename(file_path)}': {e}"
            self.logger.error(msg)
            return False, msg
