import httpx

from server.common.config import get_settings

TOOL_INTENTS = {"check_appointment_status", "reschedule_appointment"}


def _client() -> httpx.Client:
    return httpx.Client(base_url=get_settings().tools_api_url, timeout=10.0)


def check_appointment_status(appointment_id: str) -> dict:
    with _client() as client:
        resp = client.get(f"/appointments/{appointment_id}")
    if resp.status_code == 404:
        return {"error": "appointment_not_found", "appointment_id": appointment_id}
    resp.raise_for_status()
    return resp.json()


def reschedule_appointment(appointment_id: str, new_date: str, new_time: str | None = None) -> dict:
    with _client() as client:
        resp = client.post(
            f"/appointments/{appointment_id}/reschedule",
            json={"new_date": new_date, "new_time": new_time},
        )
    if resp.status_code == 404:
        return {"error": "appointment_not_found", "appointment_id": appointment_id}
    resp.raise_for_status()
    return resp.json()


def call_tool(intent: str, args: dict) -> dict:
    appointment_id = args.get("appointment_id")
    if not appointment_id:
        return {"error": "missing_appointment_id"}

    if intent == "check_appointment_status":
        return check_appointment_status(appointment_id)

    if intent == "reschedule_appointment":
        new_date = args.get("new_date")
        if not new_date:
            return {"error": "missing_new_date"}
        return reschedule_appointment(appointment_id, new_date, args.get("new_time"))

    raise ValueError(f"no tool wired for intent: {intent}")
