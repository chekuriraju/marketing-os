import os
from fastapi import FastAPI
from .core.mcp_router import router, registry
from .tools import register_all_tools

app = FastAPI(
    title="marketing-os MCP server",
    description="Unified MCP server for SendGrid + Marketo",
)

# Register tools at startup
register_all_tools(registry)

# Include MCP router
app.include_router(router)

@app.get("/")
def root():
    return {"status": "ok", "message": "marketing-os MCP server running"}
