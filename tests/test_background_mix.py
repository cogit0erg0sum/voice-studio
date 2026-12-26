from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from voice_app.audio import AudioProcessor


FFMPEG = shutil.which("ffmpeg")
FFPROBE = shutil.which("ffprobe")


@unittest.skipUnless(FFMPEG and FFPROBE, "ffmpeg and ffprobe are required")
class BackgroundMixTests(unittest.TestCase):
    def run_ffmpeg(self, *args: str) -> None:
        result = subprocess.run(
            [FFMPEG, "-hide_banner", "-loglevel", "error", *args],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def probe_audio(self, path: Path) -> dict[str, str]:
        result = subprocess.run(
            [
                FFPROBE,
                "-v",
                "error",
                "-select_streams",
                "a:0",
                "-show_entries",
                "stream=sample_rate,channels,duration",
                "-of",
                "json",
                str(path),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        return json.loads(result.stdout)["streams"][0]

    def test_background_mix_succeeds_with_audio_timestamp_reset(self) -> None:
        with tempfile.TemporaryDirectory(prefix="voice_app_mix_test_") as temp_dir:
            root = Path(temp_dir)
            voice = root / "voice.wav"
            bgm = root / "bgm.wav"
            output = root / "mixed.wav"

            self.run_ffmpeg(
                "-f", "lavfi",
                "-i", "sine=frequency=440:duration=2:sample_rate=24000",
                "-ac", "1",
                "-ar", "24000",
                "-c:a", "pcm_s16le",
                str(voice),
            )
            self.run_ffmpeg(
                "-f", "lavfi",
                "-i", "sine=frequency=220:duration=4:sample_rate=44100",
                "-ac", "2",
                "-ar", "44100",
                "-c:a", "pcm_s16le",
                str(bgm),
            )

            AudioProcessor().mix_background(voice, bgm, output)

            metadata = self.probe_audio(output)
            self.assertEqual(metadata["sample_rate"], "24000")
            self.assertEqual(metadata["channels"], 1)
            self.assertAlmostEqual(float(metadata["duration"]), 2.0, delta=0.1)


if __name__ == "__main__":
    unittest.main()
