"""Portable project paths and small input-validation helpers.

This module deliberately has no ML or audio-library imports so it can be
tested without loading XTTS or downloading model weights.
"""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4


PROJECT_ROOT = Path(__file__).resolve().parents[2]
INPUTS_DIR = PROJECT_ROOT / "inputs"
OUTPUTS_DIR = PROJECT_ROOT / "outputs"
AUDIO_SUFFIXES = {".wav", ".mp3", ".m4a", ".mpeg", ".aiff", ".aif", ".flac", ".ogg"}


def resolve_path(value: str | Path, *, base_dir: Path = PROJECT_ROOT) -> Path:
    """Resolve a user path while preserving absolute paths.

    Relative paths are project-relative, which makes commands portable when
    launched from outside the repository root.
    """

    path = Path(value).expanduser()
    if not path.is_absolute():
        path = base_dir / path
    return path.resolve()


def require_file(
    value: str | Path,
    *,
    label: str,
    suffixes: set[str] | None = None,
    base_dir: Path = PROJECT_ROOT,
) -> Path:
    """Resolve and validate an existing regular file."""

    path = resolve_path(value, base_dir=base_dir)
    if not path.is_file():
        raise FileNotFoundError(f"Missing {label}: {path}")
    if suffixes and path.suffix.lower() not in {s.lower() for s in suffixes}:
        allowed = ", ".join(sorted(suffixes))
        raise ValueError(f"Unsupported {label} type: {path.suffix or '<none>'}; expected {allowed}")
    return path


def ensure_output_dir(value: str | Path | None = None) -> Path:
    """Return a project-relative output directory and create it if needed."""

    path = OUTPUTS_DIR if value is None else resolve_path(value)
    path.mkdir(parents=True, exist_ok=True)
    return path


def resolve_reference_files(value: str | Path) -> list[Path]:
    """Resolve one reference file or a directory of supported WAV references."""

    path = resolve_path(value)
    if path.is_dir():
        files = sorted(
            candidate for candidate in path.iterdir()
            if candidate.is_file() and candidate.suffix.lower() in AUDIO_SUFFIXES
        )
        if not files:
            raise FileNotFoundError(f"No reference audio files found in {path}")
        return files
    return [require_file(value, label="reference audio", suffixes=AUDIO_SUFFIXES)]


def unique_output_path(output_dir: Path, prefix: str, suffix: str) -> Path:
    """Create a collision-resistant output name without touching the file."""

    safe_prefix = "".join(char if char.isalnum() or char in "-_" else "_" for char in prefix).strip("_")
    safe_prefix = safe_prefix or "voice"
    return output_dir / f"{safe_prefix}_{uuid4().hex[:12]}{suffix}"
