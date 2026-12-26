"""Centralized FFmpeg and WAV operations for the local pipeline."""

from __future__ import annotations

from pathlib import Path
import subprocess
import tempfile
from typing import Sequence

import numpy as np
import soundfile as sf


class AudioProcessor:
    def __init__(self, *, target_sr: int = 24000, timeout_seconds: int = 900) -> None:
        self.target_sr = target_sr
        self.timeout_seconds = timeout_seconds

    def run(self, command: Sequence[str | Path]) -> None:
        args = [str(part) for part in command]
        try:
            result = subprocess.run(
                args,
                capture_output=True,
                text=True,
                timeout=self.timeout_seconds,
            )
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError(f"FFmpeg timed out after {self.timeout_seconds}s") from exc
        if result.returncode:
            raise RuntimeError(
                f"Command failed: {' '.join(args)}\n{result.stdout}\n{result.stderr}"
            )

    def write_wave(self, samples: np.ndarray, output_path: Path) -> None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        sf.write(output_path, np.asarray(samples, dtype=np.float32), self.target_sr, subtype="PCM_16")

    def convert_reference(self, source: Path, output_path: Path) -> None:
        self.run([
            "ffmpeg", "-y", "-i", source,
            "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", output_path,
        ])

    def normalize(self, source: Path, output_path: Path) -> None:
        self.run([
            "ffmpeg", "-y", "-i", source,
            "-ar", self.target_sr, "-ac", "1", "-c:a", "pcm_s16le", output_path,
        ])

    def tempo(self, source: Path, output_path: Path, speed: float) -> None:
        if not 0.5 <= speed <= 2.0:
            raise ValueError("Tempo must be between 0.5 and 2.0")
        self.run([
            "ffmpeg", "-y", "-i", source,
            "-af", f"atempo={speed}",
            "-ar", self.target_sr, "-ac", "1", "-c:a", "pcm_s16le", output_path,
        ])

    def silence(self, seconds: float, output_path: Path) -> None:
        if seconds < 0:
            raise ValueError("Silence duration cannot be negative")
        self.run([
            "ffmpeg", "-y",
            "-f", "lavfi", "-i", f"anullsrc=r={self.target_sr}:cl=mono",
            "-t", seconds, "-c:a", "pcm_s16le", output_path,
        ])

    def concat(self, sources: Sequence[Path], output_path: Path) -> None:
        if not sources:
            raise ValueError("At least one audio segment is required")
        list_path = output_path.with_suffix(".concat.txt")
        try:
            with list_path.open("w", encoding="utf-8") as handle:
                for source in sources:
                    escaped = str(source).replace("'", "'\\''")
                    handle.write(f"file '{escaped}'\n")
            self.run([
                "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", list_path,
                "-ar", self.target_sr, "-ac", "1", "-c:a", "pcm_s16le", output_path,
            ])
        finally:
            list_path.unlink(missing_ok=True)

    def loudness_normalize(self, source: Path, output_path: Path, target_lufs: float = -16.0) -> None:
        self.run([
            "ffmpeg", "-y", "-i", source,
            "-af", f"loudnorm=I={target_lufs}:TP=-1.0:LRA=11:print_format=summary",
            "-ar", self.target_sr, "-ac", "1", "-c:a", "pcm_s16le", output_path,
        ])

    def mix_background(
        self,
        voice: Path,
        background: Path,
        output_path: Path,
        *,
        volume_db: float = -24.0,
    ) -> None:
        self.run([
            "ffmpeg", "-y", "-i", voice,
            "-stream_loop", "-1", "-i", background,
            "-filter_complex",
            f"[1:a]volume={volume_db}dB,atrim=0,asetpts=PTS-STARTPTS[bg];"
            "[0:a][bg]amix=inputs=2:duration=shortest,dynaudnorm=f=150:g=5",
            "-ar", self.target_sr, "-ac", "1", "-c:a", "pcm_s16le", output_path,
        ])

    def master(self, source: Path, output_path: Path) -> None:
        self.run([
            "ffmpeg", "-y", "-i", source,
            "-af",
            "highpass=f=80,lowpass=f=9000,"
            "compand=attacks=0.005:decays=0.25:"
            "points=-60/-60|-30/-20|-10/-6|0/-3:gain=0,"
            "dynaudnorm=f=150:g=5,"
            "loudnorm=I=-16:TP=-1.0:LRA=11:print_format=summary",
            "-ar", self.target_sr, "-ac", "1", "-c:a", "pcm_s16le", output_path,
        ])

    def export_mp3(
        self,
        source: Path,
        output_path: Path,
        *,
        sample_rate: int | None = None,
        bitrate: str = "128k",
    ) -> None:
        self.run([
            "ffmpeg", "-y", "-i", source,
            "-ar", sample_rate or self.target_sr, "-ac", "1",
            "-c:a", "libmp3lame", "-b:a", bitrate,
            output_path,
        ])

    def export_m4a(self, source: Path, output_path: Path, *, sample_rate: int = 48000) -> None:
        self.run([
            "ffmpeg", "-y", "-i", source,
            "-ar", sample_rate, "-ac", "1", "-c:a", "aac", "-b:a", "192k",
            output_path,
        ])


def peak_normalize(samples: np.ndarray, peak: float = 0.97) -> np.ndarray:
    data = np.asarray(samples, dtype=np.float32)
    maximum = float(np.max(np.abs(data))) if data.size else 0.0
    if maximum > 1e-6:
        data = data * (peak / maximum)
    return data


def fade_edges(samples: np.ndarray, sample_rate: int, milliseconds: float = 5.0) -> np.ndarray:
    data = np.asarray(samples, dtype=np.float32).copy()
    fade = int(milliseconds / 1000 * sample_rate)
    if data.size > 2 * fade and fade > 0:
        ramp = np.linspace(0, 1, fade, dtype=np.float32)
        data[:fade] *= ramp
        data[-fade:] *= ramp[::-1]
    return data
