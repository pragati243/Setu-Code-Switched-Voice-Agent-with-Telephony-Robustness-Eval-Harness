import asyncio
import csv
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import jiwer

from eval.audio_io import read_wav
from eval.score import aggregate, render_report_md
from eval.text_normalize import romanize_for_scoring
from server.agent.graph import run_agent
from server.asr.whisper_service import transcribe

DATASET_DIR = Path(__file__).resolve().parent / "dataset"
CLEAN_DIR = DATASET_DIR / "utterances"
DEGRADED_DIR = DATASET_DIR / "utterances_degraded"
LABELS_PATH = DATASET_DIR / "labels.csv"
REPORT_DIR = Path(__file__).resolve().parent / "report"


def _load_labels() -> list[dict]:
    with open(LABELS_PATH, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _wer(reference: str, hypothesis: str) -> float:
    if not hypothesis.strip():
        return 1.0
    return jiwer.wer(
        reference,
        romanize_for_scoring(hypothesis),
        reference_transform=jiwer.wer_standardize,
        hypothesis_transform=jiwer.wer_standardize,
    )


def _task_success(expected_intent: str, expected_tool_call: str, state: dict) -> bool:
    if state.get("intent") != expected_intent:
        return False
    if expected_tool_call:
        tool_result = state.get("tool_result")
        return bool(tool_result) and "error" not in tool_result
    if expected_intent == "cancel_appointment":
        return state.get("risk_tier") == "high"
    return True


async def _evaluate_condition(row: dict, wav_path: Path, condition: str) -> dict:
    pcm, sample_rate = read_wav(wav_path)

    t0 = time.perf_counter()
    transcription = await transcribe(pcm, sample_rate)
    asr_latency = time.perf_counter() - t0

    record = {
        "filename": row["filename"],
        "density": row["code_switch_density"],
        "condition": condition,
        "transcript": transcription.text,
        "wer": _wer(row["ground_truth_transcript"], transcription.text),
        "task_success": None,
        "intent": None,
        "latency_ms": asr_latency * 1000,
        "error": None,
    }

    try:
        t1 = time.perf_counter()
        state = await run_agent(transcription.text)
        agent_latency = time.perf_counter() - t1

        record["task_success"] = _task_success(row["expected_intent"], row["expected_tool_call"], state)
        record["intent"] = state.get("intent")
        record["latency_ms"] = (asr_latency + agent_latency) * 1000
    except Exception as exc:
        record["error"] = str(exc)

    return record


async def main() -> None:
    rows = _load_labels()
    records = []

    for i, row in enumerate(rows, start=1):
        clean = await _evaluate_condition(row, CLEAN_DIR / row["filename"], "clean")
        degraded = await _evaluate_condition(row, DEGRADED_DIR / row["filename"], "degraded")
        records.append(clean)
        records.append(degraded)
        print(
            f"[{i}/{len(rows)}] {row['filename']}: "
            f"clean wer={clean['wer']:.2f} degraded wer={degraded['wer']:.2f}"
        )

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    summary = aggregate(records)
    errored = [r for r in records if r["error"]]

    report_json = {
        "n_utterances": len(rows),
        "n_results": len(records),
        "n_errored": len(errored),
        "summary": summary,
        "records": records,
    }
    (REPORT_DIR / "report.json").write_text(json.dumps(report_json, indent=2), encoding="utf-8")

    report_md = render_report_md(summary)
    if errored:
        report_md += (
            f"\n\n## Notes\n\n{len(errored)}/{len(records)} agent calls errored "
            f"(first error: `{errored[0]['error']}`). WER above is real ASR output regardless; "
            "task-completion and full-pipeline latency for those rows are excluded, not zeroed."
        )
    (REPORT_DIR / "report.md").write_text(report_md, encoding="utf-8")

    print(f"\nWrote {REPORT_DIR / 'report.json'} and {REPORT_DIR / 'report.md'}")
    if errored:
        print(f"{len(errored)}/{len(records)} agent calls errored — see report.md Notes section.")


if __name__ == "__main__":
    asyncio.run(main())
