import re

_PHONE_RE = re.compile(r"(?:\+?91[-\s]?)?\b[6-9]\d{9}\b")
_AMOUNT_RE = re.compile(
    r"(?:₹|Rs\.?|INR)\s?\d+(?:,\d{2,3})*(?:\.\d+)?|\b\d+(?:,\d{2,3})*(?:\.\d+)?\s?(?:rupees?|rs\.?)\b",
    re.IGNORECASE,
)


def redact(text: str) -> str:
    text = _PHONE_RE.sub("[PHONE_REDACTED]", text)
    text = _AMOUNT_RE.sub("[AMOUNT_REDACTED]", text)
    return text
