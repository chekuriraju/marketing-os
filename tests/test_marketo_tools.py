import os

from marketing_os.core.tool_registry import ToolRegistry
from marketing_os.tools.marketo_tools import register_marketo_tools


def test_marketo_tools_register_with_registry(monkeypatch):
    monkeypatch.delenv("MARKETO_BASE_URL", raising=False)
    monkeypatch.delenv("MARKETO_CLIENT_ID", raising=False)
    monkeypatch.delenv("MARKETO_CLIENT_SECRET", raising=False)

    registry = ToolRegistry()
    register_marketo_tools(registry)

    tools = registry.list_tools()
    names = {tool["name"] for tool in tools}

    assert "marketo_get_forms" in names
    assert "marketo_get_lead_by_email" in names

    response = registry.call_tool("marketo_get_forms", {})
    assert response["status"] == "error"
    assert "environment variables" in response["message"]
