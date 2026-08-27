import statistics

DENSITY_ORDER = ["low", "med", "high"]
CONDITION_ORDER = ["clean", "degraded"]


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    k = (len(ordered) - 1) * (pct / 100)
    lo, hi = int(k), min(int(k) + 1, len(ordered) - 1)
    if lo == hi:
        return ordered[lo]
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (k - lo)


def aggregate(records: list[dict]) -> dict:
    groups: dict[tuple[str, str], list[dict]] = {}
    for r in records:
        groups.setdefault((r["density"], r["condition"]), []).append(r)

    summary = {}
    for (density, condition), recs in groups.items():
        wers = [r["wer"] for r in recs]
        latencies = [r["latency_ms"] for r in recs]
        successes = [r["task_success"] for r in recs if r["task_success"] is not None]
        summary[f"{density}:{condition}"] = {
            "density": density,
            "condition": condition,
            "n": len(recs),
            "n_scored_for_task": len(successes),
            "wer_mean": statistics.mean(wers),
            "task_completion_rate": (sum(successes) / len(successes)) if successes else None,
            "latency_p50_ms": _percentile(latencies, 50),
            "latency_p95_ms": _percentile(latencies, 95),
        }
    return summary


def render_report_md(summary: dict) -> str:
    lines = [
        "# Setu Eval Report",
        "",
        "Clean vs. simulated-PSTN (8kHz, 300-3400Hz bandpass, G.711 mu-law) audio, "
        "segmented by Hindi-English code-switch density.",
        "",
        "## Results",
        "",
        "| Density | Condition | N | WER | Task Completion | Latency p50 | Latency p95 |",
        "|---|---|---|---|---|---|---|",
    ]

    for density in DENSITY_ORDER:
        for condition in CONDITION_ORDER:
            s = summary.get(f"{density}:{condition}")
            if not s:
                continue
            task_completion = (
                f"{s['task_completion_rate'] * 100:.0f}%" if s["task_completion_rate"] is not None else "N/A"
            )
            lines.append(
                f"| {density} | {condition} | {s['n']} | {s['wer_mean'] * 100:.1f}% | "
                f"{task_completion} | {s['latency_p50_ms']:.0f}ms | "
                f"{s['latency_p95_ms']:.0f}ms |"
            )

    lines += ["", "## Interpretation", ""]
    lines.append(_interpretation(summary))

    return "\n".join(lines)


def _interpretation(summary: dict) -> str:
    deltas = []
    for density in DENSITY_ORDER:
        clean = summary.get(f"{density}:clean")
        degraded = summary.get(f"{density}:degraded")
        if clean and degraded:
            deltas.append((density, degraded["wer_mean"] - clean["wer_mean"]))

    sentences = []
    if deltas:
        deltas.sort(key=lambda x: -x[1])
        worst_density, worst_delta = deltas[0]
        if worst_delta > 0:
            sentences.append(
                f"Degradation is most severe at **{worst_density}** code-switch density, where WER "
                f"rises by {worst_delta * 100:.1f} points under simulated telephony audio versus clean."
            )
        else:
            sentences.append(
                "WER did not increase under simulated telephony degradation at any density level in "
                "this run — see eval/README.md for why clean-audio WER can still come out higher "
                "(short-utterance sensitivity, ASR hallucination on individual clips)."
            )

    worst_overall_key = max(summary, key=lambda k: summary[k]["wer_mean"])
    worst_overall = summary[worst_overall_key]
    worst_tc = (
        f"{worst_overall['task_completion_rate'] * 100:.0f}%"
        if worst_overall["task_completion_rate"] is not None
        else "N/A"
    )
    sentences.append(
        f"The single worst-performing condition is **{worst_overall['density']} density / "
        f"{worst_overall['condition']}** audio, at {worst_overall['wer_mean'] * 100:.1f}% WER and "
        f"{worst_tc} task completion."
    )

    clean_tcs = [summary[k]["task_completion_rate"] for k in summary if k.endswith(":clean")]
    degraded_tcs = [summary[k]["task_completion_rate"] for k in summary if k.endswith(":degraded")]
    clean_tcs = [v for v in clean_tcs if v is not None]
    degraded_tcs = [v for v in degraded_tcs if v is not None]
    if clean_tcs and degraded_tcs:
        sentences.append(
            f"Overall task completion drops from {statistics.mean(clean_tcs) * 100:.0f}% on clean "
            f"audio to {statistics.mean(degraded_tcs) * 100:.0f}% on degraded audio."
        )

    return " ".join(sentences)
