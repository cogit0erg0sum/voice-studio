"""Backward-compatible full session renderer using shared modules."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import sys


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from voice_app.audio import AudioProcessor
from voice_app.paths import ensure_output_dir, require_file
from voice_app.pipeline import VoicePipeline


def main(script_txt: str, ref_path: str, name: str, bgm_path: str | None = None) -> None:
    script = require_file(script_txt, label="script", suffixes={".txt"})
    text = script.read_text(encoding="utf-8").strip()
    if not text:
        raise ValueError(f"Empty script: {script}")

    output_dir = ensure_output_dir()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    onepass = output_dir / f"{name}_{timestamp}_ONEPASS.wav"
    VoicePipeline().render(
        text,
        ref_path,
        language="hi",
        mode="single_pass",
        output_path=onepass,
        peak=0.97,
    )

    audio = AudioProcessor()
    master = onepass.with_name(f"{onepass.stem}_master.wav")
    audio.master(onepass, master)
    final = master

    if bgm_path:
        bgm = require_file(
            bgm_path,
            label="background audio",
            suffixes={".wav", ".mp3", ".m4a", ".mpeg", ".aiff", ".aif", ".flac", ".ogg"},
        )
        final = master.with_name(f"{master.stem}_bgm.wav")
        audio.mix_background(master, bgm, final, volume_db=-28.0)

    mp3 = output_dir / f"{name}_final.mp3"
    m4a = output_dir / f"{name}_final.m4a"
    audio.export_mp3(final, mp3, sample_rate=44100, bitrate="320k")
    audio.export_m4a(final, m4a)

    print("✅ Done:")
    print("WAV 24k :", final)
    print("MP3     :", mp3)
    print("M4A 48k :", m4a)


if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("Usage: ./scripts/render_full.sh <script_txt> <ref_file_or_folder> <name> [bgm]")
        raise SystemExit(1)
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None)
