"""Optional pronunciation customizations used by experimental workflows."""

from __future__ import annotations

import json
from pathlib import Path


def apply_lexicon(text: str, lexicon_path: Path | None) -> str:
    """Add Roman pronunciation hints for explicitly listed words."""

    if not lexicon_path or not lexicon_path.is_file():
        return text
    try:
        mapping = json.loads(lexicon_path.read_text(encoding="utf-8"))
    except (OSError, TypeError, ValueError):
        return text
    result = text
    for source, hint in mapping.items():
        result = result.replace(source, f"{source} ({hint})")
    return result


def rough_romanize(text: str) -> str:
    """Experimental, intentionally conservative Hindi romanization.

    This is retained for A/B testing only; it is not enabled by default.
    """

    replacements = {
        "क्ष": "ksh", "त्र": "tr", "ज्ञ": "gy",
        "आ": "aa", "ा": "a", "इ": "i", "ि": "i", "ई": "ee", "ी": "i",
        "उ": "u", "ु": "u", "ऊ": "oo", "ू": "u", "ए": "e", "े": "e",
        "ऐ": "ai", "ै": "ai", "ओ": "o", "ो": "o", "औ": "au", "ौ": "au",
        "अ": "a", "ँ": "n", "ं": "n", "ः": "h", "ृ": "ri",
        "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "n",
        "च": "ch", "छ": "chh", "ज": "j", "झ": "jh", "ञ": "ny",
        "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n",
        "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n",
        "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m",
        "य": "y", "र": "r", "ल": "l", "व": "v",
        "श": "sh", "ष": "sh", "स": "s", "ह": "h",
        "।": ".", "’": "'", "”": '"', "“": '"',
    }
    result = text
    for source, replacement in replacements.items():
        result = result.replace(source, replacement)
    return result


def customize_text(
    text: str,
    *,
    lexicon_path: Path | None = None,
    roman_hint: bool = False,
) -> str:
    result = apply_lexicon(text, lexicon_path)
    return rough_romanize(result) if roman_hint else result
