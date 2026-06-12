import re


LIGHT_TERMS = ("light", "bulb", "lamp")
CONTROL_TERMS = (
    "turn",
    "switch",
    "change",
    "set",
    "make",
    "dim",
    "brightness",
    "colour",
    "color",
    "off",
    "on",
)
COLOR_TERMS = (
    "red",
    "green",
    "blue",
    "white",
    "warm white",
    "cool white",
    "warm",
)


def route_workflow(text: str) -> str:
    return "wiz" if looks_like_wiz_light_request(text) else "interview"


def looks_like_wiz_light_request(text: str) -> bool:
    lower = text.lower()
    has_brightness = bool(re.search(r"\b\d{1,3}\s*(?:percent|%)\b", lower))
    has_brightness_target = "brightness" in lower or "dimming" in lower or "dim " in lower
    has_light_target = any(term in lower for term in LIGHT_TERMS) or has_brightness_target
    has_control = any(term in lower for term in CONTROL_TERMS)
    has_color = any(term in lower for term in COLOR_TERMS)
    return has_light_target and (has_control or has_color or has_brightness)
