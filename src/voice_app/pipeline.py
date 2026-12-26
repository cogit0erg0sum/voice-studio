"""Shared single-pass and segmented XTTS rendering pipeline."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import shutil
import tempfile
import threading

from .audio import AudioProcessor, fade_edges, peak_normalize
from .engine import XTTSEngine
from .paths import AUDIO_SUFFIXES, ensure_output_dir, require_file, resolve_path, resolve_reference_files, unique_output_path
from .pronunciation import customize_text
from .text import parse_script


NATURAL_NARRATION = "natural"
STRUCTURED_NARRATION = "structured"


@dataclass(frozen=True)
class RenderResult:
    output_path: Path
    logs: tuple[str, ...]


class VoicePipeline:
    """One local pipeline instance; jobs are serialized for model safety."""

    def __init__(self, engine: XTTSEngine | None = None, audio: AudioProcessor | None = None) -> None:
        self.engine = engine or XTTSEngine()
        self.audio = audio or AudioProcessor()
        self._job_lock = threading.RLock()

    def render(
        self,
        script_text: str,
        reference: str | Path,
        *,
        language: str = "hi",
        mode: str = "single_pass",
        speed: float = 1.0,
        output_path: str | Path | None = None,
        output_dir: str | Path | None = None,
        output_prefix: str = "voice",
        bgm: str | Path | None = None,
        target_lufs: float | None = None,
        add_random_pauses: bool = True,
        prepare_reference: bool = False,
        lexicon_path: str | Path | None = None,
        roman_hint: bool = False,
        peak: float | None = None,
    ) -> RenderResult:
        requested_mode = mode
        natural_mode = mode == NATURAL_NARRATION
        if mode == NATURAL_NARRATION:
            mode = "single_pass"
        elif mode == STRUCTURED_NARRATION:
            mode = "segmented"
        if mode not in {"single_pass", "segmented"}:
            raise ValueError("mode must be 'single_pass', 'segmented', 'natural', or 'structured'")
        if not script_text or not script_text.strip():
            raise ValueError("Script must not be empty")
        if not 0.5 <= speed <= 2.0:
            raise ValueError("Tempo must be between 0.5 and 2.0")

        # Natural narration is deliberately the least processed comparison
        # path: original text, no lexicon/romanization, no peak/LUFS pass.
        if natural_mode:
            lexicon_path = None
            roman_hint = False
            peak = None
            target_lufs = None

        references = resolve_reference_files(reference)
        background = require_file(bgm, label="background audio", suffixes=AUDIO_SUFFIXES) if bgm else None
        lexicon = resolve_path(lexicon_path) if lexicon_path else None
        final_path = self._output_path(output_path, output_dir, output_prefix)
        speaker_wav: str | list[str] = str(references[0]) if len(references) == 1 else [str(path) for path in references]

        with self._job_lock:
            with tempfile.TemporaryDirectory(prefix="voice_pipeline_") as temp_dir:
                work = Path(temp_dir)
                if prepare_reference:
                    prepared = work / "reference_16k.wav"
                    self.audio.convert_reference(references[0], prepared)
                    speaker_wav = str(prepared)

                if mode == "single_pass":
                    current = self._render_single_pass(
                        script_text,
                        speaker_wav,
                        language,
                        speed,
                        work,
                        peak,
                        lexicon,
                        roman_hint,
                    )
                else:
                    current = self._render_segmented(
                        script_text,
                        speaker_wav,
                        language,
                        speed,
                        work,
                        target_lufs,
                        add_random_pauses,
                    )

                if target_lufs is not None and mode == "single_pass":
                    normalized = work / "normalized.wav"
                    self.audio.loudness_normalize(current, normalized, target_lufs)
                    current = normalized
                if background:
                    mixed = work / "mixed.wav"
                    self.audio.mix_background(current, background, mixed)
                    current = mixed

                final_path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(current, final_path)

        return RenderResult(final_path, (f"Mode: {requested_mode}", f"Final: {final_path}"))

    def _render_single_pass(
        self,
        script_text: str,
        speaker_wav: str | list[str],
        language: str,
        speed: float,
        work: Path,
        peak: float | None,
        lexicon: Path | None,
        roman_hint: bool,
    ) -> Path:
        text = customize_text(script_text.strip(), lexicon_path=lexicon, roman_hint=roman_hint)
        samples = self.engine.synthesize(
            text,
            speaker_wav=speaker_wav,
            language=language,
            split_sentences=True,
        )
        if peak is not None:
            samples = fade_edges(samples, self.audio.target_sr)
            samples = peak_normalize(samples, peak)
        source = work / "single_pass.wav"
        self.audio.write_wave(samples, source)
        if abs(speed - 1.0) > 1e-3:
            adjusted = work / "tempo.wav"
            self.audio.tempo(source, adjusted, speed)
            return adjusted
        return source

    def _render_segmented(
        self,
        script_text: str,
        speaker_wav: str | list[str],
        language: str,
        speed: float,
        work: Path,
        target_lufs: float | None,
        add_random_pauses: bool,
    ) -> Path:
        units = parse_script(script_text, add_random_pauses=add_random_pauses)
        segments: list[Path] = []
        for index, unit in enumerate(units):
            if unit.is_silence:
                silence = work / f"silence_{index:03d}.wav"
                self.audio.silence(unit.pause_after, silence)
                segments.append(silence)
                continue

            raw = work / f"segment_{index:03d}.wav"
            self.engine.synthesize_to_file(
                unit.text or "",
                speaker_wav=speaker_wav,
                language=language,
                file_path=str(raw),
            )
            normalized = work / f"segment_{index:03d}_24k.wav"
            self.audio.normalize(raw, normalized)
            current = normalized
            if abs(speed - 1.0) > 1e-3:
                adjusted = work / f"segment_{index:03d}_tempo.wav"
                self.audio.tempo(current, adjusted, speed)
                current = adjusted
            segments.append(current)
            if unit.pause_after > 0:
                silence = work / f"pause_{index:03d}.wav"
                self.audio.silence(unit.pause_after, silence)
                segments.append(silence)

        master = work / "master.wav"
        self.audio.concat(segments, master)
        if target_lufs is None:
            return master
        normalized = work / "normalized.wav"
        self.audio.loudness_normalize(master, normalized, target_lufs)
        return normalized

    @staticmethod
    def _output_path(
        output_path: str | Path | None,
        output_dir: str | Path | None,
        output_prefix: str,
    ) -> Path:
        if output_path is not None:
            return resolve_path(output_path)
        return unique_output_path(ensure_output_dir(output_dir), output_prefix, ".wav")
