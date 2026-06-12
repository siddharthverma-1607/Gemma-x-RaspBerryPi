from app.llm.mock_llm import MockLLM


def test_mock_llm_extracts_interview_fields():
    result = MockLLM().generate_json(
        "",
        "HR from Acme said my round 3 is completed and next round is scheduled next Monday",
    )

    assert result["category"] == "interview"
    assert result["company"] == "Acme"
    assert result["current_round"] == "Round 3"
    assert result["last_round_status"] == "completed"
    assert result["next_round"] == "Round 4"
    assert result["next_round_date"] is not None
