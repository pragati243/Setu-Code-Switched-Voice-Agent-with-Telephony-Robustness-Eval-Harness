from unidecode import unidecode

_DEVANAGARI_RANGE = range(0x0900, 0x097F + 1)


def has_devanagari(text: str) -> bool:
    return any(ord(ch) in _DEVANAGARI_RANGE for ch in text)


def romanize_for_scoring(text: str) -> str:
    """faster-whisper transcribes Hindi speech in Devanagari script; our ground-truth
    transcripts are romanized Hinglish. Comparing across scripts directly makes WER
    count every correctly-recognized Hindi word as a total miss. Transliterating with
    unidecode isn't a perfect phonetic match to casual romanization spelling, but it
    turns a script-mismatch artifact into an honest (if slightly noisy) word comparison.
    See eval/README.md."""
    return unidecode(text) if has_devanagari(text) else text
