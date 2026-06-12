from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app
from app.tools.wiz_light_tool import WizLightTool


def test_wiz_control_endpoint_controls_bulb(monkeypatch, tmp_path):
    config_path = tmp_path / "wiz_bulbs.yaml"
    config_path.write_text(
        """
rooms:
  bedroom:
    aliases: [bedroom, bedroom light, bedroom bulb]
    bulbs:
      - name: bedroom-main
        ip: 192.168.1.50
""",
        encoding="utf-8",
    )
    monkeypatch.setenv("WIZ_ENABLED", "true")
    monkeypatch.setenv("WIZ_CONFIG_PATH", str(config_path))
    get_settings.cache_clear()

    monkeypatch.setattr(
        WizLightTool,
        "_send_set_pilot",
        lambda self, ip, params, port, timeout: {"action": "controlled", "response": {}},
    )

    response = TestClient(app).post(
        "/agent/command",
        headers={"Authorization": "Bearer change-me"},
        json={"text": "Set bedroom brightness to 40 percent"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["workflow"] == "wiz"
    assert body["category"] == "wiz_light"
    assert body["action"] == "controlled"
    assert body["room"] == "bedroom"
    assert body["extracted"]["brightness"] == 40
    get_settings.cache_clear()
