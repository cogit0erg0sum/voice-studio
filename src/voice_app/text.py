"""Script parsing and pause handling for the local voice pipeline."""

from __future__ import annotations

from dataclasses import dataclass
import random
import re
from typing import Protocol


class RandomSource(Protocol):
    def uniform(self, a: float, b: float) -> float: ...


@dataclass(frozen=True)
class SpeechUnit:
    """One spoken line or an explicit silence segment."""

    text: str | None
    pause_after: float = 0.0

    @property
    def is_silence(self) -> bool:
        return self.text is None


def enrich_text(line: str) -> str:
    """Add a gentle mid-line pause to long lines, preserving old behavior."""

    text = line.strip()
    if len(text) > 35 and "…" not in text:
        words = re.sub(r"\s+", " ", text).split(" ")
        midpoint = len(words) // 2
        text = " ".join(words[:midpoint]) + "… " + " ".join(words[midpoint:])
    return text


def parse_script(
    script_text: str,
    *,
    add_random_pauses: bool = True,
    rng: RandomSource | None = None,
) -> list[SpeechUnit]:
    """Parse line-oriented scripts into speech and silence units.

    Blank lines preserve the existing 1.0–1.6 second pause behavior. A line
    may contain ``[PAUSE=seconds]`` to override its trailing pause.
    """

    if not script_text or not script_text.strip():
        raise ValueError("Script must not be empty")

    source = rng or random
    units: list[SpeechUnit] = []
    for raw_line in script_text.splitlines():
        line = raw_line.strip()
        if not line:
            pause = source.uniform(1.0, 1.6) if add_random_pauses else 1.2
            units.append(SpeechUnit(None, round(pause, 2)))
            continue

        marker = re.search(r"\[PAUSE=(\d+(?:\.\d+)?)\]", line)
        if marker:
            line = re.sub(r"\[PAUSE=.*?\]", "", line).strip()
            pause_after = float(marker.group(1))
        else:
            pause_after = source.uniform(0.6, 1.2) if add_random_pauses else 0.8

        if not line:
            units.append(SpeechUnit(None, max(0.0, pause_after)))
            continue

        units.append(SpeechUnit(enrich_text(line), max(0.0, pause_after)))

    if not units:
        raise ValueError("Script must contain at least one line")
    return units
