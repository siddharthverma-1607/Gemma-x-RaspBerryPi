from typing import Any, TypedDict

from langgraph.graph import END, StateGraph

from app.config import Settings
from app.services.wiz_config import load_wiz_config
from app.services.wiz_parser import parse_wiz_light_request
from app.tools.registry import ToolRegistry


class WizAgentState(TypedDict):
    input_text: str
    category: str | None
    extracted: dict[str, Any]
    selected_tool: str | None
    tool_result: dict[str, Any] | None
    action: str | None
    confidence: float
    errors: list[str]
    trace: list[str]
    final_response: dict[str, Any] | None


def add_trace(state: WizAgentState, step: str) -> None:
    state.setdefault("trace", []).append(step)


def build_wiz_graph(settings: Settings):
    registry = ToolRegistry.from_manifest("app/tools/manifest.yaml")

    def receive_input(state: WizAgentState) -> WizAgentState:
        state["input_text"] = state["input_text"].strip()
        add_trace(state, "node=receive_input")
        add_trace(state, "edge=receive_input->classify_light_request")
        return state

    def classify_light_request(state: WizAgentState) -> WizAgentState:
        try:
            config = load_wiz_config(settings.wiz_config_path)
            extracted = parse_wiz_light_request(
                state["input_text"], config, settings.wiz_default_room
            )
        except Exception as exc:
            state["errors"].append(str(exc))
            extracted = {
                "category": "wiz_light",
                "action": "error",
                "needs_clarification": [],
                "confidence": 0.0,
            }

        state["category"] = extracted.get("category", "other")
        state["action"] = extracted.get("action")
        state["confidence"] = float(extracted.get("confidence", 0.0) or 0.0)
        state["extracted"] = extracted
        add_trace(
            state,
            f"node=classify_light_request category={state['category']} action={state['action']}",
        )
        add_trace(state, "edge=classify_light_request->select_tool")
        return state

    def select_tool(state: WizAgentState) -> WizAgentState:
        if state["category"] != "wiz_light" or state["action"] in {
            "needs_clarification",
            "error",
        }:
            add_trace(state, f"node=select_tool skipped action={state['action']}")
            add_trace(state, "edge=select_tool->execute_tool")
            return state
        state["selected_tool"] = "wiz_light_controller"
        add_trace(state, "node=select_tool tool=wiz_light_controller")
        add_trace(state, "edge=select_tool->execute_tool")
        return state

    def execute_tool(state: WizAgentState) -> WizAgentState:
        if not state["selected_tool"]:
            state["tool_result"] = {}
            add_trace(state, "node=execute_tool skipped=no_tool")
            add_trace(state, "edge=execute_tool->finalize_response")
            return state

        payload = {
            "room": state["extracted"].get("room"),
            "command": state["extracted"].get("action"),
            "color": state["extracted"].get("color"),
            "brightness": state["extracted"].get("brightness"),
        }
        tool = registry.get(state["selected_tool"])
        state["tool_result"] = tool.run(payload)
        state["action"] = state["tool_result"].get("action", state["action"])
        add_trace(state, f"node=execute_tool action={state['action']}")
        add_trace(state, "edge=execute_tool->finalize_response")
        return state

    def finalize_response(state: WizAgentState) -> WizAgentState:
        action = state["action"] or "ignored"
        room = state["extracted"].get("room")
        if state["errors"]:
            action = "error"
            message = state["errors"][0]
        elif action == "needs_clarification":
            missing = ", ".join(state["extracted"].get("needs_clarification", []))
            message = f"WiZ light request needs clarification: {missing}."
        elif action == "controlled":
            message = f"Controlled WiZ light for {room}."
        elif state["category"] != "wiz_light":
            action = "ignored"
            message = "Conversation was not classified as a WiZ light request."
        else:
            message = "Processed WiZ light request."

        state["final_response"] = {
            "category": state["category"] or "other",
            "action": action,
            "room": room,
            "extracted": state["extracted"],
            "tool_result": state["tool_result"] or {},
            "confidence": state["confidence"],
            "message": message,
        }
        add_trace(state, f"node=finalize_response response_action={action}")
        add_trace(state, "edge=finalize_response->END")
        return state

    graph = StateGraph(WizAgentState)
    graph.add_node("receive_input", receive_input)
    graph.add_node("classify_light_request", classify_light_request)
    graph.add_node("select_tool", select_tool)
    graph.add_node("execute_tool", execute_tool)
    graph.add_node("finalize_response", finalize_response)

    graph.set_entry_point("receive_input")
    graph.add_edge("receive_input", "classify_light_request")
    graph.add_edge("classify_light_request", "select_tool")
    graph.add_edge("select_tool", "execute_tool")
    graph.add_edge("execute_tool", "finalize_response")
    graph.add_edge("finalize_response", END)
    return graph.compile()
