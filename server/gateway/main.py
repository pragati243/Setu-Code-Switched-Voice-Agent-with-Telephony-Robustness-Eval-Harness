import asyncio
import logging
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from server.agent.graph import run_agent
from server.asr.whisper_service import transcribe
from server.common.logging import close_pool, log_session_start, log_turn
from server.gateway.vad import TurnDetector
from server.tts.tts_service import synthesize

logger = logging.getLogger("setu.gateway")


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await close_pool()


app = FastAPI(title="Setu Voice Gateway", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class Session:
    def __init__(self):
        self.id = uuid.uuid4().hex
        self.turn_detector = TurnDetector()
        self.history: list[dict] = []
        self.active_task: asyncio.Task | None = None


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.websocket("/ws")
async def voice_ws(websocket: WebSocket) -> None:
    await websocket.accept()
    session = Session()
    # Stub: real consent capture (e.g. an IVR disclosure before the call connects) would set
    # this per-session instead of hardcoding True. See README "Production Considerations".
    await log_session_start(session.id, consent_given=True)
    try:
        while True:
            chunk = await websocket.receive_bytes()
            await _handle_audio_chunk(websocket, session, chunk)
    except WebSocketDisconnect:
        pass
    finally:
        if session.active_task and not session.active_task.done():
            session.active_task.cancel()


async def _handle_audio_chunk(websocket: WebSocket, session: Session, chunk: bytes) -> None:
    for kind, payload in session.turn_detector.process(chunk):
        if kind == "speech_start":
            await _barge_in(websocket, session)
        elif kind == "speech_end" and payload:
            session.active_task = asyncio.create_task(_handle_turn(websocket, session, payload))


async def _barge_in(websocket: WebSocket, session: Session) -> None:
    task = session.active_task
    if not task or task.done():
        return

    # Cancel and wait the old task out before sending anything new, so its
    # in-flight send_json/send_bytes calls can't interleave with ours on
    # the same WebSocket connection.
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass

    await websocket.send_json({"type": "cancel_playback"})


async def _handle_turn(websocket: WebSocket, session: Session, utterance_pcm: bytes) -> None:
    turn_t0 = time.perf_counter()
    latency_asr_ms = latency_agent_ms = latency_tts_ms = 0.0
    transcript = response_text = ""
    intent = risk_tier = None
    tool_result = None

    try:
        await websocket.send_json({"type": "state", "value": "transcribing"})
        t0 = time.perf_counter()
        transcription = await transcribe(utterance_pcm)
        latency_asr_ms = (time.perf_counter() - t0) * 1000
        transcript = transcription.text
        if not transcript.strip():
            await websocket.send_json({"type": "state", "value": "listening"})
            return

        await websocket.send_json({"type": "transcript", "text": transcript})
        await websocket.send_json({"type": "state", "value": "thinking"})

        t0 = time.perf_counter()
        state = await run_agent(transcript)
        latency_agent_ms = (time.perf_counter() - t0) * 1000
        response_text = state.get("response", "")
        intent = state.get("intent")
        risk_tier = state.get("risk_tier")
        tool_result = state.get("tool_result")

        session.history.append(
            {
                "transcript": transcript,
                "response": response_text,
                "risk_tier": risk_tier,
                "tool_result": tool_result,
            }
        )

        await websocket.send_json({"type": "response_text", "text": response_text, "risk_tier": risk_tier})

        await websocket.send_json({"type": "state", "value": "speaking"})
        t0 = time.perf_counter()
        audio_bytes = await synthesize(response_text)
        latency_tts_ms = (time.perf_counter() - t0) * 1000

        await websocket.send_bytes(audio_bytes)
        await websocket.send_json({"type": "state", "value": "listening"})
    except asyncio.CancelledError:
        raise
    except Exception:
        logger.exception("turn handling failed")
        await websocket.send_json({"type": "error", "message": "turn_failed"})
        await websocket.send_json({"type": "state", "value": "listening"})
    finally:
        if transcript:
            await log_turn(
                session_id=session.id,
                transcript=transcript,
                response=response_text,
                intent=intent,
                risk_tier=risk_tier,
                tool_result=tool_result,
                latency_asr_ms=latency_asr_ms,
                latency_agent_ms=latency_agent_ms,
                latency_tts_ms=latency_tts_ms,
                latency_total_ms=(time.perf_counter() - turn_t0) * 1000,
            )
