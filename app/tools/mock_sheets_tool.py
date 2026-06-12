from datetime import datetime, timezone

from app.schemas import SHEET_COLUMN_FIELDS
from app.services.company_matcher import find_company_index
from app.tools.base import BaseTool


class MockSheetsInterviewTool(BaseTool):
    rows: list[dict] = []

    def __init__(self, name: str = "mock_sheets_interview_tracker", description: str = ""):
        self.name = name
        self.description = description

    def run(self, payload: dict) -> dict:
        company = payload.get("company")
        if not company:
            return {"action": "needs_clarification", "reason": "company is required"}

        row = self._to_row(payload)
        index = find_company_index(company, self.rows)
        if index is None:
            row["APP.\nID"] = self._next_id()
            self.rows.append(row)
            return {"action": "created", "row_number": len(self.rows), "company": company}

        self.rows[index].update({key: value for key, value in row.items() if value not in (None, "")})
        return {"action": "updated", "row_number": index + 1, "company": company}

    def _to_row(self, payload: dict) -> dict:
        row = {
            field: payload.get(field)
            for _, field in SHEET_COLUMN_FIELDS
            if field not in {"app_id", "last_update_made"}
        }
        row["last_update_made"] = datetime.now(timezone.utc).isoformat()
        row["date_of_interview"] = payload.get("date_of_interview") or payload.get("next_round_date")
        row["Company"] = payload.get("company")
        row["Status"] = payload.get("status")
        row["Round Completed"] = payload.get("current_round")
        return row

    def _next_id(self) -> int:
        ids = []
        for row in self.rows:
            try:
                ids.append(int(row.get("APP.\nID") or row.get("app_id") or 0))
            except (TypeError, ValueError):
                continue
        return max(ids, default=0) + 1
