import io
import wave
from pathlib import Path

import av


def read_wav(path: Path) -> tuple[bytes, int]:
    with wave.open(str(path), "rb") as wf:
        assert wf.getnchannels() == 1 and wf.getsampwidth() == 2, "expected mono 16-bit PCM"
        return wf.readframes(wf.getnframes()), wf.getframerate()


def write_wav(path: Path, pcm: bytes, sample_rate: int) -> None:
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm)


def mp3_bytes_to_pcm16(mp3_bytes: bytes, sample_rate: int) -> bytes:
    container = av.open(io.BytesIO(mp3_bytes))
    resampler = av.AudioResampler(format="s16", layout="mono", rate=sample_rate)
    pcm = bytearray()
    for frame in container.decode(audio=0):
        for resampled in resampler.resample(frame):
            pcm.extend(bytes(resampled.planes[0]))
    return bytes(pcm)
