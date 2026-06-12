from app.config import Settings
from app.tools.wiz_light_tool import WizLightTool


def maybe_set_sheet_status_light(settings: Settings, action: str) -> dict | None:
    if not settings.wiz_enabled or not settings.wiz_status_light_enabled:
        return None

    room = settings.wiz_status_light_room or settings.wiz_default_room
    color = _status_color(settings, action)
    try:
        return WizLightTool().run(
            {
                "room": room,
                "command": "set_color",
                "color": color,
                "brightness": settings.wiz_status_brightness,
            }
        )
    except Exception as exc:
        return {"action": "error", "reason": str(exc), "room": room, "color": color}


def _status_color(settings: Settings, action: str) -> str:
    if action in {"created", "updated"}:
        return settings.wiz_status_success_color
    if action == "error":
        return settings.wiz_status_error_color
    return settings.wiz_status_clarification_color
