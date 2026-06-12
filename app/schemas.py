from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


SHEET_COLUMNS = [
    "APP.\nID",
    "POSITION TITLE",
    "POSITION TITLE",
    "DESCRIPTION",
    "EXPERIENCE REQUIRED",
    "HR Contact",
    "Status",
    "Round Completed",
    "Last Update Made",
    "DATE OF INTERVIEW",
    "Expected Shared (Fix)",
    "Offered (Fix)",
    "Action Pending",
    "NOTES",
]

SHEET_COLUMN_FIELDS = [
    ("APP.\nID", "app_id"),
    ("POSITION TITLE", "role"),
    ("POSITION TITLE", "company"),
    ("DESCRIPTION", "description"),
    ("EXPERIENCE REQUIRED", "experience_required"),
    ("HR Contact", "hr_contact"),
    ("Status", "status"),
    ("Round Completed", "current_round"),
    ("Last Update Made", "last_update_made"),
    ("DATE OF INTERVIEW", "date_of_interview"),
    ("Expected Shared (Fix)", "expected_shared"),
    ("Offered (Fix)", "offered"),
    ("Action Pending", "action_pending"),
    ("NOTES", "notes"),
]


class AgentCommandRequest(BaseModel):
    text: str = Field(min_length=1)
    source: str = "mobile_app"
    timezone: str = "Asia/Kolkata"


class AgentCommandResponse(BaseModel):
    workflow: Literal["interview", "wiz"]
    category: str
    action: str
    company: str | None = None
    room: str | None = None
    extracted: dict[str, Any]
    sheet_result: dict[str, Any] | None = None
    tool_result: dict[str, Any] | None = None
    status_light_result: dict[str, Any] | None = None
    confidence: float
    message: str


class InterviewExtraction(BaseModel):
    category: str = "other"
    company: str | None = None
    role: str | None = None
    description: str | None = None
    experience_required: str | None = None
    status: str | None = None
    current_round: str | None = None
    last_round_status: str | None = None
    next_round: str | None = None
    next_round_date: str | None = None
    date_of_interview: str | None = None
    expected_shared: str | None = None
    offered: str | None = None
    action_pending: str | None = None
    hr_contact: str | None = None
    notes: str | None = None
    source_text: str | None = None
    confidence: float = 0.0
    needs_clarification: list[str] = Field(default_factory=list)

    @field_validator("confidence", mode="before")
    @classmethod
    def default_null_confidence(cls, value: Any) -> Any:
        return 0.0 if value is None else value

    @field_validator("needs_clarification", mode="before")
    @classmethod
    def default_null_needs_clarification(cls, value: Any) -> Any:
        if value is None:
            return []
        if isinstance(value, str):
            return [value]
        return value

    @field_validator("current_round", "next_round", mode="before")
    @classmethod
    def normalize_round_label(cls, value: Any) -> Any:
        if isinstance(value, str) and value.strip().isdigit():
            return f"Round {value.strip()}"
        return value

    def to_sheet_payload(self) -> dict[str, Any]:
        return {
            "company": self.company,
            "role": self.role,
            "description": self.description,
            "experience_required": self.experience_required,
            "status": self.status,
            "current_round": self.current_round,
            "last_round_status": self.last_round_status,
            "next_round": self.next_round,
            "next_round_date": self.next_round_date,
            "date_of_interview": self.date_of_interview or self.next_round_date,
            "expected_shared": self.expected_shared,
            "offered": self.offered,
            "action_pending": self.action_pending,
            "hr_contact": self.hr_contact,
            "notes": self.notes,
            "source_text": self.source_text,
        }
