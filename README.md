# Setu — Code-Switched Voice Agent (Phase 3: eval harness)

Browser mic in -> WebSocket -> VAD turn-taking -> ASR -> LangGraph agent -> TTS -> audio back out,
with barge-in — plus a standalone eval harness that measures how much accuracy degrades under
simulated PSTN telephony conditions versus clean audio, segmented by Hindi-English code-switch
density. **The eval report (`eval/report/report.md`) is the actual deliverable of this project**;
the voice demo exists to prove the pipeline the report measures is real.

```
mic PCM --ws--> TurnDetector (webrtcvad) --speech_end--> faster-whisper --transcript-->
    agent graph (classify_intent -> risk_tier -> call_tool|respond_directly -> response) -->
    edge-tts --mp3--> ws --> <audio> playback
```

Speaking again while the agent is still responding cancels the in-flight turn (agent call + TTS)
and tells the client to stop playback immediately — implemented via `asyncio.Task` cancellation per
turn, not a UI-level mute.

## Layout

- `server/tools_api/` — mock business API (FastAPI + SQLite)
- `server/agent/` — LangGraph agent (`AsyncAnthropic`, `httpx.AsyncClient` — fully async so a turn is
  cancellable mid-flight)
- `server/asr/whisper_service.py` — `faster-whisper` wrapper, runs in a thread
- `server/tts/tts_service.py` — `edge-tts` wrapper
- `server/gateway/` — WebSocket gateway: VAD-based turn-taking, session state, barge-in
- `client/index.html` — single-page client: `AudioWorklet` captures + resamples mic audio to 16kHz
  PCM16 client-side, streams over WS, plays back TTS audio, stops on `cancel_playback`
- `eval/` — the eval harness; see `eval/README.md` for the full pipeline and methodology notes
- `scripts/run_pipeline.py` — Phase 1's text-only sanity script, still works standalone

## Run the voice demo

```
python -m venv .venv         # Python 3.11 or 3.12 — ctranslate2 (faster-whisper's dep) has no
.venv/Scripts/activate       # Python 3.13 wheels on Windows yet
pip install -r requirements.txt
cp .env.example .env         # fill in ANTHROPIC_API_KEY

# terminal 1
python -m uvicorn server.tools_api.main:app --port 8001
# terminal 2
python -m uvicorn server.gateway.main:app --port 8000
# open client/index.html in Chrome or Edge, click Start, allow mic access
```

First run downloads the `faster-whisper` model weights (`WHISPER_MODEL_SIZE`, default `small`) from
Hugging Face — needs internet the first time, cached after that.

## Run the eval

```
make dataset   # synthesize the 48-utterance labeled corpus via edge-tts (one-time, ~2 min)
make degrade   # simulate PSTN audio: 8kHz + 300-3400Hz bandpass + G.711 mu-law (one-time, ~1 min)
make eval      # ASR + agent over both conditions, writes eval/report/report.{md,json} (~10 min on CPU)
```

`ANTHROPIC_API_KEY` is required for the agent step (task-completion + full-pipeline latency); WER is
computed from ASR alone and doesn't need it. Without a key, `report.md` states that plainly in a
Notes section instead of reporting fabricated numbers.

### Current results (`eval/report/report.md`, 48 utterances, `ANTHROPIC_API_KEY` not set)

| Density | Condition | WER | Task Completion |
|---|---|---|---|
| low  | clean    | 80.8%  | N/A (needs API key) |
| low  | degraded | 39.6%  | N/A |
| med  | clean    | 84.0%  | N/A |
| med  | degraded | 77.7%  | N/A |
| high | clean    | 112.5% | N/A |
| high | degraded | 91.4%  | N/A |

Full table, per-utterance detail, and interpretation in `eval/report/report.md` / `report.json`.
Two things worth knowing before reading numbers into the table above:

1. **The dataset is synthesized (`edge-tts`), not self-recorded** — no microphone was available in
   this environment. WER against synthesized speech is a best case vs. real speech. See
   `eval/README.md`.
2. **Degraded WER is currently lower than clean WER at every density**, which looks backwards for a
   "telephony robustness" eval. Root cause: `faster-whisper` occasionally hallucinates on a handful
   of clean 16kHz clips (long repetitive garbage output), which the small sample size (16 clips per
   cell) doesn't average out. Full breakdown, including the specific offending clips, in
   `eval/README.md`. This is a real finding about the harness's current statistical power, not a
   claim that telephony audio is actually easier to transcribe.
3. **Task-completion is entirely N/A** — needs `ANTHROPIC_API_KEY`, which isn't set in this
   environment. Re-run `make eval` with a key in `.env` to populate it.

## Known limitations (acceptable for a Phase-1-3 demo, not production)

- ASR is per-utterance (VAD-delimited), not token-streaming.
- Cancelling a turn stops it from affecting the user but can't forcibly kill in-flight work (a
  cancelled Claude/Whisper call may still finish in the background before its result is discarded).
- TTS playback is one full MP3 blob per response, not incrementally streamed.
- Tested against Chrome/Edge; `AudioWorklet` should work in current Firefox too but hasn't been
  verified.
- Eval corpus is synthesized speech, 48 utterances, 16 per density x condition cell — see
  `eval/README.md` for what that does and doesn't tell you.

## Out of scope for Phase 1-3

Postgres logging, PII redaction, the consent stub, risk-tier wiring beyond the basic 3-tier
classification already in the agent graph, and Docker Compose come in later phases per the build
spec.
