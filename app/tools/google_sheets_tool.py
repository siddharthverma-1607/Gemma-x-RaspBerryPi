from datetime import datetime, timezone

from app.config import get_settings
from app.schemas import SHEET_COLUMN_FIELDS, SHEET_COLUMNS
from app.services.company_matcher import find_company_index
from app.services.sheet_id import resolve_google_sheet_id
from app.tools.base import BaseTool


class GoogleSheetsInterviewTool(BaseTool):
    def __init__(self, name: str = "google_sheets_interview_tracker", description: str = ""):
        self.name = name
        self.description = description

    def run(self, payload: dict) -> dict:
        settings = get_settings()
        if not settings.google_service_account_json:
            raise ValueError("GOOGLE_SERVICE_ACCOUNT_JSON is required for Google Sheets updates")
        company = payload.get("company")
        if not company:
            return {"action": "needs_clarification", "reason": "company is required"}

        worksheet = self._worksheet(settings)
        self._ensure_headers(worksheet)
        rows = worksheet.get_all_records()
        row_payload = self._to_row(payload)
        index = find_company_index(company, rows)

        if index is None:
            worksheet.append_row([row_payload.get(field, "") for _, field in SHEET_COLUMN_FIELDS])
            return {"action": "created", "row_number": len(rows) + 2, "company": company}

        sheet_row_number = index + 2
        existing = rows[index]
        merged = {**existing, **{k: v for k, v in row_payload.items() if v not in (None, "")}}
        worksheet.update(
            self._row_range(sheet_row_number),
            [[merged.get(field, "") for _, field in SHEET_COLUMN_FIELDS]],
        )
        return {"action": "updated", "row_number": sheet_row_number, "company": company}

    def _worksheet(self, settings):
        try:
            import gspread
            from google.oauth2.service_account import Credentials
        except ImportError as exc:
            raise RuntimeError("Install gspread and google-auth to use SHEETS_MODE=google") from exc

        scopes = ["https://www.googleapis.com/auth/spreadsheets"]
        credentials = Credentials.from_service_account_file(
            settings.google_service_account_json,
            scopes=scopes,
        )
        client = gspread.authorize(credentials)
        sheet_id = resolve_google_sheet_id(settings.google_sheet_id, settings.google_sheet_url)
        sheet = client.open_by_key(sheet_id)
        try:
            return sheet.worksheet(settings.google_worksheet_name)
        except gspread.WorksheetNotFound:
            return sheet.sheet1

    def _ensure_headers(self, worksheet) -> None:
        current_headers = worksheet.row_values(1)
        if current_headers == SHEET_COLUMNS:
            return
        if not any(current_headers):
            worksheet.update("A1:N1", [SHEET_COLUMNS])
            return
        missing = [column for column in SHEET_COLUMNS if column not in current_headers]
        if missing:
            raise ValueError(
                "Google Sheet header row does not match the interview tracker schema. "
                f"Missing columns: {', '.join(missing)}"
            )

    def _to_row(self, payload: dict) -> dict:
        return {
            "app_id": payload.get("app_id"),
            "role": payload.get("role"),
            "company": payload.get("company"),
            "description": payload.get("description"),
            "experience_required": payload.get("experience_required"),
            "hr_contact": payload.get("hr_contact"),
            "status": payload.get("status"),
            "current_round": payload.get("current_round"),
            "last_update_made": datetime.now(timezone.utc).isoformat(),
            "date_of_interview": payload.get("date_of_interview") or payload.get("next_round_date"),
            "expected_shared": payload.get("expected_shared"),
            "offered": payload.get("offered"),
            "action_pending": payload.get("action_pending"),
            "notes": payload.get("notes") or payload.get("source_text"),
        }

    def _row_range(self, row_number: int) -> str:
        end_column = self._column_letter(len(SHEET_COLUMNS))
        return f"A{row_number}:{end_column}{row_number}"

    def _column_letter(self, index: int) -> str:
        letters = ""
        while index:
            index, remainder = divmod(index - 1, 26)
            letters = chr(65 + remainder) + letters
        return letters
