# Setu — Code-Switched Voice Agent (Phase 2: voice loop)

Browser mic in -> WebSocket -> VAD turn-taking -> ASR -> LangGraph agent -> TTS -> audio back out, with barge-in.

```
mic PCM --ws--> TurnDetector (webrtcvad) --speech_end--> faster-whisper --transcript-->
    agent graph (classify_intent -> risk_tier -> call_tool|respond_directly -> response) -->
    edge-tts --mp3--> ws --> <audio> playback
```

Speaking again while the agent is still responding cancels the in-flight turn (agent call + TTS) and
tells the client to stop playback immediately — implemented via `asyncio.Task` cancellation per turn,
not a UI-level mute.

## Layout

- `server/tools_api/` — mock business API (FastAPI + SQLite), unchanged from Phase 1
- `server/agent/` — LangGraph agent, now fully async (`AsyncAnthropic`, `httpx.AsyncClient`) so a turn
  can be cancelled mid-flight
- `server/asr/whisper_service.py` — `faster-whisper` wrapper; runs in a thread, takes raw PCM16, returns
  transcript + a log-prob-based confidence score
- `server/tts/tts_service.py` — `edge-tts` wrapper; returns synthesized MP3 bytes for one response
- `server/gateway/vad.py` — frame-level `webrtcvad` turn detector with start/end hangover logic
- `server/gateway/main.py` — the WebSocket gateway: per-connection session, turn orchestration, barge-in
- `client/index.html` — single-page client: `AudioWorklet` captures mic audio and resamples it to 16kHz
  PCM16 client-side (so it doesn't depend on the browser honoring `AudioContext({sampleRate})`), streams
  it as binary WS frames, plays back TTS audio, listens for `cancel_playback` on interrupt
- `scripts/run_pipeline.py` — Phase 1's text-only sanity script, still works standalone

## Run it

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

## Known limitations (acceptable for a Phase-2 demo, not production)

- ASR is per-utterance (VAD-delimited), not token-streaming — `faster-whisper` doesn't do partial
  hypotheses the way some other engines do.
- Cancelling a turn stops it from affecting the user (no stale audio, no stale reply) but can't forcibly
  kill in-flight work: a cancelled Claude call or Whisper inference may still finish in the background
  before its result is discarded.
- TTS playback is one full MP3 blob per response, not incrementally streamed — simpler, and still
  interruptible via `cancel_playback`, but adds the full synthesis time as latency before audio starts.
- Tested against Chrome/Edge; `AudioWorklet` should work in current Firefox too but hasn't been verified.

## Out of scope for Phase 2

The eval harness, Postgres logging, PII redaction, consent stub, and Docker Compose come in later
phases per the build spec.
