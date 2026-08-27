import asyncio
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from eval.audio_io import mp3_bytes_to_pcm16, write_wav
from eval.dataset.utterance_spec import UTTERANCES, VOICES
from server.common.config import get_settings
from server.tts.tts_service import synthesize

OUT_DIR = Path(__file__).resolve().parent / "utterances"
LABELS_PATH = Path(__file__).resolve().parent / "labels.csv"


async def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    sample_rate = get_settings().vad_sample_rate

    rows = []
    for i, item in enumerate(UTTERANCES):
        voice = VOICES[i % len(VOICES)]
        filename = f"{i:03d}_{item['density']}_{item['intent']}.wav"

        mp3 = await synthesize(item["text"], voice=voice)
        pcm = mp3_bytes_to_pcm16(mp3, sample_rate)
        write_wav(OUT_DIR / filename, pcm, sample_rate)

        rows.append(
            {
                "filename": filename,
                "code_switch_density": item["density"],
                "ground_truth_transcript": item["text"],
                "expected_intent": item["intent"],
                "expected_tool_call": item["tool_call"] or "",
                "voice": voice,
            }
        )
        print(f"[{i + 1}/{len(UTTERANCES)}] {filename}")

    with open(LABELS_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    print(f"\nWrote {len(rows)} utterances to {OUT_DIR} and {LABELS_PATH}")


if __name__ == "__main__":
    asyncio.run(main())
