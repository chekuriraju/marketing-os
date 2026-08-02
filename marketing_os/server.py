import os
from fastapi import FastAPI, Request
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

@app.post("/sendgrid/webhook")
async def sendgrid_webhook(request: Request):
    payload = await request.json()
    return {"status": "accepted", "received": len(payload) if isinstance(payload, list) else 1}
