import re
from typing import Any

from app.services.wiz_config import resolve_room_name


COLOR_PRESETS: dict[str, dict[str, Any]] = {
    "red": {"r": 255, "g": 0, "b": 0},
    "green": {"r": 0, "g": 255, "b": 0},
    "blue": {"r": 0, "g": 0, "b": 255},
    "warm white": {"temp": 2700},
    "warm_white": {"temp": 2700},
    "cool white": {"temp": 6500},
    "cool_white": {"temp": 6500},
    "white": {"temp": 4000},
}


def parse_wiz_light_request(
    text: str,
    config: dict[str, Any],
    default_room: str = "",
) -> dict[str, Any]:
    lower = text.lower().strip()
    room = resolve_room_name(text, config, default_room)
    brightness = _extract_brightness(lower)
    color = _extract_color(lower)
    lightish = any(word in lower for word in ("light", "bulb", "lamp", "wiz"))
    missing: list[str] = []

    if re.search(r"\b(turn|switch)\s+off\b|\boff\b", lower):
        command = "turn_off"
    elif brightness is not None:
        command = "set_brightness"
    elif color:
        command = "set_color"
    elif re.search(r"\b(turn|switch)\s+on\b|\bon\b", lower):
        command = "turn_on"
    else:
        command = None

    if not room:
        missing.append("room")
    if not command:
        missing.append("intent")

    category = "wiz_light" if lightish or command else "other"
    action = command if category == "wiz_light" and not missing else "needs_clarification"
    confidence = 0.95 if category == "wiz_light" and not missing else 0.45 if category == "wiz_light" else 0.0

    return {
        "category": category,
        "action": action,
        "room": room,
        "color": color,
        "brightness": brightness,
        "needs_clarification": missing,
        "confidence": confidence,
    }


def color_params(color: str) -> dict[str, Any]:
    try:
        return COLOR_PRESETS[color]
    except KeyError as exc:
        raise ValueError(f"Unsupported WiZ color: {color}") from exc


def _extract_brightness(lower_text: str) -> int | None:
    match = re.search(r"\b(\d{1,3})\s*(?:percent|%)\b", lower_text)
    if not match:
        return None
    value = int(match.group(1))
    return max(1, min(value, 100))


def _extract_color(lower_text: str) -> str | None:
    for color in sorted(COLOR_PRESETS, key=len, reverse=True):
        if color.replace("_", " ") in lower_text or color in lower_text:
            return color
    return None
