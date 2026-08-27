# Eval harness

The eval report is the deliverable this project is actually built to produce — see the repo root
README for how it fits into the rest of the system.

## Pipeline

```
eval/dataset/utterance_spec.py  (48 labeled Hinglish utterances, 3 densities x 4 intents)
        |  generate_dataset.py (edge-tts synthesis)
        v
eval/dataset/utterances/*.wav (clean, 16kHz) + labels.csv
        |  degrade.py (resample 8kHz -> 300-3400Hz bandpass -> G.711 mu-law round-trip via ffmpeg)
        v
eval/dataset/utterances_degraded/*.wav
        |  run_eval.py: both clean and degraded through faster-whisper -> agent graph
        v
eval/report/report.json (per-utterance detail) + report.md (aggregated table + interpretation)
```

Run it with `make dataset degrade eval` (or the equivalent `python eval/...` commands directly —
see the root Makefile). `make eval` alone re-runs scoring against whatever dataset/degraded audio
already exists on disk; regenerate those explicitly (`make dataset`, `make degrade`) when
`utterance_spec.py` changes, not on every eval run — TTS synthesis and codec degradation are the
slow, one-time-ish steps.

## About the dataset: synthesized, not self-recorded

The build spec calls for self-recorded utterances. This environment has no microphone or human
speaker available, so `generate_dataset.py` synthesizes the 48 labeled utterances via `edge-tts`
instead, rotating across 4 Hindi/English Indian voices for some acoustic variety.

What that means for the numbers: WER against synthesized TTS audio is a **best case** relative to
real speech — no disfluency, no accent variation beyond the 4 voices, no background noise, no
real telephony line noise on top of the simulated codec/bandpass degradation. The harness itself
(scoring, aggregation, report generation, the clean-vs-degraded comparison) is real and correct;
the input audio is a stand-in. Swapping in real recordings means re-running `generate_dataset.py`
with actual `.wav` files and a hand-labeled `labels.csv` instead — the rest of the pipeline is
unchanged.

## WER scoring: script normalization

`faster-whisper` transcribes Hindi speech in Devanagari script even when the ground truth is
romanized Hinglish (`"Mera appointment"` vs `"मेरा appointment"`), which turns word-level WER into
noise — every correctly-recognized Hindi word counts as a total miss purely because of script, not
content. `eval/text_normalize.py` transliterates Devanagari hypothesis text to Latin script with
`unidecode` before scoring (reference text is left untouched, since it's already Latin). This isn't
a perfect match to casual Hinglish spelling (`"rhte"` vs `"rehte"`, `"kyaa"` vs `"kya"`), so some
residual WER inflation from spelling-convention mismatches is expected and is a known, accepted
noise floor — but it replaces a near-100%-WER script-mismatch artifact with an honest, if imperfect,
word comparison. Skipping this step was the first version of this harness, and it made WER on
medium/high-density utterances almost meaningless; see the git history on `eval/run_eval.py` if you
want to see the before/after.

## Observed in this run

WER did not increase under simulated telephony degradation at any density level in the numbers
currently in `report.md`. Digging into `report.json`, the cause is `faster-whisper` occasionally
hallucinating (long repetitive, semantically-unrelated output) on **clean** 16kHz clips — e.g.
`037_low_general_query.wav` clean transcript is a repeating string of unrelated Hindi syllables
(WER 5.14), while the *degraded* version of the same clip transcribes as "Can you tell me you're
working hard?" (WER 0.43, close to the real "What is your working hours?"). This is a known Whisper
failure mode, not a property of this harness or evidence that degraded audio is actually easier —
the small sample (16 clips per density x condition cell) means a couple of hallucinating clips can
swing a cell's mean WER substantially. Two ways to firm this up: run on a larger corpus so outliers
average out, or add outlier/hallucination detection (e.g. flag excessive repeated n-grams) — left
out here as it wasn't decided to be worth the complexity for a 48-utterance demo corpus.

## Task-completion scoring

For each utterance the agent graph is run on the ASR transcript, and success is defined as:

- **check_appointment_status / reschedule_appointment**: predicted intent matches, and the tool
  call actually succeeded (no `error` key in the tool result)
- **cancel_appointment**: predicted intent matches *and* it was routed to the risk-tier escalation
  stub (`risk_tier == "high"`) rather than actually executing anything
- **general_query**: predicted intent matches

This needs a live `ANTHROPIC_API_KEY` — WER is computed from ASR alone and is always real, but
task-completion and full-pipeline latency are only populated for rows where the agent call
succeeded. If the key is missing, `report.md` says so explicitly in a Notes section rather than
reporting 0% or leaving the column blank.
