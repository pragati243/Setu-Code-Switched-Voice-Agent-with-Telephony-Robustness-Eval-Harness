from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from server.tools_api.db import get_connection, init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Setu Mock Business API", lifespan=lifespan)


class RescheduleRequest(BaseModel):
    new_date: str
    new_time: str | None = None


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/appointments/{appointment_id}")
def get_appointment(appointment_id: int) -> dict:
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM appointments WHERE id = ?", (appointment_id,)
        ).fetchone()
    finally:
        conn.close()

    if row is None:
        raise HTTPException(status_code=404, detail="appointment_not_found")
    return dict(row)


@app.post("/appointments/{appointment_id}/reschedule")
def reschedule_appointment(appointment_id: int, body: RescheduleRequest) -> dict:
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM appointments WHERE id = ?", (appointment_id,)
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="appointment_not_found")

        new_time = body.new_time or row["time"]
        conn.execute(
            "UPDATE appointments SET date = ?, time = ? WHERE id = ?",
            (body.new_date, new_time, appointment_id),
        )
        conn.commit()

        updated = conn.execute(
            "SELECT * FROM appointments WHERE id = ?", (appointment_id,)
        ).fetchone()
    finally:
        conn.close()

    return dict(updated)
