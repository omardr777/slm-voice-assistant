# Modified from Distil Labs' VoiceTeller (Apache License 2.0). See NOTICE.
"""ASR module — Protocol + Qwen3 implementation.

Pure model inference, no microphone I/O.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

import numpy as np


@runtime_checkable
class ASRModule(Protocol):
    """Structural type for any ASR backend."""

    def transcribe(self, audio: np.ndarray, sample_rate: int) -> str:
        """Convert a mono float32 audio array to text."""
        ...


class Qwen3ASR:
    """Qwen3-ASR-0.6B wrapper.

    Uses ``qwen_asr.Qwen3ASRModel`` with local weights.
    The model handles resampling internally, so *audio* can be at any rate.
    """

    def __init__(self, model_path: str = "models/Qwen3-ASR-0.6B", device: str = "auto"):
        import torch
        from qwen_asr import Qwen3ASRModel

        self.model = Qwen3ASRModel.from_pretrained(
            model_path,
            dtype=torch.bfloat16,
            device_map=device,
        )

    def transcribe(self, audio: np.ndarray, sample_rate: int) -> str:
        results = self.model.transcribe(audio=(audio, sample_rate))
        return results[0].text


class WhisperASR:
    """faster-whisper on the CPU. Works on Windows, Linux and macOS."""

    def __init__(self, model_name: str = "base.en"):
        from faster_whisper import WhisperModel

        self.model = WhisperModel(model_name, device="cpu", compute_type="int8")

    def transcribe(self, audio: np.ndarray, sample_rate: int) -> str:
        segments, _ = self.model.transcribe(
            audio,
            language="en",
            beam_size=1,
            vad_filter=True,
            condition_on_previous_text=False,
        )
        return " ".join(segment.text.strip() for segment in segments).strip()


class MLXQwenASR:
    """Client for the isolated MLX Qwen3-ASR service."""

    def __init__(self, base_url: str = "http://127.0.0.1:8007"):
        import httpx
        import soundfile as sf

        self.http = httpx.Client(base_url=base_url, timeout=30)
        self._soundfile = sf

    def transcribe(self, audio: np.ndarray, sample_rate: int) -> str:
        import io

        buffer = io.BytesIO()
        self._soundfile.write(buffer, audio, sample_rate, format="WAV", subtype="PCM_16")
        response = self.http.post(
            "/v1/audio/transcriptions",
            files={"audio": ("audio.wav", buffer.getvalue(), "audio/wav")},
        )
        response.raise_for_status()
        return response.json()["text"]
