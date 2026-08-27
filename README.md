# Setu — Code-Switched Voice Agent (Phase 1: text-only pipeline)

Phase 1 proves the agent logic end to end with text input, before audio is added:

```
transcript -> classify_intent (Claude, forced tool-use) -> risk_tier -> call_tool | respond_directly -> response
```

High-risk intents (e.g. cancellation) short-circuit to a stubbed human-escalation message instead of acting.

## Layout

- `server/tools_api/` — mock business API (FastAPI + SQLite): `GET /appointments/{id}`, `POST /appointments/{id}/reschedule`
- `server/agent/graph.py` — LangGraph state graph and node logic
- `server/agent/risk_tiering.py` — intent -> risk tier mapping
- `server/agent/tools.py` — HTTP client the agent uses to call the mock business API
- `scripts/run_pipeline.py` — sanity-check runner: starts `tools_api`, pushes sample Hinglish utterances through the graph, prints intent/risk/tool result/response

## Run it

```
python -m venv .venv
.venv/Scripts/activate
pip install -r requirements.txt
cp .env.example .env   # fill in ANTHROPIC_API_KEY
python scripts/run_pipeline.py
```

## Out of scope for Phase 1

Audio (ASR/TTS), the WebSocket gateway, VAD/barge-in, the eval harness, Postgres logging, and Docker Compose all come in later phases per the build spec.
