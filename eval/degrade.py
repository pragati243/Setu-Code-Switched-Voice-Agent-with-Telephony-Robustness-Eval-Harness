import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
import numpy as np
import scipy.signal

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval.audio_io import read_wav, write_wav

TELEPHONY_SAMPLE_RATE = 8000
BANDPASS_LOW_HZ = 300
BANDPASS_HIGH_HZ = 3400

_FFMPEG_EXE = imageio_ffmpeg.get_ffmpeg_exe()


def _run_ffmpeg(args: list[str]) -> None:
    subprocess.run(
        [_FFMPEG_EXE, "-y", "-loglevel", "error", *args],
        check=True,
    )


def degrade_wav(input_path: Path, output_path: Path) -> None:
    """PSTN-like degradation: downsample to 8kHz, bandpass to the telephony band,
    then round-trip through G.711 mu-law to bake in real codec quantization artifacts."""
    pcm, sample_rate = read_wav(input_path)
    samples = np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768.0

    resampled = scipy.signal.resample_poly(samples, TELEPHONY_SAMPLE_RATE, sample_rate)

    sos = scipy.signal.butter(
        4, [BANDPASS_LOW_HZ, BANDPASS_HIGH_HZ], btype="bandpass", fs=TELEPHONY_SAMPLE_RATE, output="sos"
    )
    filtered = scipy.signal.sosfiltfilt(sos, resampled)
    filtered_int16 = np.clip(filtered * 32768.0, -32768, 32767).astype(np.int16)

    bandpassed_path = output_path.with_suffix(".bandpassed.wav")
    write_wav(bandpassed_path, filtered_int16.tobytes(), TELEPHONY_SAMPLE_RATE)

    mulaw_path = output_path.with_suffix(".mulaw.wav")
    try:
        _run_ffmpeg(
            ["-i", str(bandpassed_path), "-ar", str(TELEPHONY_SAMPLE_RATE), "-ac", "1",
             "-acodec", "pcm_mulaw", str(mulaw_path)]
        )
        _run_ffmpeg(
            ["-i", str(mulaw_path), "-ar", str(TELEPHONY_SAMPLE_RATE), "-ac", "1",
             "-acodec", "pcm_s16le", str(output_path)]
        )
    finally:
        bandpassed_path.unlink(missing_ok=True)
        mulaw_path.unlink(missing_ok=True)


def degrade_dataset(src_dir: Path, dst_dir: Path) -> None:
    dst_dir.mkdir(parents=True, exist_ok=True)
    wav_files = sorted(src_dir.glob("*.wav"))
    for i, src in enumerate(wav_files, start=1):
        degrade_wav(src, dst_dir / src.name)
        print(f"[{i}/{len(wav_files)}] degraded {src.name}")


if __name__ == "__main__":
    dataset_dir = Path(__file__).resolve().parent / "dataset"
    degrade_dataset(dataset_dir / "utterances", dataset_dir / "utterances_degraded")
