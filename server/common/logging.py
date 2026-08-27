import json
import logging

import asyncpg

from server.common.config import get_settings
from server.common.redaction import redact

logger = logging.getLogger("setu.audit")

_pool: asyncpg.Pool | None = None

_SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    started_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    consent_given BOOLEAN NOT NULL
);

CREATE TABLE IF NOT EXISTS turns (
    id BIGSERIAL PRIMARY KEY,
    session_id TEXT NOT NULL REFERENCES sessions(id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    transcript TEXT,
    response TEXT,
    intent TEXT,
    risk_tier TEXT,
    tool_result JSONB,
    latency_asr_ms DOUBLE PRECISION,
    latency_agent_ms DOUBLE PRECISION,
    latency_tts_ms DOUBLE PRECISION,
    latency_total_ms DOUBLE PRECISION
);
"""


async def get_pool() -> asyncpg.Pool | None:
    """Best-effort: audit logging must never take the live pipeline down with it."""
    global _pool
    if _pool is not None:
        return _pool
    try:
        _pool = await asyncpg.create_pool(get_settings().postgres_dsn, min_size=1, max_size=5)
        await _pool.execute(_SCHEMA)
    except Exception:
        logger.exception("could not connect to Postgres; audit logging disabled for this run")
        _pool = None
    return _pool


async def close_pool() -> None:
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None


async def log_session_start(session_id: str, consent_given: bool) -> None:
    pool = await get_pool()
    if pool is None:
        return
    try:
        await pool.execute(
            "INSERT INTO sessions (id, consent_given) VALUES ($1, $2) ON CONFLICT (id) DO NOTHING",
            session_id,
            consent_given,
        )
    except Exception:
        logger.exception("failed to log session start")


async def log_turn(
    session_id: str,
    transcript: str,
    response: str,
    intent: str | None,
    risk_tier: str | None,
    tool_result: dict | None,
    latency_asr_ms: float,
    latency_agent_ms: float,
    latency_tts_ms: float,
    latency_total_ms: float,
) -> None:
    pool = await get_pool()
    if pool is None:
        return
    try:
        await pool.execute(
            """
            INSERT INTO turns (
                session_id, transcript, response, intent, risk_tier, tool_result,
                latency_asr_ms, latency_agent_ms, latency_tts_ms, latency_total_ms
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
            """,
            session_id,
            redact(transcript),
            redact(response),
            intent,
            risk_tier,
            json.dumps(tool_result) if tool_result is not None else None,
            latency_asr_ms,
            latency_agent_ms,
            latency_tts_ms,
            latency_total_ms,
        )
    except Exception:
        logger.exception("failed to log turn")
