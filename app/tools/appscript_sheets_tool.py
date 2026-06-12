import json

from app.config import get_settings
from app.tools.base import BaseTool


class AppsScriptSheetsInterviewTool(BaseTool):
    def __init__(self, name: str = "appscript_sheets_interview_tracker", description: str = ""):
        self.name = name
        self.description = description

    def run(self, payload: dict) -> dict:
        settings = get_settings()
        if not settings.apps_script_webhook_url:
            raise ValueError("APPS_SCRIPT_WEBHOOK_URL is required for SHEETS_MODE=appscript")
        if not settings.apps_script_token:
            raise ValueError("APPS_SCRIPT_TOKEN is required for SHEETS_MODE=appscript")

        company = payload.get("company")
        if not company:
            return {"action": "needs_clarification", "reason": "company is required"}

        request_payload = {
            "token": settings.apps_script_token,
            "company": payload.get("company"),
            "role": payload.get("role"),
            "description": payload.get("description"),
            "experience_required": payload.get("experience_required"),
            "status": payload.get("status"),
            "current_round": payload.get("current_round"),
            "last_round_status": payload.get("last_round_status"),
            "next_round": payload.get("next_round"),
            "next_round_date": payload.get("next_round_date"),
            "date_of_interview": payload.get("date_of_interview") or payload.get("next_round_date"),
            "expected_shared": payload.get("expected_shared"),
            "offered": payload.get("offered"),
            "action_pending": payload.get("action_pending"),
            "hr_contact": payload.get("hr_contact"),
            "notes": payload.get("notes"),
            "source_text": payload.get("source_text"),
        }

        try:
            import httpx
        except ImportError as exc:
            raise RuntimeError("Install httpx to use SHEETS_MODE=appscript") from exc

        response = httpx.post(
            settings.apps_script_webhook_url,
            json=request_payload,
            timeout=30,
            follow_redirects=True,
        )
        try:
            response.raise_for_status()
        except httpx.HTTPStatusError:
            preview = response.text.strip().replace("\n", " ")[:2000]
            return {
                "action": "error",
                "company": company,
                "reason": f"Apps Script returned HTTP {response.status_code}",
                "status_code": response.status_code,
                "content_type": response.headers.get("content-type", ""),
                "response_url": str(response.url),
                "response_preview": preview,
            }
        try:
            result = response.json()
        except (json.JSONDecodeError, ValueError):
            preview = response.text.strip().replace("\n", " ")[:2000]
            return {
                "action": "error",
                "company": company,
                "reason": "Apps Script returned a non-JSON response",
                "status_code": response.status_code,
                "content_type": response.headers.get("content-type", ""),
                "response_preview": preview,
            }

        if result.get("ok") is False:
            return {
                "action": "error",
                "company": company,
                "reason": result.get("error", "Apps Script update failed"),
                "apps_script_result": result,
            }

        action = result.get("action", "updated")
        return {
            "action": action,
            "company": result.get("company", company),
            "row_number": result.get("row_number") or result.get("row"),
            "apps_script_result": result,
        }
