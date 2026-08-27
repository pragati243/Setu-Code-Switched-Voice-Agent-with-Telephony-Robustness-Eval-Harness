import edge_tts

from server.common.config import get_settings


async def synthesize(text: str, voice: str | None = None) -> bytes:
    communicate = edge_tts.Communicate(text, voice=voice or get_settings().tts_voice)
    audio = bytearray()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            audio.extend(chunk["data"])
    return bytes(audio)
