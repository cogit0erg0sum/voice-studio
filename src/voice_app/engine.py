"""Lazy XTTS v2 engine with process-local model reuse."""

from __future__ import annotations

import threading
from typing import Any

import numpy as np


MODEL_NAME = "tts_models/multilingual/multi-dataset/xtts_v2"


class XTTSEngine:
    """Load XTTS only on first synthesis and serialize inference per process."""

    def __init__(self, *, model_name: str = MODEL_NAME, gpu: bool = False) -> None:
        self.model_name = model_name
        self.gpu = gpu
        self._tts: Any | None = None
        self._lock = threading.RLock()

    @property
    def loaded(self) -> bool:
        return self._tts is not None

    def _load(self) -> Any:
        if self._tts is None:
            from TTS.api import TTS
            import torch

            # Compatibility allowlist used by the existing PyTorch 2.5 setup.
            torch.serialization.add_safe_globals([
                __import__("TTS.tts.configs.xtts_config", fromlist=["XttsConfig"]).XttsConfig,
                __import__("TTS.tts.models.xtts", fromlist=["XttsAudioConfig"]).XttsAudioConfig,
            ])
            self._tts = TTS(self.model_name, progress_bar=False, gpu=self.gpu)
        return self._tts

    def synthesize(
        self,
        text: str,
        *,
        speaker_wav: str | list[str],
        language: str,
        split_sentences: bool = True,
    ) -> np.ndarray:
        with self._lock:
            audio = self._load().tts(
                text=text,
                speaker_wav=speaker_wav,
                language=language,
                split_sentences=split_sentences,
            )
            return np.asarray(audio, dtype=np.float32)

    def synthesize_to_file(
        self,
        text: str,
        *,
        speaker_wav: str | list[str],
        language: str,
        file_path: str,
    ) -> None:
        with self._lock:
            self._load().tts_to_file(
                text=text,
                speaker_wav=speaker_wav,
                language=language,
                file_path=file_path,
            )
