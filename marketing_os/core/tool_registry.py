from typing import Dict, Any, Callable

class ToolRegistry:
    def __init__(self):
        self._tools: Dict[str, Dict[str, Any]] = {}
        self._handlers: Dict[str, Callable[[Dict[str, Any]], Dict[str, Any]]] = {}

    def register_tool(self, name: str, spec: Dict[str, Any], handler: Callable[[Dict[str, Any]], Dict[str, Any]]):
        self._tools[name] = spec
        self._handlers[name] = handler

    def list_tools(self):
        return list(self._tools.values())

    def call_tool(self, name: str, args: Dict[str, Any]) -> Dict[str, Any]:
        if name not in self._handlers:
            return {"error": f"Unknown tool: {name}"}
        return self._handlers[name](args)
