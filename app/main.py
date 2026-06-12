import logging

from fastapi import Depends, FastAPI

from app.agent.graph import build_graph
from app.agent.router import route_workflow
from app.agent.wiz_graph import build_wiz_graph
from app.config import Settings, get_settings
from app.schemas import AgentCommandRequest, AgentCommandResponse
from app.services.auth import require_bearer_token

logger = logging.getLogger("uvicorn.error")

app = FastAPI(title="pi-interview-agent", version="0.1.0")


@app.get("/health")
def health(settings: Settings = Depends(get_settings)) -> dict[str, str]:
    return {
        "status": "ok",
        "model_mode": settings.model_mode,
        "sheets_mode": settings.sheets_mode,
        "wiz_enabled": str(settings.wiz_enabled).lower(),
        "wiz_status_light_enabled": str(settings.wiz_status_light_enabled).lower(),
    }


def _run_interview_workflow(request: AgentCommandRequest, settings: Settings) -> tuple[dict, dict]:
    graph = build_graph(settings)
    initial_state = {
        "input_text": request.text,
        "source": request.source,
        "timezone": request.timezone or settings.default_timezone,
        "category": None,
        "extracted": {},
        "selected_tool": None,
        "tool_result": None,
        "action": None,
        "confidence": 0.0,
        "errors": [],
        "trace": [],
        "status_light_result": None,
        "final_response": None,
    }
    result = graph.invoke(initial_state)
    response = result["final_response"]
    response["workflow"] = "interview"
    return response, result


def _run_wiz_workflow(request: AgentCommandRequest, settings: Settings) -> tuple[dict, dict]:
    graph = build_wiz_graph(settings)
    initial_state = {
        "input_text": request.text,
        "category": None,
        "extracted": {},
        "selected_tool": None,
        "tool_result": None,
        "action": None,
        "confidence": 0.0,
        "errors": [],
        "trace": [],
        "final_response": None,
    }
    result = graph.invoke(initial_state)
    response = result["final_response"]
    response["workflow"] = "wiz"
    return response, result


@app.post(
    "/agent/command",
    response_model=AgentCommandResponse,
    dependencies=[Depends(require_bearer_token)],
)
def agent_command(
    request: AgentCommandRequest,
    settings: Settings = Depends(get_settings),
) -> dict:
    workflow = route_workflow(request.text)
    if workflow == "wiz":
        response, result = _run_wiz_workflow(request, settings)
    else:
        response, result = _run_interview_workflow(request, settings)

    logger.info(
        "agent_command_completed workflow=%s trace=%s category=%s action=%s company=%s room=%s tool=%s",
        workflow,
        " -> ".join(result.get("trace", [])),
        response.get("category"),
        response.get("action"),
        response.get("company"),
        response.get("room"),
        result.get("selected_tool"),
    )
    return response
