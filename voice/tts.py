# Modified from Distil Labs' VoiceTeller (Apache License 2.0). See NOTICE.
"""TTS module — Protocol + Qwen3 implementation.

Pure model inference, no speaker I/O.
"""

from __future__ import annotations

import os
import subprocess
import tempfile
from typing import Protocol, runtime_checkable
import wave

import numpy as np


@runtime_checkable
class TTSModule(Protocol):
    """Structural type for any TTS backend."""

    def synthesize(self, text: str) -> tuple[np.ndarray, int]:
        """Convert text to audio. Returns (mono float32 array, sample_rate)."""
        ...


class MacSayTTS:
    """Fast macOS system-voice backend for interactive demos."""

    def synthesize(self, text: str) -> tuple[np.ndarray, int]:
        aiff_path = None
        wav_path = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".aiff", delete=False) as tmp:
                aiff_path = tmp.name
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                wav_path = tmp.name
            subprocess.run(
                ["say", "-o", aiff_path, text],
                check=True,
                capture_output=True,
                timeout=10,
            )
            subprocess.run(
                ["afconvert", "-f", "WAVE", "-d", "LEI16", aiff_path, wav_path],
                check=True,
                capture_output=True,
                timeout=10,
            )
            with wave.open(wav_path, "rb") as audio_file:
                channels = audio_file.getnchannels()
                sample_width = audio_file.getsampwidth()
                sample_rate = audio_file.getframerate()
                frames = audio_file.readframes(audio_file.getnframes())
            if sample_width != 2:
                raise ValueError(f"Unsupported macOS voice sample width: {sample_width}")
            samples = np.frombuffer(frames, dtype="<i2").astype(np.float32) / 32768.0
            if channels > 1:
                samples = samples.reshape(-1, channels).mean(axis=1)
            return samples, sample_rate
        finally:
            for path in (aiff_path, wav_path):
                if path:
                    try:
                        os.unlink(path)
                    except FileNotFoundError:
                        pass


class KokoroTTS:
    """Fast 82M-parameter Kokoro voice using the local MPS/CPU runtime."""

    def __init__(self, voice: str = "af_heart", device: str = "auto"):
        from kokoro import KPipeline

        if device == "auto":
            import torch
            device = "mps" if torch.backends.mps.is_available() else "cpu"
        self.pipeline = KPipeline(lang_code="a", repo_id="hexgrad/Kokoro-82M", device=device)
        self.voice = voice

    def synthesize(self, text: str) -> tuple[np.ndarray, int]:
        chunks = []
        for result in self.pipeline(text, voice=self.voice):
            audio = result.audio
            if hasattr(audio, "detach"):
                audio = audio.detach().cpu().numpy()
            chunks.append(np.asarray(audio, dtype=np.float32))
        if not chunks:
            return np.zeros(0, dtype=np.float32), 24000
        return np.concatenate(chunks), 24000


class Qwen3TTS:
    """Qwen3-TTS-12Hz-0.6B-Base wrapper (voice-clone mode).

    Uses ``qwen_tts.Qwen3TTSModel`` with local weights.  The Base model
    always requires a reference audio clip for voice cloning.
    """

    def __init__(
        self,
        model_path: str = "models/Qwen3-TTS-12Hz-0.6B-Base",
        ref_audio_path: str = "assets/default_voice.wav",
        ref_text: str = "Hello, welcome to BankCo.",
        device: str = "auto",
    ):
        import torch
        from qwen_tts import Qwen3TTSModel

        self.model = Qwen3TTSModel.from_pretrained(
            model_path,
            device_map=device,
            dtype=torch.bfloat16,
        )
        # Pre-compute the voice-clone prompt so we don't re-extract
        # speaker embeddings on every call.
        self.voice_clone_prompt = self.model.create_voice_clone_prompt(
            ref_audio=ref_audio_path,
            ref_text=ref_text,
        )

    def synthesize(self, text: str) -> tuple[np.ndarray, int]:
        wavs, sr = self.model.generate_voice_clone(
            text=text,
            language="English",
            voice_clone_prompt=self.voice_clone_prompt,
            non_streaming_mode=True,
            # At 12 Hz this bounds synthesis to roughly 21 seconds and prevents
            # a malformed generation from keeping the voice request open forever.
            max_new_tokens=256,
        )
        return wavs[0], sr
