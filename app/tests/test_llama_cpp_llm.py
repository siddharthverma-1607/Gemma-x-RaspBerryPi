import pytest

from app.llm.llama_cpp_llm import parse_model_json


def test_parse_model_json_accepts_markdown_fenced_json():
    assert parse_model_json(
        """```json
{
  "category": "interview",
  "confidence": 0.8
}
```"""
    ) == {"category": "interview", "confidence": 0.8}


def test_parse_model_json_extracts_object_from_extra_text():
    assert parse_model_json(
        """Here is the JSON:
{"category": "other", "confidence": 0.4}
Done."""
    ) == {"category": "other", "confidence": 0.4}


def test_parse_model_json_uses_first_complete_object_when_model_repeats():
    assert parse_model_json(
        """```json
{"category": "interview", "company": "Acme"}
```
User:
Please extract this again.
```json
{"category": "interview", "company": "Beta"}
```"""
    ) == {"category": "interview", "company": "Acme"}


def test_parse_model_json_rejects_non_object_json():
    with pytest.raises(ValueError):
        parse_model_json('["interview"]')
