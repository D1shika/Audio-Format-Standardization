"""
logger.py — Logging System for Audio Format Standardization Utility
=====================================================================
Provides a centralized, file + console logging system used across all modules.
Every class and function in this project uses this logger for consistent output.
"""

import logging
import os
from datetime import datetime


class AudioLogger:
    """
    Centralized logger that writes to both the console and a rotating log file.

    Usage:
        logger = AudioLogger().get_logger()
        logger.info("Processing started")
        logger.error("Something went wrong")
    """

    def __init__(self, log_dir: str = "logs", log_level: int = logging.DEBUG):
        """
        Initialize the logger.

        Args:
            log_dir  : Directory where log files will be stored.
            log_level: Minimum severity level to capture (default: DEBUG).
        """
        self.log_dir = log_dir
        self.log_level = log_level
        self._logger = None  # Will be set up in _setup_logger()

        # Make sure the logs folder exists before we try to write there
        try:
            os.makedirs(self.log_dir, exist_ok=True)
        except OSError as e:
            print(f"[WARNING] Could not create log directory '{log_dir}': {e}")
            self.log_dir = "."  # Fall back to current directory

        self._setup_logger()

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _setup_logger(self):
        """Configure handlers, formatters, and attach them to the logger."""
        try:
            logger_name = "AudioFormatter"
            self._logger = logging.getLogger(logger_name)

            # Avoid adding duplicate handlers if this class is instantiated
            # more than once (common in interactive / notebook environments).
            if self._logger.handlers:
                return

            self._logger.setLevel(self.log_level)

            # ---- Formatter ------------------------------------------------
            fmt = logging.Formatter(
                fmt="%(asctime)s | %(levelname)-8s | %(module)-15s | %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )

            # ---- Console handler ------------------------------------------
            console_handler = logging.StreamHandler()
            console_handler.setLevel(logging.INFO)   # Only INFO+ to console
            console_handler.setFormatter(fmt)

            # ---- File handler ---------------------------------------------
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            log_file = os.path.join(self.log_dir, f"audio_formatter_{timestamp}.log")
            file_handler = logging.FileHandler(log_file, encoding="utf-8")
            file_handler.setLevel(logging.DEBUG)     # Everything to file
            file_handler.setFormatter(fmt)

            self._logger.addHandler(console_handler)
            self._logger.addHandler(file_handler)

            self._logger.info(f"Logger initialized — log file: {log_file}")

        except Exception as e:
            # Last-resort fallback: basic config so the app still runs
            logging.basicConfig(level=logging.DEBUG)
            self._logger = logging.getLogger("AudioFormatter")
            self._logger.error(f"Logger setup failed, using basic config: {e}")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get_logger(self) -> logging.Logger:
        """Return the configured Logger instance."""
        return self._logger
