import importlib
from pathlib import Path

import yaml

from app.tools.base import BaseTool


class ToolRegistry:
    def __init__(self, tools: dict[str, BaseTool]):
        self._tools = tools

    @classmethod
    def from_manifest(cls, manifest_path: str) -> "ToolRegistry":
        data = yaml.safe_load(Path(manifest_path).read_text(encoding="utf-8"))
        tools = {}
        for item in data.get("tools", []):
            if not item.get("enabled", False):
                continue
            module = importlib.import_module(item["module"])
            tool_class = getattr(module, item["class"])
            tool = tool_class(name=item["name"], description=item.get("description", ""))
            tools[tool.name] = tool
        return cls(tools)

    def get(self, name: str) -> BaseTool:
        try:
            return self._tools[name]
        except KeyError as exc:
            raise KeyError(f"Tool not found: {name}") from exc

    def list(self) -> list[str]:
        return sorted(self._tools)
