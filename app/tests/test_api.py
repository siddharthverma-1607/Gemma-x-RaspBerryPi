from fastapi.testclient import TestClient

from app.main import app
from app.tools.mock_sheets_tool import MockSheetsInterviewTool


def test_api_rejects_missing_bearer_token():
    client = TestClient(app)

    response = client.post(
        "/agent/command",
        json={"text": "HR from Acme said round 3 is completed", "source": "mobile_app"},
    )

    assert response.status_code == 401


def test_api_accepts_mock_interview_update():
    MockSheetsInterviewTool.rows = []
    client = TestClient(app)

    response = client.post(
        "/agent/command",
        headers={"Authorization": "Bearer change-me"},
        json={
            "text": "HR from Acme said my round 3 is completed and next round is scheduled next Monday",
            "source": "mobile_app",
            "timezone": "Asia/Kolkata",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["workflow"] == "interview"
    assert body["category"] == "interview"
    assert body["action"] in {"created", "updated"}
    assert body["company"] == "Acme"
    assert body["extracted"]["current_round"] == "Round 3"


def test_api_accepts_confirmed_technical_round_update():
    MockSheetsInterviewTool.rows = []
    client = TestClient(app)

    response = client.post(
        "/agent/command",
        headers={"Authorization": "Bearer change-me"},
        json={
            "text": (
                "HR from Atari confirmed that my technical round 2 is cleared and next "
                "round is scheduled for today on Thursday at 4:30 pm for Cultural "
                "fitment with CTO"
            ),
            "source": "mobile_app",
            "timezone": "Asia/Kolkata",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["workflow"] == "interview"
    assert body["category"] == "interview"
    assert body["action"] in {"created", "updated"}
    assert body["company"] == "Atari"
    assert body["extracted"]["current_round"] == "Round 2"
