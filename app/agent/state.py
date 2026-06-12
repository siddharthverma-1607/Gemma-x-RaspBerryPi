from typing import Any, TypedDict


class AgentState(TypedDict):
    input_text: str
    source: str
    timezone: str
    category: str | None
    extracted: dict[str, Any]
    selected_tool: str | None
    tool_result: dict[str, Any] | None
    action: str | None
    confidence: float
    errors: list[str]
    trace: list[str]
    status_light_result: dict[str, Any] | None
    final_response: dict[str, Any] | None
