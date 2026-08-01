from fastapi import APIRouter, Request
from .tool_registry import ToolRegistry

router = APIRouter()
registry = ToolRegistry()

@router.post("/mcp")
async def mcp_handler(request: Request):
    body = await request.json()
    req_type = body.get("type")

    if req_type == "list_tools":
        return {"tools": registry.list_tools()}

    if req_type == "call_tool":
        tool_name = body.get("tool")
        args = body.get("arguments", {})
        return registry.call_tool(tool_name, args)

    return {"error": "Unknown MCP request type"}
