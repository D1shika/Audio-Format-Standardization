"""
main.py — Entry Point for Audio Format Standardization Utility
===============================================================
Provides three ways to run the utility:

  1. CLI (command-line):
        python main.py --input input/  --output output/
        python main.py --file  path/to/audio.mp3
        python main.py --file  a.mp3 b.wav c.flac   (multiple files)

  2. GUI (Tkinter drag-and-drop window):
        python main.py --gui

  3. Import API (use from another Python script):
        from main import BatchProcessor
        bp = BatchProcessor()
        summary = bp.process_folder("input/")

Architecture overview:
  main.py            ← you are here (orchestration + UI)
  organs/
    logger.py        ← centralized logging
    validator.py     ← file validation
    loader.py        ← format detection + loading
    normalizer.py    ← sample-rate / channel / bit-depth conversion
    exporter.py      ← WAV export
    converter.py     ← single-file pipeline (validate→load→normalize→export)
"""

import argparse
import os
import sys
import time
from typing import Optional

from organs.logger    import AudioLogger
from organs.converter import AudioConverter, ConversionResult
from organs.validator import SUPPORTED_FORMATS


# ======================================================================
# Batch Processor
# ======================================================================

class BatchProcessor:
    """
    Processes multiple audio files or an entire directory.

    Results are collected and a summary is printed at the end.

    Usage:
        bp = BatchProcessor(output_dir="output")
        results = bp.process_folder("input/")
        bp.print_summary(results)
    """

    def __init__(self, output_dir: str = "output"):
        self.output_dir = output_dir
        self.logger     = AudioLogger().get_logger()
        self.converter  = AudioConverter(output_dir=output_dir)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def process_files(self, file_paths: list[str]) -> list[ConversionResult]:
        """
        Convert a list of audio files.

        Args:
            file_paths: List of paths to process.

        Returns:
            List of ConversionResult objects (one per file).
        """
        if not file_paths:
            self.logger.warning("No files provided to process.")
            return []

        self.logger.info(f"Batch start — {len(file_paths)} file(s) to process.")
        results = []

        for idx, path in enumerate(file_paths, start=1):
            self.logger.info(f"[{idx}/{len(file_paths)}] {os.path.basename(path)}")
            result = self.converter.convert(path)
            results.append(result)

        return results

    def process_folder(self, folder_path: str) -> list[ConversionResult]:
        """
        Scan *folder_path* for supported audio files and convert them all.

        Non-audio files are silently ignored; subdirectories are not traversed.

        Args:
            folder_path: Path to the directory containing audio files.

        Returns:
            List of ConversionResult objects.
        """
        if not os.path.isdir(folder_path):
            self.logger.error(f"Input folder not found: {folder_path}")
            return []

        # Collect all supported audio files in the folder
        audio_files = []
        try:
            for entry in sorted(os.listdir(folder_path)):
                full = os.path.join(folder_path, entry)
                if os.path.isfile(full):
                    _, ext = os.path.splitext(entry)
                    if ext.lower() in SUPPORTED_FORMATS:
                        audio_files.append(full)
        except PermissionError as e:
            self.logger.error(f"Cannot read folder '{folder_path}': {e}")
            return []

        if not audio_files:
            self.logger.warning(
                f"No supported audio files found in '{folder_path}'. "
                f"Supported: {', '.join(sorted(SUPPORTED_FORMATS))}"
            )
            return []

        self.logger.info(f"Found {len(audio_files)} audio file(s) in '{folder_path}'.")
        return self.process_files(audio_files)

    # ------------------------------------------------------------------
    # Reporting
    # ------------------------------------------------------------------

    def print_summary(self, results: list[ConversionResult]) -> None:
        """Print a formatted summary table to stdout."""
        if not results:
            print("\nNo files were processed.")
            return

        succeeded = [r for r in results if r.success]
        skipped   = [r for r in results if r.skipped]
        failed    = [r for r in results if not r.success and not r.skipped]

        print("\n" + "=" * 60)
        print("  CONVERSION SUMMARY")
        print("=" * 60)
        print(f"  Total processed : {len(results)}")
        print(f"  ✓  Succeeded    : {len(succeeded)}")
        print(f"  ⚠  Skipped      : {len(skipped)}")
        print(f"  ✗  Failed       : {len(failed)}")
        print("-" * 60)

        for r in results:
            name = os.path.basename(r.source_path)
            if r.success:
                out = os.path.basename(r.output_path)
                print(f"  ✓  {name:<30} → {out}  ({r.duration_s:.2f}s)")
            elif r.skipped:
                print(f"  ⚠  {name:<30}   SKIPPED — {r.message}")
            else:
                print(f"  ✗  {name:<30}   FAILED  — {r.message}")

        print("=" * 60)
        print(f"  Output folder: {os.path.abspath(self.output_dir)}")
        print("=" * 60 + "\n")


# ======================================================================
# Tkinter GUI  (bonus feature)
# ======================================================================

class AudioFormatterGUI:
    """
    Drag-and-drop style Tkinter GUI with:
      - Folder browser to pick the input directory
      - Output folder selector
      - Progress bar
      - Live log window
      - Convert button
    """

    def __init__(self):
        # Import here so the GUI is optional (won't break CLI if tkinter absent)
        try:
            import tkinter as tk
            from tkinter import ttk, filedialog, scrolledtext
        except ImportError:
            print("Tkinter is not available in this Python environment.")
            print("Run without --gui to use the command-line interface.")
            sys.exit(1)

        self.tk  = tk
        self.ttk = ttk
        self.filedialog    = filedialog
        self.scrolledtext  = scrolledtext

        self.logger     = AudioLogger().get_logger()
        self.input_dir  = tk.StringVar(value=os.path.abspath("input"))
        self.output_dir = tk.StringVar(value=os.path.abspath("output"))

        self._build_ui()

    # ------------------------------------------------------------------
    # UI Construction
    # ------------------------------------------------------------------

    def _build_ui(self):
        tk  = self.tk
        ttk = self.ttk

        self.root = tk.Tk()
        self.root.title("🎙 Audio Format Standardization Utility")
        self.root.geometry("700x520")
        self.root.resizable(True, True)
        self.root.configure(bg="#1e1e2e")

        # ---- Styles ---------------------------------------------------
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "TButton",
            background="#7c3aed", foreground="white",
            font=("Courier New", 10, "bold"), padding=6,
        )
        style.configure(
            "TLabel",
            background="#1e1e2e", foreground="#cdd6f4",
            font=("Courier New", 10),
        )
        style.configure(
            "TEntry",
            fieldbackground="#313244", foreground="#cdd6f4",
            font=("Courier New", 10),
        )
        style.configure(
            "TProgressbar",
            troughcolor="#313244", background="#7c3aed", thickness=18,
        )

        # ---- Title bar ------------------------------------------------
        title_lbl = tk.Label(
            self.root,
            text="🎙 Audio Format Standardization Utility",
            bg="#1e1e2e", fg="#cba6f7",
            font=("Courier New", 14, "bold"),
        )
        title_lbl.pack(pady=(14, 6))

        subtitle = tk.Label(
            self.root,
            text="Converts MP3 / WAV / FLAC / OGG / AAC  →  WAV 16kHz Mono PCM",
            bg="#1e1e2e", fg="#a6adc8",
            font=("Courier New", 9),
        )
        subtitle.pack(pady=(0, 10))

        # ---- Folder selectors ----------------------------------------
        frame = tk.Frame(self.root, bg="#1e1e2e")
        frame.pack(fill="x", padx=20)

        self._folder_row(frame, "Input Folder :", self.input_dir,  row=0)
        self._folder_row(frame, "Output Folder:", self.output_dir, row=1)

        # ---- Convert button ------------------------------------------
        btn = ttk.Button(self.root, text="▶  Convert All Files", command=self._start_conversion)
        btn.pack(pady=10)

        # ---- Progress bar --------------------------------------------
        self.progress_var = self.tk.DoubleVar(value=0)
        self.progress = ttk.Progressbar(
            self.root, variable=self.progress_var,
            maximum=100, length=660, mode="determinate",
        )
        self.progress.pack(pady=(0, 8))

        self.progress_label = tk.Label(
            self.root, text="", bg="#1e1e2e", fg="#a6e3a1",
            font=("Courier New", 9),
        )
        self.progress_label.pack()

        # ---- Log window ----------------------------------------------
        self.log_box = self.scrolledtext.ScrolledText(
            self.root, height=12, bg="#11111b", fg="#cdd6f4",
            font=("Courier New", 9), state="disabled",
            insertbackground="#cdd6f4",
        )
        self.log_box.pack(fill="both", expand=True, padx=20, pady=(6, 14))

    def _folder_row(self, parent, label: str, var, row: int):
        tk  = self.tk
        ttk = self.ttk

        tk.Label(parent, text=label, bg="#1e1e2e", fg="#cdd6f4",
                 font=("Courier New", 10), width=15, anchor="w").grid(
            row=row, column=0, sticky="w", pady=3
        )
        ttk.Entry(parent, textvariable=var, width=52).grid(
            row=row, column=1, sticky="ew", padx=6
        )
        ttk.Button(
            parent, text="Browse",
            command=lambda v=var: self._browse_folder(v)
        ).grid(row=row, column=2)

        parent.columnconfigure(1, weight=1)

    # ------------------------------------------------------------------
    # Event handlers
    # ------------------------------------------------------------------

    def _browse_folder(self, var):
        folder = self.filedialog.askdirectory(initialdir=var.get())
        if folder:
            var.set(folder)

    def _start_conversion(self):
        """Run batch conversion in the main thread (simple; won't freeze for small batches)."""
        import threading
        t = threading.Thread(target=self._run_conversion, daemon=True)
        t.start()

    def _run_conversion(self):
        in_dir  = self.input_dir.get()
        out_dir = self.output_dir.get()

        self._log(f"Input  : {in_dir}")
        self._log(f"Output : {out_dir}")

        # Collect files
        audio_files = []
        if os.path.isdir(in_dir):
            for f in sorted(os.listdir(in_dir)):
                _, ext = os.path.splitext(f)
                if ext.lower() in SUPPORTED_FORMATS:
                    audio_files.append(os.path.join(in_dir, f))

        if not audio_files:
            self._log("⚠  No supported audio files found in input folder.")
            return

        self._log(f"Found {len(audio_files)} file(s). Starting conversion…\n")
        converter = AudioConverter(output_dir=out_dir)
        total = len(audio_files)

        for idx, path in enumerate(audio_files, start=1):
            name = os.path.basename(path)
            self._log(f"[{idx}/{total}] {name}")
            result = converter.convert(path)
            if result.success:
                self._log(f"   ✓  → {os.path.basename(result.output_path)}")
            elif result.skipped:
                self._log(f"   ⚠  Skipped — {result.message}")
            else:
                self._log(f"   ✗  Failed  — {result.message}")

            pct = (idx / total) * 100
            self.progress_var.set(pct)
            self.progress_label.config(text=f"{idx}/{total} files  ({pct:.0f}%)")

        self._log("\n✅  Batch conversion complete!")

    def _log(self, msg: str):
        """Append a line to the log box."""
        self.log_box.configure(state="normal")
        self.log_box.insert("end", msg + "\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    # ------------------------------------------------------------------
    # Run loop
    # ------------------------------------------------------------------

    def run(self):
        self.root.mainloop()


# ======================================================================
# CLI argument parsing
# ======================================================================

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="AudioFormatter",
        description=(
            "Audio Format Standardization Utility\n"
            "Converts audio files to: WAV | 16 000 Hz | Mono | PCM 16-bit"
        ),
        formatter_class=argparse.RawTextHelpFormatter,
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--input", "-i",
        metavar="FOLDER",
        help="Folder containing audio files to convert (batch mode).",
    )
    group.add_argument(
        "--file", "-f",
        metavar="FILE",
        nargs="+",
        help="One or more audio files to convert.",
    )
    group.add_argument(
        "--gui",
        action="store_true",
        help="Launch the Tkinter GUI.",
    )
    parser.add_argument(
        "--output", "-o",
        metavar="FOLDER",
        default="output",
        help="Output directory for converted WAV files (default: output/).",
    )
    return parser.parse_args()


# ======================================================================
# Entry point
# ======================================================================

def main():
    args   = parse_args()
    logger = AudioLogger().get_logger()

    # ---- GUI mode -------------------------------------------------------
    if args.gui:
        logger.info("Launching GUI …")
        AudioFormatterGUI().run()
        return

    # ---- File mode ------------------------------------------------------
    bp = BatchProcessor(output_dir=args.output)

    if args.file:
        results = bp.process_files(args.file)
        bp.print_summary(results)
        return

    # ---- Folder / default mode ------------------------------------------
    input_folder = args.input or "input"
    results = bp.process_folder(input_folder)
    bp.print_summary(results)


if __name__ == "__main__":
    main()
