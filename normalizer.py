"""
normalizer.py — Audio Normalizer for Audio Format Standardization Utility
==========================================================================
Handles the three core normalization steps required to meet the target standard:
  1. Sample-rate normalization  → 16 000 Hz
  2. Channel conversion         → Mono (1 channel)
  3. Bit-depth normalization    → PCM 16-bit (sample width = 2 bytes)

Each step is independent so they can be applied selectively or together.
"""

from pydub import AudioSegment

from organs.logger import AudioLogger


# ------------------------------------------------------------------
# Target standard constants
# ------------------------------------------------------------------

TARGET_SAMPLE_RATE: int = 16_000   # Hz
TARGET_CHANNELS:    int = 1        # Mono
TARGET_SAMPLE_WIDTH: int = 2       # Bytes  (16-bit PCM)


class AudioNormalizer:
    """
    Converts an AudioSegment to the project's target standard format:
      - 16 000 Hz sample rate
      - Mono channel
      - PCM 16-bit depth

    Usage:
        normalizer = AudioNormalizer()
        standardized = normalizer.normalize(segment)
    """

    def __init__(self):
        self.logger = AudioLogger().get_logger()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def normalize(self, segment: AudioSegment) -> AudioSegment:
        """
        Apply all three normalization steps to *segment* and return the result.

        Steps are applied in the order: sample-rate → channels → bit-depth.
        If a step fails, processing continues with the next step so that
        partial normalization still yields a usable file.

        Args:
            segment: pydub AudioSegment loaded by AudioLoader.

        Returns:
            Normalized AudioSegment.
        """
        self.logger.debug(
            f"Normalizing | "
            f"SR: {segment.frame_rate} Hz → {TARGET_SAMPLE_RATE} Hz | "
            f"CH: {segment.channels} → {TARGET_CHANNELS} | "
            f"BIT: {segment.sample_width * 8}-bit → {TARGET_SAMPLE_WIDTH * 8}-bit"
        )

        segment = self.normalize_sample_rate(segment)
        segment = self.normalize_channels(segment)
        segment = self.normalize_bit_depth(segment)
        return segment

    def normalize_sample_rate(
        self,
        segment: AudioSegment,
        target_rate: int = TARGET_SAMPLE_RATE,
    ) -> AudioSegment:
        """
        Resample *segment* to *target_rate* Hz.

        pydub's set_frame_rate() uses high-quality resampling under the hood
        (via ffmpeg when available).

        Args:
            segment    : Input audio.
            target_rate: Desired sample rate in Hz (default: 16 000).

        Returns:
            Resampled AudioSegment (unchanged if already at target rate).
        """
        try:
            if segment.frame_rate == target_rate:
                self.logger.debug(
                    f"Sample rate already {target_rate} Hz — skipping resampling."
                )
                return segment

            resampled = segment.set_frame_rate(target_rate)
            self.logger.info(
                f"Sample rate: {segment.frame_rate} Hz → {target_rate} Hz"
            )
            return resampled

        except Exception as e:
            self.logger.error(f"Sample-rate normalization failed: {e}")
            return segment  # Return original so pipeline can continue

    def normalize_channels(
        self,
        segment: AudioSegment,
        target_channels: int = TARGET_CHANNELS,
    ) -> AudioSegment:
        """
        Convert *segment* to *target_channels* channels.

        pydub's set_channels(1) mixes stereo down to mono by averaging both
        channels, which is the standard approach for speech / ASR use cases.

        Args:
            segment        : Input audio.
            target_channels: Desired channel count (default: 1 = mono).

        Returns:
            Channel-converted AudioSegment (unchanged if already correct).
        """
        try:
            if segment.channels == target_channels:
                label = "mono" if target_channels == 1 else "stereo"
                self.logger.debug(f"Audio already {label} — skipping channel conversion.")
                return segment

            converted = segment.set_channels(target_channels)
            src_label = "stereo" if segment.channels == 2 else f"{segment.channels}ch"
            dst_label = "mono"   if target_channels == 1  else f"{target_channels}ch"
            self.logger.info(f"Channels: {src_label} → {dst_label}")
            return converted

        except Exception as e:
            self.logger.error(f"Channel normalization failed: {e}")
            return segment

    def normalize_bit_depth(
        self,
        segment: AudioSegment,
        target_sample_width: int = TARGET_SAMPLE_WIDTH,
    ) -> AudioSegment:
        """
        Convert *segment* to *target_sample_width* bytes per sample.

        Common values:
            1 byte  →  8-bit PCM
            2 bytes → 16-bit PCM  ← project target
            4 bytes → 32-bit PCM

        Args:
            segment            : Input audio.
            target_sample_width: Desired sample width in bytes (default: 2).

        Returns:
            Bit-depth-converted AudioSegment (unchanged if already correct).
        """
        try:
            if segment.sample_width == target_sample_width:
                self.logger.debug(
                    f"Bit depth already {target_sample_width * 8}-bit — skipping."
                )
                return segment

            converted = segment.set_sample_width(target_sample_width)
            self.logger.info(
                f"Bit depth: {segment.sample_width * 8}-bit → {target_sample_width * 8}-bit"
            )
            return converted

        except Exception as e:
            self.logger.error(f"Bit-depth normalization failed: {e}")
            return segment
