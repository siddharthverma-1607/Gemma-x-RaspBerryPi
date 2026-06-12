from app.config import get_settings
from app.tools.wiz_light_tool import WizLightTool


def test_wiz_light_tool_sends_color_to_configured_room(monkeypatch, tmp_path):
    config_path = tmp_path / "wiz_bulbs.yaml"
    config_path.write_text(
        """
rooms:
  bedroom:
    aliases: [bedroom]
    bulbs:
      - name: bedroom-main
        ip: 192.168.1.50
""",
        encoding="utf-8",
    )
    monkeypatch.setenv("WIZ_ENABLED", "true")
    monkeypatch.setenv("WIZ_CONFIG_PATH", str(config_path))
    get_settings.cache_clear()

    calls = []

    def fake_send(self, ip, params, port, timeout):
        calls.append({"ip": ip, "params": params, "port": port, "timeout": timeout})
        return {"action": "controlled", "response": {"result": {"success": True}}}

    monkeypatch.setattr(WizLightTool, "_send_set_pilot", fake_send)

    result = WizLightTool().run({"room": "bedroom", "command": "set_color", "color": "red"})

    assert result["action"] == "controlled"
    assert calls == [
        {
            "ip": "192.168.1.50",
            "params": {"state": True, "r": 255, "g": 0, "b": 0},
            "port": 38899,
            "timeout": 1.0,
        }
    ]
    get_settings.cache_clear()


def test_wiz_light_tool_requires_feature_flag():
    result = WizLightTool().run({"room": "bedroom", "command": "turn_off"})

    assert result["action"] == "error"
    assert result["reason"] == "WIZ_ENABLED must be true to control bulbs"
