import re


def resolve_google_sheet_id(sheet_id: str | None = None, sheet_url: str | None = None) -> str:
    if sheet_id:
        return sheet_id.strip()

    if sheet_url:
        match = re.search(r"/spreadsheets/d/([^/]+)", sheet_url)
        if match:
            return match.group(1)

    raise ValueError("GOOGLE_SHEET_ID or GOOGLE_SHEET_URL is required")
