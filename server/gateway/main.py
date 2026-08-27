import asyncio
import logging

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from server.agent.graph import run_agent
from server.asr.whisper_service import transcribe
from server.gateway.vad import TurnDetector
from server.tts.tts_service import synthesize

logger = logging.getLogger("setu.gateway")

app = FastAPI(title="Setu Voice Gateway")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class Session:
    def __init__(self):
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
    try:
        await websocket.send_json({"type": "state", "value": "transcribing"})
        transcription = await transcribe(utterance_pcm)
        if not transcription.text.strip():
            await websocket.send_json({"type": "state", "value": "listening"})
            return

        await websocket.send_json({"type": "transcript", "text": transcription.text})
        await websocket.send_json({"type": "state", "value": "thinking"})

        state = await run_agent(transcription.text)
        response_text = state.get("response", "")

        session.history.append(
            {
                "transcript": transcription.text,
                "response": response_text,
                "risk_tier": state.get("risk_tier"),
                "tool_result": state.get("tool_result"),
            }
        )

        await websocket.send_json(
            {"type": "response_text", "text": response_text, "risk_tier": state.get("risk_tier")}
        )

        await websocket.send_json({"type": "state", "value": "speaking"})
        audio_bytes = await synthesize(response_text)
        await websocket.send_bytes(audio_bytes)
        await websocket.send_json({"type": "state", "value": "listening"})
    except asyncio.CancelledError:
        raise
    except Exception:
        logger.exception("turn handling failed")
        await websocket.send_json({"type": "error", "message": "turn_failed"})
        await websocket.send_json({"type": "state", "value": "listening"})
