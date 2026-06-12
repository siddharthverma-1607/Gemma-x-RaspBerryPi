from types import SimpleNamespace

import httpx

from app.config import get_settings
from app.tools.appscript_sheets_tool import AppsScriptSheetsInterviewTool


def test_appscript_tool_posts_interview_payload(monkeypatch):
    get_settings.cache_clear()
    monkeypatch.setenv("APPS_SCRIPT_WEBHOOK_URL", "https://script.google.com/macros/s/test/exec")
    monkeypatch.setenv("APPS_SCRIPT_TOKEN", "secret")

    calls = []

    def fake_post(url, json, timeout, follow_redirects):
        calls.append(
            {
                "url": url,
                "json": json,
                "timeout": timeout,
                "follow_redirects": follow_redirects,
            }
        )

        return SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {"ok": True, "action": "updated", "row": 5},
        )

    monkeypatch.setattr("httpx.post", fake_post)

    result = AppsScriptSheetsInterviewTool().run(
        {
            "company": "Acme",
            "role": "Backend Engineer",
            "description": "Build data systems",
            "experience_required": "4-8 years",
            "status": "completed",
            "current_round": "Round 3",
            "date_of_interview": "2026-06-11 16:30",
            "action_pending": "Follow up with HR",
            "source_text": "HR from Acme said round 3 is completed",
        }
    )

    assert result["action"] == "updated"
    assert result["row_number"] == 5
    assert calls[0]["url"] == "https://script.google.com/macros/s/test/exec"
    assert calls[0]["json"]["token"] == "secret"
    assert calls[0]["json"]["company"] == "Acme"
    assert calls[0]["json"]["role"] == "Backend Engineer"
    assert calls[0]["json"]["description"] == "Build data systems"
    assert calls[0]["json"]["experience_required"] == "4-8 years"
    assert calls[0]["json"]["date_of_interview"] == "2026-06-11 16:30"
    assert calls[0]["json"]["action_pending"] == "Follow up with HR"
    assert calls[0]["follow_redirects"] is True
    get_settings.cache_clear()


def test_appscript_tool_returns_error_for_non_json_response(monkeypatch):
    get_settings.cache_clear()
    monkeypatch.setenv("APPS_SCRIPT_WEBHOOK_URL", "https://script.google.com/macros/s/test/exec")
    monkeypatch.setenv("APPS_SCRIPT_TOKEN", "secret")

    class FakeResponse:
        status_code = 200
        text = "<html>Google sign-in page</html>"
        headers = {"content-type": "text/html; charset=utf-8"}

        def raise_for_status(self):
            return None

        def json(self):
            raise ValueError("not json")

    monkeypatch.setattr("httpx.post", lambda *args, **kwargs: FakeResponse())

    result = AppsScriptSheetsInterviewTool().run({"company": "Acme"})

    assert result["action"] == "error"
    assert result["reason"] == "Apps Script returned a non-JSON response"
    assert result["status_code"] == 200
    assert result["content_type"] == "text/html; charset=utf-8"
    assert "Google sign-in" in result["response_preview"]
    get_settings.cache_clear()


def test_appscript_tool_returns_error_for_http_status(monkeypatch):
    get_settings.cache_clear()
    monkeypatch.setenv("APPS_SCRIPT_WEBHOOK_URL", "https://script.google.com/macros/s/test/exec")
    monkeypatch.setenv("APPS_SCRIPT_TOKEN", "secret")

    request = httpx.Request("POST", "https://script.google.com/macros/s/test/exec")
    response = httpx.Response(
        status_code=404,
        request=request,
        content=b"<html>not found</html>",
        headers={"content-type": "text/html"},
    )

    monkeypatch.setattr("httpx.post", lambda *args, **kwargs: response)

    result = AppsScriptSheetsInterviewTool().run({"company": "Acme"})

    assert result["action"] == "error"
    assert result["reason"] == "Apps Script returned HTTP 404"
    assert result["status_code"] == 404
    assert result["content_type"] == "text/html"
    assert "not found" in result["response_preview"]
    get_settings.cache_clear()
