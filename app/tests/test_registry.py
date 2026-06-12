from app.tools.registry import ToolRegistry


def test_registry_loads_manifest():
    registry = ToolRegistry.from_manifest("app/tools/manifest.yaml")

    assert "mock_sheets_interview_tracker" in registry.list()
    assert "appscript_sheets_interview_tracker" in registry.list()
    assert "wiz_light_controller" in registry.list()
    assert registry.get("mock_sheets_interview_tracker").name == "mock_sheets_interview_tracker"
