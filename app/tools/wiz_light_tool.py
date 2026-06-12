import json
import socket
from typing import Any

from app.config import get_settings
from app.services.wiz_config import get_room_bulbs, load_wiz_config
from app.services.wiz_parser import color_params
from app.tools.base import BaseTool


class WizLightTool(BaseTool):
    def __init__(self, name: str = "wiz_light_controller", description: str = ""):
        self.name = name
        self.description = description

    def run(self, payload: dict) -> dict:
        settings = get_settings()
        if not settings.wiz_enabled:
            return {"action": "error", "reason": "WIZ_ENABLED must be true to control bulbs"}

        room = payload.get("room") or settings.wiz_default_room
        if not room:
            return {"action": "needs_clarification", "reason": "room is required"}

        config = load_wiz_config(settings.wiz_config_path)
        bulbs = get_room_bulbs(config, room)
        params = self._set_pilot_params(payload)
        results = []
        for bulb in bulbs:
            ip = bulb.get("ip")
            if not ip:
                results.append({"name": bulb.get("name"), "action": "error", "reason": "missing ip"})
                continue
            results.append(
                {
                    "name": bulb.get("name"),
                    "ip": ip,
                    **self._send_set_pilot(
                        ip=str(ip),
                        params=params,
                        port=settings.wiz_udp_port,
                        timeout=settings.wiz_timeout_seconds,
                    ),
                }
            )

        has_error = any(item.get("action") == "error" for item in results)
        return {
            "action": "error" if has_error else "controlled",
            "room": room,
            "command": payload.get("command"),
            "params": params,
            "bulbs": results,
        }

    def _set_pilot_params(self, payload: dict) -> dict[str, Any]:
        command = payload.get("command")
        brightness = payload.get("brightness")
        params: dict[str, Any] = {}

        if command == "turn_off":
            return {"state": False}
        if command == "turn_on":
            params["state"] = True
        elif command == "set_brightness":
            params["state"] = True
            params["dimming"] = self._brightness(brightness)
        elif command == "set_color":
            params["state"] = True
            params.update(color_params(payload.get("color")))
            if brightness is not None:
                params["dimming"] = self._brightness(brightness)
        else:
            raise ValueError(f"Unsupported WiZ command: {command}")

        return params

    def _brightness(self, value: Any) -> int:
        return max(1, min(int(value), 100))

    def _send_set_pilot(self, ip: str, params: dict, port: int, timeout: float) -> dict:
        message = json.dumps({"method": "setPilot", "params": params}).encode("utf-8")
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.settimeout(timeout)
            sock.sendto(message, (ip, port))
            try:
                raw, _ = sock.recvfrom(4096)
            except TimeoutError:
                return {"action": "controlled", "response": None, "warning": "No UDP response from bulb"}
            except socket.timeout:
                return {"action": "controlled", "response": None, "warning": "No UDP response from bulb"}

        try:
            response = json.loads(raw.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return {"action": "controlled", "response": raw.decode("utf-8", errors="replace")}
        return {"action": "controlled", "response": response}
