from typing import TypedDict

from anthropic import AsyncAnthropic
from langgraph.graph import END, StateGraph

from server.agent.risk_tiering import RiskTier, classify_risk
from server.agent.tools import TOOL_INTENTS, call_tool
from server.common.config import get_settings

_ROUTE_INTENT_TOOL = {
    "name": "route_intent",
    "description": (
        "Classify a caller's intent at an appointments desk and extract any "
        "parameters needed to act on it. The caller may speak in English, "
        "Hindi, or a Hindi-English code-switched mix."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "intent": {
                "type": "string",
                "enum": [
                    "check_appointment_status",
                    "reschedule_appointment",
                    "cancel_appointment",
                    "general_query",
                ],
            },
            "appointment_id": {
                "type": ["string", "null"],
                "description": "Numeric appointment id mentioned by the caller, if any.",
            },
            "new_date": {
                "type": ["string", "null"],
                "description": "Requested new date, in YYYY-MM-DD if inferable, else as stated.",
            },
            "new_time": {
                "type": ["string", "null"],
                "description": "Requested new time, if stated.",
            },
        },
        "required": ["intent"],
    },
}

_CLASSIFY_SYSTEM_PROMPT = (
    "You are the intent router for Setu, a voice agent at a clinic's appointment "
    "desk in India. Callers frequently code-switch between Hindi and English, and "
    "the transcript may mix Devanagari and Latin script since it comes from ASR. "
    "Call route_intent exactly once with the best-fit classification."
)

_RESPONSE_SYSTEM_PROMPT = (
    "You are Setu, a voice agent at a clinic's appointment desk. Reply in the "
    "same Hindi-English mix the caller used. Keep it to 1-2 short sentences "
    "suitable for text-to-speech: no markdown, no bullet points."
)

_ESCALATION_MESSAGE = (
    "Yeh request thodi sensitive hai, isliye main aapko humare human agent se "
    "connect kar rahi hoon."
)


class AgentState(TypedDict, total=False):
    transcript: str
    intent: str
    tool_args: dict
    risk_tier: str
    tool_result: dict
    response: str


def _client() -> AsyncAnthropic:
    return AsyncAnthropic(api_key=get_settings().anthropic_api_key)


async def classify_intent_node(state: AgentState) -> dict:
    message = await _client().messages.create(
        model=get_settings().anthropic_model,
        max_tokens=256,
        system=_CLASSIFY_SYSTEM_PROMPT,
        tools=[_ROUTE_INTENT_TOOL],
        tool_choice={"type": "tool", "name": "route_intent"},
        messages=[{"role": "user", "content": state["transcript"]}],
    )
    tool_use = next(b for b in message.content if b.type == "tool_use")
    tool_input = tool_use.input

    return {
        "intent": tool_input["intent"],
        "tool_args": {k: v for k, v in tool_input.items() if k != "intent" and v},
    }


def risk_tier_node(state: AgentState) -> dict:
    return {"risk_tier": classify_risk(state["intent"]).value}


async def call_tool_node(state: AgentState) -> dict:
    result = await call_tool(state["intent"], state.get("tool_args", {}))
    return {"tool_result": result}


async def generate_response_node(state: AgentState) -> dict:
    user_content = (
        f"Caller said: {state['transcript']}\n"
        f"Tool result (JSON): {state['tool_result']}\n"
        "Summarize this result for the caller."
    )
    message = await _client().messages.create(
        model=get_settings().anthropic_model,
        max_tokens=200,
        system=_RESPONSE_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_content}],
    )
    return {"response": message.content[0].text}


async def respond_directly_node(state: AgentState) -> dict:
    message = await _client().messages.create(
        model=get_settings().anthropic_model,
        max_tokens=200,
        system=_RESPONSE_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": state["transcript"]}],
    )
    return {"response": message.content[0].text}


async def escalate_node(state: AgentState) -> dict:
    return {"response": _ESCALATION_MESSAGE}


def _route_after_risk_tier(state: AgentState) -> str:
    if state["risk_tier"] == RiskTier.HIGH.value:
        return "escalate"
    if state["intent"] in TOOL_INTENTS:
        return "call_tool"
    return "respond_directly"


def build_graph():
    graph = StateGraph(AgentState)
    graph.add_node("classify_intent", classify_intent_node)
    graph.add_node("risk_tier", risk_tier_node)
    graph.add_node("call_tool", call_tool_node)
    graph.add_node("generate_response", generate_response_node)
    graph.add_node("respond_directly", respond_directly_node)
    graph.add_node("escalate", escalate_node)

    graph.set_entry_point("classify_intent")
    graph.add_edge("classify_intent", "risk_tier")
    graph.add_conditional_edges(
        "risk_tier",
        _route_after_risk_tier,
        {
            "call_tool": "call_tool",
            "respond_directly": "respond_directly",
            "escalate": "escalate",
        },
    )
    graph.add_edge("call_tool", "generate_response")
    graph.add_edge("generate_response", END)
    graph.add_edge("respond_directly", END)
    graph.add_edge("escalate", END)

    return graph.compile()


_GRAPH = None


async def run_agent(transcript: str) -> AgentState:
    global _GRAPH
    if _GRAPH is None:
        _GRAPH = build_graph()
    return await _GRAPH.ainvoke({"transcript": transcript})
