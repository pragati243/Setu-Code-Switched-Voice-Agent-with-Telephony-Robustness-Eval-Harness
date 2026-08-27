# Setu — Code-Switched Voice Agent with Telephony-Robustness Eval Harness

A browser-based voice agent that understands Hindi-English code-switched speech (Hinglish), calls a
real backend tool, and responds with voice — plus a standalone eval harness measuring how much
accuracy degrades under simulated PSTN telephony conditions versus clean audio, segmented by
code-switch density.

**The eval report (`eval/report/report.md`) is the actual deliverable.** The voice demo exists to
prove the pipeline the report measures is real, not the other way around.

## Architecture

```
Browser (mic in, audio out)
   |  WebSocket (raw PCM16, resampled to 16kHz client-side via AudioWorklet)
   v
Voice Gateway (FastAPI + WebSocket)
   - webrtcvad turn-taking, asyncio.Task-cancellation barge-in
   - per-connection session state
   |
   |--> ASR (faster-whisper, thread pool)          --> transcript -->
   |--> Agent (LangGraph + AsyncAnthropic)
   |       |-- classify_intent -> risk_tier -> call_tool | respond_directly -> response
   |       |-- risk_tier == high  -->  stubbed human-escalation message, no tool call
   |       `-- tool call --> Mock Business API (FastAPI + SQLite)
   `--> TTS (edge-tts) --> mp3 bytes --> ws --> <audio> playback

All three live services log to:
Postgres (sessions: consent stub; turns: redacted transcript/response, intent,
          risk tier, tool result, latency per stage — all best-effort, fail-open)

Separate, standalone module (not part of the live pipeline):
Eval Harness — eval/dataset (labeled Hinglish corpus) -> degrade.py (PSTN simulation)
             -> run_eval.py (ASR + agent, clean vs degraded) -> report.md / report.json
```

## Quickstart

```
cp .env.example .env    # fill in ANTHROPIC_API_KEY
docker compose up --build
# open client/index.html in Chrome or Edge, click Start, allow mic access
```

That's the whole setup — one `.env` edit, one command, one page load. `make dev` is an alias for
`docker compose up --build`. First turn is slow: `faster-whisper` downloads model weights
(`WHISPER_MODEL_SIZE`, default `small`) on first use, cached in a named volume after that.

Without Docker: `python -m venv .venv` (3.11 or 3.12 — `ctranslate2`, `faster-whisper`'s backend, has
no Python 3.13 wheels on Windows yet), `pip install -r requirements.txt`, run a local Postgres, then
`make tools-api` and `make gateway` in separate terminals.

## Layout

```
server/
  gateway/     WebSocket entrypoint — VAD turn-taking, session state, barge-in
  asr/         faster-whisper wrapper (runs in a thread pool)
  agent/       LangGraph state graph, risk tiering, mock-API tool client (all async)
  tts/         edge-tts wrapper
  tools_api/   mock business API — FastAPI + SQLite, seeded with sample appointments
  common/      config, Postgres audit logging, PII redaction
client/
  index.html   single-page client — AudioWorklet mic capture/resampling, WS, playback
eval/
  dataset/     labeled Hinglish utterances + generator (edge-tts synthesis)
  degrade.py   PSTN simulation: 8kHz resample -> bandpass -> G.711 mu-law round-trip
  run_eval.py  clean vs degraded through the real ASR + agent, per-utterance metrics
  score.py     aggregation + auto-generated interpretation
  report/      report.md (human-readable) + report.json (full detail)
scripts/
  run_pipeline.py   Phase 1's text-only sanity script (transcript -> agent -> tool -> response)
docker-compose.yml  postgres + tools_api + gateway, healthchecked
Dockerfile          shared image for tools_api and gateway (command differs per service)
```

## Eval results

48 synthesized Hinglish utterances (16 per code-switch density, across 4 intents), clean vs.
simulated-PSTN audio. Current numbers (`ANTHROPIC_API_KEY` not set in this environment — see below):

| Density | Condition | WER | Task Completion |
|---|---|---|---|
| low  | clean    | 80.8%  | N/A (needs API key) |
| low  | degraded | 39.6%  | N/A |
| med  | clean    | 84.0%  | N/A |
| med  | degraded | 77.7%  | N/A |
| high | clean    | 112.5% | N/A |
| high | degraded | 91.4%  | N/A |

Full table, per-utterance detail, and interpretation in `eval/report/report.md` / `report.json`. Read
these numbers with three caveats in mind, all documented in depth in `eval/README.md`:

1. **The dataset is synthesized (`edge-tts`), not self-recorded** — no microphone was available in
   this environment. WER against synthesized speech is a best case relative to real speech.
2. **Degraded WER is currently lower than clean WER at every density**, which looks backwards for a
   telephony-robustness eval. Root cause, confirmed by inspecting `report.json`: `faster-whisper`
   hallucinates (long repetitive, unrelated output) on a handful of clean 16kHz clips, and the small
   sample size (16 clips per cell) doesn't average that out. Not evidence that degraded audio is
   easier to transcribe — a statistical-power problem, not a robustness finding.
3. **Task-completion is entirely N/A** — the agent step needs a live `ANTHROPIC_API_KEY`, which
   isn't set here. WER is computed from ASR alone and is real regardless. Re-run `make eval` with a
   key in `.env` to populate task-completion and full-pipeline latency.

Also worth knowing: mid-project, WER on medium/high-density utterances was measured near 100%+ before
a fix — `faster-whisper` transcribes Hindi speech in Devanagari script while the ground truth is
romanized Hinglish, so a plain word comparison counted every correctly-recognized Hindi word as a
total miss. `eval/text_normalize.py` transliterates Devanagari hypotheses to Latin before scoring.
Full writeup in `eval/README.md` — it's the kind of methodology bug that silently invalidates an eval
if it isn't caught.

## Audit logging, redaction, consent, risk tiering

Every turn is logged to Postgres (`sessions`, `turns` — schema created automatically on first
connection): transcript, response, detected intent, risk tier, tool result, latency broken out by
ASR/agent/TTS/total. `redact()` strips phone numbers and currency amounts from transcript/response
*before* they're persisted — the live pipeline operates on raw text; only the audit copy is scrubbed.
Logging is best-effort: if Postgres is unreachable, the gateway logs a warning and keeps serving
conversations rather than failing them.

`consent_given` is logged per session but hardcoded `True` at connection time — the stub the build
spec calls for, not real consent capture (see Production Considerations).

Risk tiering (`server/agent/risk_tiering.py`, 3 tiers) routes cancellations to a stubbed
human-escalation message instead of executing anything; every tier decision is now persisted
alongside the turn that produced it.

## Known limitations (acceptable for this project's scope, not production)

- ASR is per-utterance (VAD-delimited), not token-streaming.
- Cancelling a turn stops it from affecting the user but can't forcibly kill in-flight work — a
  cancelled Claude/Whisper call may still finish in the background before its result is discarded.
- TTS playback is one full MP3 blob per response, not incrementally streamed.
- Tested against Chrome/Edge; `AudioWorklet` should work in current Firefox too but hasn't been
  verified.
- Eval corpus is synthesized speech, 48 utterances — see `eval/README.md`.
- PII redaction is two regexes (phone numbers, amounts) — real, working, deliberately not
  comprehensive (no names, addresses, emails).
- Single `requirements.txt` for both the live services and the eval harness — the Docker images
  carry `jiwer`/`scipy`/`Unidecode` they never import. Splitting into runtime vs. eval requirement
  files would shrink the image; not done here to match the build spec's stated file layout.

## Production considerations (explicitly out of scope here)

What a real deployment would need that this project deliberately doesn't build:

- **Real telephony** — SIP/Twilio/Exotel integration in place of browser mic input; this is the
  actual telephony path the eval harness's PSTN simulation is a proxy for.
- **Real consent capture** — an IVR disclosure the caller affirmatively accepts before the call
  connects, replacing the hardcoded `consent_given=True` stub.
- **Full DPDP-style compliance** — data retention/deletion policies, purpose limitation, breach
  notification workflows, a real data-processing agreement trail. The current audit log is a stub:
  real logging, two-regex redaction, no compliance workflow around it.
- **Multi-tenant auth, billing, user accounts** — this is a single-tenant local demo.
- **Comprehensive PII redaction** — names, addresses, emails, not just phone numbers and amounts;
  likely an NER-based approach rather than regexes at that point.
- **Streaming TTS playback** — chunked audio over MediaSource Extensions instead of one blob per
  response, to cut time-to-first-audio.
- **Horizontal scaling** — the gateway holds session state (VAD buffer, active task) in-process;
  production would need sticky sessions or externalized session state behind a load balancer.
- **A real eval corpus** — self-recorded, multi-speaker, real telephony-line audio in place of the
  synthesized stand-in, and enough utterances per cell that individual ASR hallucinations don't
  swing the aggregate (see "Eval results" above).

## Non-goals (from the build spec — not just deferred, intentionally excluded)

Languages beyond Hindi/English/Hinglish, and a polished UI beyond a functional single-page client.
