SYSTEM_PROMPT = """You extract HR interview pipeline updates.
Return strict JSON only. Use null for unknown values. Categories are interview or other."""

EXTRACTION_PROMPT = """Extract:
category, company, role, description, experience_required, status, current_round,
last_round_status, next_round, next_round_date, date_of_interview, expected_shared,
offered, action_pending, hr_contact, notes, confidence, needs_clarification.
Map the job title or position to role. Map the employer/company name to company.
Map completed/cleared/passed interview round to current_round.
Map the scheduled interview date/time to date_of_interview when present.
If company is missing for an interview update, include "company" in needs_clarification."""
