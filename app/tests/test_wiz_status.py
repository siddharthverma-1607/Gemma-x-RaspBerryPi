from app.config import Settings
from app.services.wiz_status import maybe_set_sheet_status_light
from app.tools.wiz_light_tool import WizLightTool


def test_wiz_status_light_maps_sheet_success_to_green(monkeypatch):
    calls = []

    def fake_run(self, payload):
        calls.append(payload)
        return {"action": "controlled", "room": payload["room"]}

    monkeypatch.setattr(WizLightTool, "run", fake_run)
    settings = Settings(
        WIZ_ENABLED=True,
        WIZ_STATUS_LIGHT_ENABLED=True,
        WIZ_STATUS_LIGHT_ROOM="bedroom",
    )

    result = maybe_set_sheet_status_light(settings, "created")

    assert result == {"action": "controlled", "room": "bedroom"}
    assert calls[0]["color"] == "green"


def test_wiz_status_light_maps_sheet_error_to_red(monkeypatch):
    calls = []
    monkeypatch.setattr(
        WizLightTool,
        "run",
        lambda self, payload: calls.append(payload) or {"action": "controlled"},
    )
    settings = Settings(
        WIZ_ENABLED=True,
        WIZ_STATUS_LIGHT_ENABLED=True,
        WIZ_STATUS_LIGHT_ROOM="bedroom",
    )

    maybe_set_sheet_status_light(settings, "error")

    assert calls[0]["color"] == "red"
