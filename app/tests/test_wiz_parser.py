from app.services.wiz_parser import parse_wiz_light_request


CONFIG = {
    "rooms": {
        "bedroom": {
            "aliases": ["bedroom", "bedroom light", "bedroom bulb"],
            "bulbs": [{"name": "bedroom-main", "ip": "192.168.1.50"}],
        }
    }
}


def test_parse_wiz_color_request():
    result = parse_wiz_light_request("Turn bedroom light red", CONFIG)

    assert result["category"] == "wiz_light"
    assert result["action"] == "set_color"
    assert result["room"] == "bedroom"
    assert result["color"] == "red"


def test_parse_wiz_brightness_request():
    result = parse_wiz_light_request("Set bedroom brightness to 40 percent", CONFIG)

    assert result["action"] == "set_brightness"
    assert result["brightness"] == 40


def test_parse_wiz_default_room_for_warm_white():
    result = parse_wiz_light_request("Make the light warm white", CONFIG, "bedroom")

    assert result["action"] == "set_color"
    assert result["room"] == "bedroom"
    assert result["color"] == "warm white"
