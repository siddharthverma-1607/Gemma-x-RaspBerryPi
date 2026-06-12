from pathlib import Path
from typing import Any

import yaml


def load_wiz_config(config_path: str) -> dict[str, Any]:
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(
            f"WiZ bulb config not found: {config_path}. "
            "Copy config/wiz_bulbs.example.yaml to config/wiz_bulbs.yaml."
        )
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    rooms = data.get("rooms")
    if not isinstance(rooms, dict) or not rooms:
        raise ValueError("WiZ config must contain a non-empty rooms mapping")
    return data


def resolve_room_name(text: str, config: dict[str, Any], default_room: str = "") -> str | None:
    rooms = config.get("rooms", {})
    lower = text.lower()
    alias_matches: list[tuple[int, str]] = []

    for room_name, room_config in rooms.items():
        aliases = room_config.get("aliases", [])
        aliases = [*aliases, room_name]
        for alias in aliases:
            alias_text = str(alias).lower().strip()
            if alias_text and alias_text in lower:
                alias_matches.append((len(alias_text), room_name))

    if alias_matches:
        return sorted(alias_matches, reverse=True)[0][1]
    if default_room and default_room in rooms:
        return default_room
    if len(rooms) == 1:
        return next(iter(rooms))
    return None


def get_room_bulbs(config: dict[str, Any], room_name: str) -> list[dict[str, Any]]:
    room = config.get("rooms", {}).get(room_name)
    if not room:
        raise KeyError(f"Unknown WiZ room: {room_name}")
    bulbs = room.get("bulbs") or []
    if not bulbs:
        raise ValueError(f"WiZ room has no bulbs configured: {room_name}")
    return bulbs
