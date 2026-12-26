"""Backward-compatible single-pass session wrapper."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import sys


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from voice_app.paths import ensure_output_dir, require_file, resolve_path
from voice_app.pipeline import VoicePipeline


ROOT = PROJECT_ROOT
OUT = ensure_output_dir()


def main(script_txt: str, ref_path: str, out_name: str, language: str = "hi", lexicon_json: str | None = None):
    script_file = require_file(script_txt, label="script", suffixes={".txt"})
    text = script_file.read_text(encoding="utf-8").strip()
    if not text:
        raise ValueError(f"Empty script: {script_file}")

    lexicon = resolve_path(lexicon_json) if lexicon_json else None
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    output_path = OUT / f"{out_name}_{timestamp}_ONEPASS.wav"
    result = VoicePipeline().render(
        text,
        ref_path,
        language=language,
        mode="single_pass",
        output_path=output_path,
        lexicon_path=lexicon,
        peak=0.97,
    )
    print("FINAL:", result.output_path)
    return result.output_path


if __name__ == "__main__":
    if len(sys.argv) < 4:
        print(
            "Usage: python scripts/make_session_singlepass.py "
            "<script_txt> <ref_file_or_folder> <out_name> [language] [lexicon_json]"
        )
        raise SystemExit(1)
    lang = sys.argv[4] if len(sys.argv) > 4 else "hi"
    lexicon = sys.argv[5] if len(sys.argv) > 5 else None
    main(sys.argv[1], sys.argv[2], sys.argv[3], language=lang, lexicon_json=lexicon)
