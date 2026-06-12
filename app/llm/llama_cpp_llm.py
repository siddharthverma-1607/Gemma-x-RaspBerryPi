import json
import re

from app.llm.base import BaseLLM


_JSON_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


def parse_model_json(text: str) -> dict:
    cleaned = _JSON_FENCE_RE.sub("", text.strip()).strip()
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        if start == -1:
            raise
        parsed, _ = json.JSONDecoder().raw_decode(cleaned[start:])
    if not isinstance(parsed, dict):
        raise ValueError(f"Local model returned JSON that is not an object: {parsed!r}")
    return parsed


class LlamaCppLLM(BaseLLM):
    def __init__(self, model_path: str, temperature: float = 0.1, max_tokens: int = 512):
        if not model_path:
            raise ValueError("LOCAL_MODEL_PATH is required when MODEL_MODE=local")
        try:
            from llama_cpp import Llama
        except ImportError as exc:
            raise RuntimeError("Install llama-cpp-python to use MODEL_MODE=local") from exc

        self.model = Llama(model_path=model_path, n_ctx=2048, verbose=False)
        self.temperature = temperature
        self.max_tokens = max_tokens

    def generate_json(self, system_prompt: str, user_prompt: str) -> dict:
        prompt = (
            f"System:\n{system_prompt}\n\n"
            f"User:\n{user_prompt}\n\n"
            "Return only valid JSON with no markdown."
        )
        output = self.model(
            prompt,
            max_tokens=self.max_tokens,
            temperature=self.temperature,
            stop=["\n\nUser:", "\n\nSystem:"],
        )
        text = output["choices"][0]["text"].strip()
        try:
            return parse_model_json(text)
        except (json.JSONDecodeError, ValueError) as exc:
            raise ValueError(f"Local model did not return valid JSON: {text}") from exc
