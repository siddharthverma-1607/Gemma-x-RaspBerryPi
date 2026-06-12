import re

from langgraph.graph import END, StateGraph

from app.agent.extraction import build_llm, extract_interview
from app.agent.prompts import SYSTEM_PROMPT
from app.agent.state import AgentState
from app.config import Settings
from app.services.wiz_status import maybe_set_sheet_status_light
from app.tools.registry import ToolRegistry


def looks_like_interview_update(text: str) -> bool:
    lower = text.lower()
    keyword_hit = any(
        phrase in lower
        for phrase in (
            "hr",
            "interview",
            "technical round",
            "round",
            "recruiter",
            "next round",
            "screening",
            "cultural fit",
            "cultural fitment",
            "cto",
        )
    )
    progress_hit = re.search(r"\b(cleared|completed|done|passed|scheduled|confirmed)\b", lower)
    return keyword_hit and bool(progress_hit)


def add_trace(state: AgentState, step: str) -> None:
    state.setdefault("trace", []).append(step)


def build_graph(settings: Settings):
    llm = build_llm(settings)
    registry = ToolRegistry.from_manifest("app/tools/manifest.yaml")

    def receive_input(state: AgentState) -> AgentState:
        state["input_text"] = state["input_text"].strip()
        add_trace(state, "node=receive_input")
        add_trace(state, "edge=receive_input->classify_conversation")
        return state

    def classify_conversation(state: AgentState) -> AgentState:
        result = llm.generate_json(SYSTEM_PROMPT, state["input_text"])
        state["category"] = result.get("category", "other")
        state["confidence"] = float(result.get("confidence", 0.0) or 0.0)
        if state["category"] != "interview" and looks_like_interview_update(state["input_text"]):
            state["category"] = "interview"
            state["confidence"] = max(state["confidence"], 0.65)
            add_trace(state, "classifier_guard=interview")
        add_trace(
            state,
            f"node=classify_conversation category={state['category']} confidence={state['confidence']}",
        )
        add_trace(state, "edge=classify_conversation->extract_interview_fields")
        return state

    def extract_interview_fields(state: AgentState) -> AgentState:
        if state["category"] != "interview":
            add_trace(state, "node=extract_interview_fields skipped=non_interview")
            add_trace(state, "edge=extract_interview_fields->decide_action")
            return state
        extraction = extract_interview(state["input_text"], state["timezone"], llm)
        state["extracted"] = extraction.model_dump()
        state["category"] = extraction.category
        state["confidence"] = extraction.confidence
        add_trace(
            state,
            f"node=extract_interview_fields company={state['extracted'].get('company')}",
        )
        add_trace(state, "edge=extract_interview_fields->decide_action")
        return state

    def decide_action(state: AgentState) -> AgentState:
        if state["category"] != "interview":
            state["action"] = "ignored"
            add_trace(state, "node=decide_action action=ignored")
            add_trace(state, "edge=decide_action->select_tool")
            return state
        missing_company = not state["extracted"].get("company")
        if missing_company and not settings.allow_partial_updates:
            state["action"] = "needs_clarification"
            add_trace(state, "node=decide_action action=needs_clarification")
            add_trace(state, "edge=decide_action->select_tool")
            return state
        state["action"] = "updated"
        add_trace(state, "node=decide_action action=updated")
        add_trace(state, "edge=decide_action->select_tool")
        return state

    def select_tool(state: AgentState) -> AgentState:
        if state["action"] in {"ignored", "needs_clarification"}:
            add_trace(state, f"node=select_tool skipped action={state['action']}")
            add_trace(state, "edge=select_tool->execute_tool")
            return state
        sheet_tools = {
            "mock": "mock_sheets_interview_tracker",
            "google": "google_sheets_interview_tracker",
            "appscript": "appscript_sheets_interview_tracker",
        }
        mode = settings.sheets_mode.lower()
        try:
            state["selected_tool"] = sheet_tools[mode]
        except KeyError as exc:
            raise ValueError(f"Unsupported SHEETS_MODE: {settings.sheets_mode}") from exc
        add_trace(state, f"node=select_tool tool={state['selected_tool']}")
        add_trace(state, "edge=select_tool->execute_tool")
        return state

    def execute_tool(state: AgentState) -> AgentState:
        if not state["selected_tool"]:
            state["tool_result"] = {}
            add_trace(state, "node=execute_tool skipped=no_tool")
            add_trace(state, "edge=execute_tool->finalize_response")
            return state
        tool = registry.get(state["selected_tool"])
        state["tool_result"] = tool.run(state["extracted"])
        state["action"] = state["tool_result"].get("action", state["action"])
        add_trace(
            state,
            f"node=execute_tool tool={state['selected_tool']} action={state['action']}",
        )
        add_trace(state, "edge=execute_tool->finalize_response")
        return state

    def finalize_response(state: AgentState) -> AgentState:
        company = state["extracted"].get("company")
        action = state["action"] or "ignored"
        if action == "needs_clarification":
            message = "Interview update needs a company name before the sheet can be updated."
        elif action == "ignored":
            message = "Conversation was not classified as an interview update."
        elif action == "created":
            message = f"Created interview tracker row for {company}."
        elif action == "updated":
            message = f"Updated interview tracker row for {company}."
        elif action == "error":
            reason = (state["tool_result"] or {}).get("reason", "Sheet update failed.")
            message = f"Interview update was extracted, but the sheet update failed: {reason}"
        else:
            message = "Processed interview update."
        status_light_result = maybe_set_sheet_status_light(settings, action)
        if status_light_result is not None:
            state["status_light_result"] = status_light_result
            add_trace(
                state,
                f"status_light action={status_light_result.get('action')}",
            )
        state["final_response"] = {
            "category": state["category"] or "other",
            "action": action,
            "company": company,
            "extracted": state["extracted"],
            "sheet_result": state["tool_result"] or {},
            "status_light_result": state.get("status_light_result"),
            "confidence": state["confidence"],
            "message": message,
        }
        add_trace(
            state,
            f"node=finalize_response response_action={action} response_message={message}",
        )
        add_trace(state, "edge=finalize_response->END")
        return state

    graph = StateGraph(AgentState)
    graph.add_node("receive_input", receive_input)
    graph.add_node("classify_conversation", classify_conversation)
    graph.add_node("extract_interview_fields", extract_interview_fields)
    graph.add_node("decide_action", decide_action)
    graph.add_node("select_tool", select_tool)
    graph.add_node("execute_tool", execute_tool)
    graph.add_node("finalize_response", finalize_response)

    graph.set_entry_point("receive_input")
    graph.add_edge("receive_input", "classify_conversation")
    graph.add_edge("classify_conversation", "extract_interview_fields")
    graph.add_edge("extract_interview_fields", "decide_action")
    graph.add_edge("decide_action", "select_tool")
    graph.add_edge("select_tool", "execute_tool")
    graph.add_edge("execute_tool", "finalize_response")
    graph.add_edge("finalize_response", END)
    return graph.compile()
