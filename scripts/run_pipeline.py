import asyncio
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import httpx

from server.agent.graph import run_agent
from server.common.config import get_settings

SAMPLE_UTTERANCES = [
    "Mera appointment 1001 ka status kya hai?",
    "Can you reschedule my appointment 1002 to 2026-09-15, 2 baje?",
    "Mujhe apna appointment 1003 cancel karna hai.",
    "Aap log kya kya services provide karte ho?",
]


def _wait_for_health(url: str, timeout_s: float = 15.0) -> None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        try:
            if httpx.get(f"{url}/health", timeout=1.0).status_code == 200:
                return
        except httpx.HTTPError:
            pass
        time.sleep(0.3)
    raise RuntimeError(f"tools_api did not become healthy at {url} in time")


async def main() -> None:
    settings = get_settings()
    if not settings.anthropic_api_key:
        raise SystemExit("Set ANTHROPIC_API_KEY (see .env.example) before running the pipeline.")

    repo_root = Path(__file__).resolve().parents[1]
    tools_api = subprocess.Popen(
        [
            sys.executable, "-m", "uvicorn", "server.tools_api.main:app",
            "--host", settings.tools_api_host,
            "--port", str(settings.tools_api_port),
            "--log-level", "warning",
        ],
        cwd=repo_root,
    )

    try:
        _wait_for_health(settings.tools_api_url)

        for utterance in SAMPLE_UTTERANCES:
            state = await run_agent(utterance)
            print(f"\n> {utterance}")
            print(f"  intent:      {state.get('intent')}")
            print(f"  risk_tier:   {state.get('risk_tier')}")
            print(f"  tool_result: {state.get('tool_result')}")
            print(f"  response:    {state.get('response')}")
    finally:
        tools_api.terminate()
        tools_api.wait(timeout=5)


if __name__ == "__main__":
    asyncio.run(main())
