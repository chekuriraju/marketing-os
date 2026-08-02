from typing import Any, Dict, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from .tool_registry import ToolRegistry


class MCPRequest(BaseModel):
    type: str
    tool: Optional[str] = None
    arguments: Optional[Dict[str, Any]] = None


router = APIRouter()
registry = ToolRegistry()


@router.post("/mcp")
async def mcp_handler(body: MCPRequest):
    if body.type == "list_tools":
        return {"tools": registry.list_tools()}

    if body.type == "call_tool":
        if not body.tool:
            raise HTTPException(status_code=400, detail="Missing tool name for call_tool request")
        return registry.call_tool(body.tool, body.arguments or {})

    raise HTTPException(status_code=400, detail="Unknown MCP request type")
