import asyncio
import io
import wave
from dataclasses import dataclass

from faster_whisper import WhisperModel

from server.common.config import get_settings

_MODEL: WhisperModel | None = None


@dataclass
class TranscriptionResult:
    text: str
    confidence: float


def _get_model() -> WhisperModel:
    global _MODEL
    if _MODEL is None:
        settings = get_settings()
        _MODEL = WhisperModel(
            settings.whisper_model_size,
            device=settings.whisper_device,
            compute_type=settings.whisper_compute_type,
        )
    return _MODEL


def _pcm_to_wav_bytes(pcm: bytes, sample_rate: int) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm)
    return buf.getvalue()


def _transcribe_sync(pcm: bytes, sample_rate: int) -> TranscriptionResult:
    wav_bytes = _pcm_to_wav_bytes(pcm, sample_rate)
    segments, _info = _get_model().transcribe(io.BytesIO(wav_bytes), vad_filter=False)

    texts, logprobs = [], []
    for segment in segments:
        stripped = segment.text.strip()
        if stripped:
            texts.append(stripped)
            logprobs.append(segment.avg_logprob)

    text = " ".join(texts)
    confidence = sum(logprobs) / len(logprobs) if logprobs else 0.0
    return TranscriptionResult(text=text, confidence=confidence)


async def transcribe(pcm: bytes, sample_rate: int | None = None) -> TranscriptionResult:
    sample_rate = sample_rate or get_settings().vad_sample_rate
    return await asyncio.to_thread(_transcribe_sync, pcm, sample_rate)
