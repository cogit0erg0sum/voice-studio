from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import numpy as np
import soundfile as sf

from voice_app.engine import XTTSEngine
from voice_app.pipeline import VoicePipeline


class FakeEngine:
    def __init__(self, sample_rate: int = 24000, duration_seconds: float = 0.25) -> None:
        self.sample_rate = sample_rate
        self.duration_seconds = duration_seconds
        self.calls: list[tuple[str, str, str]] = []

    def _samples(self) -> np.ndarray:
        count = int(self.sample_rate * self.duration_seconds)
        timeline = np.arange(count, dtype=np.float32) / self.sample_rate
        return (0.1 * np.sin(2 * np.pi * 440 * timeline)).astype(np.float32)

    def synthesize(self, text, *, speaker_wav, language, split_sentences=True):
        self.calls.append((text, str(speaker_wav), language))
        return self._samples()

    def synthesize_to_file(self, text, *, speaker_wav, language, file_path):
        self.calls.append((text, str(speaker_wav), language))
        sf.write(file_path, self._samples(), self.sample_rate, subtype="PCM_16")


class PipelineTests(unittest.TestCase):
    def make_reference(self, root: Path) -> Path:
        reference = root / "reference.wav"
        sf.write(reference, np.zeros(2400, dtype=np.float32), 16000, subtype="PCM_16")
        return reference

    def test_engine_is_lazy(self) -> None:
        engine = XTTSEngine()
        self.assertFalse(engine.loaded)

    def test_single_pass_reuses_fake_engine_and_writes_audio(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            fake = FakeEngine(duration_seconds=0.25)
            output = root / "single.wav"
            result = VoicePipeline(fake).render(
                "hello world",
                self.make_reference(root),
                output_path=output,
            )
            samples, sample_rate = sf.read(result.output_path)
            self.assertEqual(sample_rate, 24000)
            self.assertEqual(len(samples), 6000)
            self.assertEqual(len(fake.calls), 1)

    def test_natural_mode_preserves_original_text_and_uses_one_pass(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            script = "This is a deliberately long sentence that must remain unchanged for comparison."
            fake = FakeEngine(duration_seconds=0.25)
            result = VoicePipeline(fake).render(
                script,
                self.make_reference(root),
                mode="natural",
                output_path=root / "natural.wav",
            )
            samples, sample_rate = sf.read(result.output_path)
            self.assertEqual(sample_rate, 24000)
            self.assertAlmostEqual(len(samples) / sample_rate, 0.25, delta=0.02)
            self.assertEqual(len(fake.calls), 1)
            self.assertEqual(fake.calls[0][0], script)
            self.assertNotIn("…", fake.calls[0][0])

    def test_structured_mode_keeps_text_enrichment(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            script = "This is a deliberately long sentence that receives the structured narration hint."
            fake = FakeEngine(duration_seconds=0.05)
            VoicePipeline(fake).render(
                script,
                self.make_reference(root),
                mode="structured",
                add_random_pauses=False,
                output_path=root / "structured.wav",
            )
            self.assertEqual(len(fake.calls), 1)
            self.assertIn("…", fake.calls[0][0])

    def test_tempo_argument_changes_duration(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            output = root / "slow.wav"
            VoicePipeline(FakeEngine(duration_seconds=0.25)).render(
                "hello",
                self.make_reference(root),
                speed=0.5,
                output_path=output,
            )
            samples, sample_rate = sf.read(output)
            self.assertEqual(sample_rate, 24000)
            self.assertAlmostEqual(len(samples) / sample_rate, 0.5, delta=0.03)

    def test_segmented_mode_is_deterministic_without_pause_jitter(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            output = root / "segmented.wav"
            fake = FakeEngine(duration_seconds=0.25)
            VoicePipeline(fake).render(
                "first\n\nsecond",
                self.make_reference(root),
                mode="segmented",
                add_random_pauses=False,
                output_path=output,
            )
            samples, sample_rate = sf.read(output)
            self.assertEqual(sample_rate, 24000)
            self.assertAlmostEqual(len(samples) / sample_rate, 3.3, delta=0.08)
            self.assertEqual(len(fake.calls), 2)

    def test_invalid_tempo_is_rejected_before_inference(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            fake = FakeEngine()
            with self.assertRaises(ValueError):
                VoicePipeline(fake).render(
                    "hello",
                    self.make_reference(root),
                    speed=0.1,
                    output_path=root / "invalid.wav",
                )
            self.assertEqual(fake.calls, [])


if __name__ == "__main__":
    unittest.main()
