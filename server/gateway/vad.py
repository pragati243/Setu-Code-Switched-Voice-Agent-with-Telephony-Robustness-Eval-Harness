import webrtcvad

from server.common.config import get_settings


class TurnDetector:
    """Frame-level VAD with hangover logic; emits speech_start/speech_end over a raw PCM16 stream."""

    def __init__(
        self,
        sample_rate: int | None = None,
        frame_ms: int | None = None,
        aggressiveness: int | None = None,
        start_trigger_frames: int | None = None,
        end_silence_ms: int | None = None,
    ):
        settings = get_settings()
        self._sample_rate = sample_rate or settings.vad_sample_rate
        self._frame_ms = frame_ms or settings.vad_frame_ms
        self._frame_bytes = int(self._sample_rate * self._frame_ms / 1000) * 2
        self._start_trigger_frames = start_trigger_frames or settings.vad_start_trigger_frames
        self._end_silence_frames = max(
            1, (end_silence_ms or settings.vad_end_silence_ms) // self._frame_ms
        )

        self._vad = webrtcvad.Vad(aggressiveness or settings.vad_aggressiveness)
        self._buffer = bytearray()
        self._utterance = bytearray()
        self._speech_frames = 0
        self._silence_frames = 0
        self._in_speech = False

    def process(self, pcm_chunk: bytes) -> list[tuple[str, bytes | None]]:
        events: list[tuple[str, bytes | None]] = []
        self._buffer.extend(pcm_chunk)

        while len(self._buffer) >= self._frame_bytes:
            frame = bytes(self._buffer[: self._frame_bytes])
            del self._buffer[: self._frame_bytes]
            events.extend(self._process_frame(frame))

        return events

    def _process_frame(self, frame: bytes) -> list[tuple[str, bytes | None]]:
        events: list[tuple[str, bytes | None]] = []
        is_speech = self._vad.is_speech(frame, self._sample_rate)

        if is_speech:
            self._speech_frames += 1
            self._silence_frames = 0
        else:
            self._silence_frames += 1
            self._speech_frames = 0

        if not self._in_speech and self._speech_frames >= self._start_trigger_frames:
            self._in_speech = True
            self._utterance = bytearray()
            events.append(("speech_start", None))

        if self._in_speech:
            self._utterance.extend(frame)
            if self._silence_frames >= self._end_silence_frames:
                self._in_speech = False
                events.append(("speech_end", bytes(self._utterance)))
                self._utterance = bytearray()
                self._speech_frames = 0
                self._silence_frames = 0

        return events
