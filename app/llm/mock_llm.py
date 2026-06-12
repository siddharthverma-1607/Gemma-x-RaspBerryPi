import re

from app.llm.base import BaseLLM
from app.services.date_parser import parse_relative_date


class MockLLM(BaseLLM):
    def generate_json(self, system_prompt: str, user_prompt: str) -> dict:
        text = user_prompt.strip()
        lower = text.lower()
        is_interview = any(
            word in lower
            for word in ["hr", "interview", "round", "recruiter", "next round", "screening"]
        )
        company = self._extract_company(text)
        current_round = self._extract_round(text)
        next_round = self._next_round(current_round, lower)
        last_round_status = "completed" if re.search(r"\b(completed|cleared|done|passed)\b", lower) else None
        status = "in_progress" if is_interview else None
        timezone = self._extract_timezone(text) or "Asia/Kolkata"
        next_round_date = parse_relative_date(text, timezone)

        needs_clarification = []
        if is_interview and not company:
            needs_clarification.append("company")

        notes = self._build_notes(current_round, last_round_status, next_round, text)
        confidence = 0.9 if company and current_round else 0.75 if is_interview else 0.2

        return {
            "category": "interview" if is_interview else "other",
            "company": company,
            "role": None,
            "description": None,
            "experience_required": None,
            "status": status,
            "current_round": current_round,
            "last_round_status": last_round_status,
            "next_round": next_round,
            "next_round_date": next_round_date,
            "date_of_interview": next_round_date,
            "expected_shared": None,
            "offered": None,
            "action_pending": None,
            "hr_contact": None,
            "notes": notes,
            "confidence": confidence,
            "needs_clarification": needs_clarification,
        }

    def _extract_company(self, text: str) -> str | None:
        patterns = [
            r"\bHR\s+from\s+([A-Z][A-Za-z0-9&.\- ]+?)(?:\s+said|\s+mentioned|\s+confirmed|,|$)",
            r"\brecruiter\s+from\s+([A-Z][A-Za-z0-9&.\- ]+?)(?:\s+said|\s+mentioned|\s+confirmed|,|$)",
            r"\bat\s+([A-Z][A-Za-z0-9&.\- ]+?)(?:\s+said|\s+mentioned|\s+confirmed|,|$)",
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1).strip()
        return None

    def _extract_round(self, text: str) -> str | None:
        match = re.search(r"\bround\s+(\d+)\b", text, flags=re.IGNORECASE)
        if match:
            return f"Round {match.group(1)}"
        return None

    def _next_round(self, current_round: str | None, lower_text: str) -> str | None:
        if not current_round or "next round" not in lower_text:
            return None
        number_match = re.search(r"\d+", current_round)
        if not number_match:
            return "Next Round"
        return f"Round {int(number_match.group()) + 1}"

    def _extract_timezone(self, text: str) -> str | None:
        match = re.search(r"timezone=([A-Za-z_]+/[A-Za-z_]+)", text)
        return match.group(1) if match else None

    def _build_notes(
        self,
        current_round: str | None,
        last_round_status: str | None,
        next_round: str | None,
        text: str,
    ) -> str:
        parts = []
        if current_round and last_round_status:
            parts.append(f"{current_round} {last_round_status}.")
        if next_round:
            parts.append("Next round scheduled.")
        return " ".join(parts) if parts else text
