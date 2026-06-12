from app.config import Settings
from app.agent.prompts import EXTRACTION_PROMPT, SYSTEM_PROMPT
from app.llm import LlamaCppLLM, MockLLM
from app.llm.base import BaseLLM
from app.schemas import InterviewExtraction
from app.services.date_parser import parse_relative_date


def build_llm(settings: Settings) -> BaseLLM:
    if settings.model_mode.lower() == "local":
        return LlamaCppLLM(settings.local_model_path)
    return MockLLM()


def extract_interview(text: str, timezone: str, llm: BaseLLM) -> InterviewExtraction:
    payload = llm.generate_json(f"{SYSTEM_PROMPT}\n{EXTRACTION_PROMPT}", f"{text}\ntimezone={timezone}")
    extraction = InterviewExtraction(**payload)
    extraction.source_text = text
    if extraction.next_round_date is None:
        extraction.next_round_date = parse_relative_date(text, timezone)
    return extraction
