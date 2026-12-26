from __future__ import annotations

import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class RenderingContractTests(unittest.TestCase):
    def read(self, relative_path: str) -> str:
        return (PROJECT_ROOT / relative_path).read_text(encoding="utf-8")

    def test_gradio_is_local_only(self) -> None:
        source = self.read("scripts/app.py")
        self.assertIn('demo.launch(share=False, server_name="127.0.0.1"', source)
        self.assertNotIn('share=True, server_name="0.0.0.0"', source)

    def test_gradio_exposes_both_comparison_modes(self) -> None:
        source = self.read("scripts/app.py")
        pipeline = self.read("src/voice_app/pipeline.py")
        self.assertIn('NATURAL_NARRATION = "natural"', pipeline)
        self.assertIn('STRUCTURED_NARRATION = "structured"', pipeline)
        self.assertIn('("Natural narration", NATURAL_NARRATION)', source)
        self.assertIn('("Structured narration (current)", STRUCTURED_NARRATION)', source)
        self.assertIn('mode=narration_mode', source)

    def test_background_audio_uses_audio_timestamp_filter(self) -> None:
        source = self.read("src/voice_app/audio.py")
        self.assertIn("atrim=0,asetpts=PTS-STARTPTS[bg]", source)
        self.assertNotIn("atrim=0,setpts=PTS-STARTPTS[bg]", source)

    def test_active_renderers_force_24khz_mono_pcm(self) -> None:
        audio = self.read("src/voice_app/audio.py")
        full = self.read("scripts/render_full.py")
        self.assertIn('"-ar", self.target_sr, "-ac", "1", "-c:a", "pcm_s16le"', audio)
        self.assertIn("audio.master(onepass, master)", full)
        self.assertIn("audio.export_m4a(final, m4a)", full)

    def test_temporary_workspaces_are_cleaned(self) -> None:
        pipeline = self.read("src/voice_app/pipeline.py")
        self.assertIn('with tempfile.TemporaryDirectory(prefix="voice_pipeline_")', pipeline)

    def test_project_scripts_do_not_use_the_old_desktop_path(self) -> None:
        for relative_path in (
            "scripts/generate.py",
            "scripts/app.py",
            "scripts/make_session_singlepass.py",
            "scripts/render_full.py",
        ):
            self.assertNotIn(str(Path.home()), self.read(relative_path))


if __name__ == "__main__":
    unittest.main()
