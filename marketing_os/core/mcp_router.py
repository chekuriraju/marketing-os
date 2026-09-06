from typing import Any, Dict, Optional, List
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
import logging

from .tool_registry import ToolRegistry
from ..auth import require_api_key
from .. import logging_config

logger = logging.getLogger(__name__)


class MCPRequest(BaseModel):
    """Model Context Protocol request model."""
    type: str = Field(..., description="Request type: 'list_tools' or 'call_tool'")
    tool: Optional[str] = Field(None, description="Tool name to call (required for call_tool)")
    arguments: Optional[Dict[str, Any]] = Field(None, description="Tool arguments (required for call_tool)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "type": "call_tool",
                "tool": "sendgrid_send_email",
                "arguments": {
                    "to": "user@example.com",
                    "from": "sender@example.com",
                    "subject": "Test",
                    "html": "<h1>Test</h1>"
                }
            }
        }


class MCPToolResponse(BaseModel):
    """Response model for MCP tool operations."""
    status: str = Field(..., description="Operation status")
    result: Optional[Any] = Field(None, description="Tool execution result")
    error: Optional[str] = Field(None, description="Error message if operation failed")
    
    class Config:
        json_schema_extra = {
            "example": {
                "status": "success",
                "result": {"message": "Email sent"}
            }
        }


router = APIRouter()
registry = ToolRegistry()


@router.post(
    "/mcp",
    tags=["MCP Protocol"],
    summary="Model Context Protocol endpoint",
    description="""
    Main MCP endpoint for tool listing and execution.

    **Request Types:**
    1. **list_tools**: Get available tools and their specifications
       ```json
       {"type": "list_tools"}
       ```

    2. **call_tool**: Execute a specific tool
       ```json
       {
         "type": "call_tool",
         "tool": "sendgrid_send_email",
         "arguments": {
           "to": "recipient@example.com",
           "from": "sender@example.com",
           "subject": "Test Email",
           "html": "<h1>Hello!</h1>"
         }
       }
       ```

    **Available SendGrid Tools:**
    - `sendgrid_send_email`: Send emails via SendGrid
    - `sendgrid_get_email_activity`: Query email activity
    - `sendgrid_get_stats`: Get email statistics
    - `sendgrid_get_suppressions`: Get suppression lists
    - `sendgrid_list_contacts`: List marketing contacts
    - `sendgrid_get_events`: Get stored webhook events
    - `sendgrid_get_events_by_email`: Get events for specific email
    - `sendgrid_get_event_stats`: Get event statistics
    - `sendgrid_clear_events`: Clear stored events

    **Available Marketo Tools:**
    - `marketo_get_forms`: List forms
    - `marketo_get_form_by_id`: Get form by ID
    - `marketo_clone_form`: Clone forms
    - `marketo_approve_form`: Approve forms
    - `marketo_get_smart_lists`: List smart lists
    - `marketo_get_channels`: List channels
    - `marketo_create_channel`: Create channels
    - `marketo_update_channel`: Update channels
    - `marketo_delete_channel`: Delete channels
    - `marketo_get_lead_by_id`: Get lead by ID
    - `marketo_get_lead_by_email`: Get lead by email
    - `marketo_create_or_update_lead`: Create/update leads
    - `marketo_delete_lead`: Delete leads
    - `marketo_get_lead_activities`: Get lead activities
    - `marketo_get_lead_changes`: Get lead changes
    - `marketo_get_lead_lists`: Get lead lists
    - `marketo_add_lead_to_list`: Add leads to list
    - `marketo_remove_lead_from_list`: Remove leads from list
    - `marketo_get_programs`: List programs
    - `marketo_get_program_by_id`: Get program by ID
    - `marketo_clone_program`: Clone programs
    - `marketo_get_program_members`: Get program members
    - `marketo_get_emails`: List emails
    - `marketo_get_email_by_id`: Get email by ID
    - `marketo_send_sample_email`: Send sample email
    """,
    responses={
        200: {"description": "MCP request processed successfully"},
        400: {"description": "Invalid MCP request"},
        500: {"description": "Server error"}
    },
    dependencies=[Depends(require_api_key)],
)
async def mcp_handler(body: MCPRequest):
    """
    Handle Model Context Protocol requests.
    
    Supports two request types:
    - list_tools: Returns available tools and their specifications
    - call_tool: Executes a specific tool with provided arguments
    """
    if body.type == "list_tools":
        logger.info("MCP list_tools request")
        return {"tools": registry.list_tools()}

    if body.type == "call_tool":
        if not body.tool:
            raise HTTPException(status_code=400, detail="Missing tool name for call_tool request")
        
        logger.info(f"MCP call_tool request: {body.tool}")
        
        try:
            result = registry.call_tool(body.tool, body.arguments or {})
            logging_config.log_mcp_call(body.tool, body.arguments or {}, result)
            return result
        except Exception as e:
            logging_config.log_mcp_call(body.tool, body.arguments or {}, None, error=e)
            raise HTTPException(status_code=500, detail=f"Tool execution failed: {str(e)}")

    raise HTTPException(status_code=400, detail="Unknown MCP request type")
