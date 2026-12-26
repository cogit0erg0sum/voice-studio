#!/usr/bin/env python3
"""Text-file to XTTS v2 WAV/MP3 generation CLI."""

from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path
import sys


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from voice_app.audio import AudioProcessor
from voice_app.paths import ensure_output_dir, require_file
from voice_app.pipeline import VoicePipeline


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Generate speech with XTTS v2 using a reference audio file."
    )
    parser.add_argument("text_file", help="Path to an input UTF-8 .txt file")
    parser.add_argument(
        "--tempo",
        type=float,
        default=1.00,
        help="Post-process tempo (1.00 unchanged, 0.95 slower, 1.05 faster)",
    )
    parser.add_argument("--ref", required=True, help="Reference voice file")
    parser.add_argument("--lang", default="hi")
    parser.add_argument("--outdir", default=None, help="Output directory, project-relative by default")
    args = parser.parse_args(argv)

    text_path = require_file(args.text_file, label="text script", suffixes={".txt"})
    reference = require_file(
        args.ref,
        label="reference audio",
        suffixes={".wav", ".mp3", ".m4a", ".mpeg", ".aiff", ".aif", ".flac", ".ogg"},
    )
    text = text_path.read_text(encoding="utf-8").strip()
    if not text:
        raise SystemExit("❌ Empty text file!")

    output_dir = ensure_output_dir(args.outdir)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    wav_out = output_dir / f"{text_path.stem}_{timestamp}.wav"
    mp3_out = output_dir / f"{text_path.stem}_{timestamp}.mp3"

    print("🧪 Loading XTTS v2 model on first synthesis...")
    print(f"📖 Reading text from {text_path}")
    print(f"🎙️ Reference voice: {reference}")
    print(f"💾 Writing output to {wav_out}")

    pipeline = VoicePipeline()
    pipeline.render(
        text,
        reference,
        language=args.lang,
        mode="single_pass",
        speed=args.tempo,
        output_path=wav_out,
    )
    AudioProcessor().export_mp3(wav_out, mp3_out)

    print("✅ Done!")
    print(f"WAV: {wav_out}")
    print(f"MP3: {mp3_out}")


if __name__ == "__main__":
    main()
