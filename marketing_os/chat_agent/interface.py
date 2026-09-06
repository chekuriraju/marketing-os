"""FastAPI interface for the chat agent."""

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
import logging

from .agent import get_chat_agent
from ..auth import require_api_key

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat/api", tags=["Chat Agent"])


class ChatRequest(BaseModel):
    """Request model for chat interactions."""
    message: str = Field(..., description="User's natural language message")
    session_id: Optional[str] = Field(None, description="Optional session identifier for conversation context")
    
    class Config:
        json_schema_extra = {
            "example": {
                "message": "Send email to user@example.com with subject Welcome",
                "session_id": "optional-session-id"
            }
        }


class ChatResponse(BaseModel):
    """Response model for chat interactions."""
    status: str = Field(..., description="Response status: success, error, or unknown")
    message: str = Field(..., description="Natural language response from the agent")
    intent: str = Field(..., description="Recognized intent type")
    confidence: float = Field(..., description="Confidence score for intent recognition")
    result: Optional[Dict[str, Any]] = Field(None, description="Execution result data")
    raw_message: str = Field(..., description="Original user message")
    
    class Config:
        json_schema_extra = {
            "example": {
                "status": "success",
                "message": "Successfully sent email to user@example.com with subject 'Welcome'",
                "intent": "send_email",
                "confidence": 0.9,
                "result": {"status": "success", "message": "Email sent"},
                "raw_message": "Send email to user@example.com with subject Welcome"
            }
        }


@router.post("/", response_model=ChatResponse, dependencies=[Depends(require_api_key)])
async def chat_endpoint(request: ChatRequest) -> ChatResponse:
    """
    Process a natural language marketing request.
    
    This endpoint accepts natural language input and executes the corresponding
    marketing task using the integrated SendGrid, Marketo, and database tools.
    
    **Example requests:**
    - "Send email to user@example.com with subject Welcome"
    - "Show email statistics"
    - "Get events from the database"
    - "What can you do?"
    """
    try:
        chat_agent = get_chat_agent()
        response = chat_agent.process_message(request.message)
        
        return ChatResponse(**response)
        
    except Exception as e:
        logger.error(f"Error in chat endpoint: {e}")
        raise HTTPException(status_code=500, detail=f"Chat agent error: {str(e)}")


@router.get("/intents")
async def get_supported_intents():
    """
    Get list of supported intent types and examples.
    
    Returns all the marketing tasks the chat agent can understand and execute.
    """
    try:
        chat_agent = get_chat_agent()
        supported_intents = chat_agent.intent_recognizer.get_supported_intents()
        
        return {
            "status": "success",
            "supported_intents": supported_intents,
            "total_intents": len(supported_intents)
        }
    except Exception as e:
        logger.error(f"Error getting supported intents: {e}")
        raise HTTPException(status_code=500, detail=f"Error retrieving intents: {str(e)}")


@router.get("/health")
async def chat_health():
    """
    Health check endpoint for the chat agent.
    
    Returns the status of the chat agent and its dependencies.
    """
    try:
        chat_agent = get_chat_agent()
        # Test that the agent is functional
        test_response = chat_agent.process_message("status check")
        
        return {
            "status": "healthy" if test_response["status"] == "success" else "degraded",
            "chat_agent_status": "operational",
            "test_response": test_response
        }
    except Exception as e:
        logger.error(f"Chat agent health check failed: {e}")
        return {
            "status": "unhealthy",
            "chat_agent_status": "error",
            "error": str(e)
        }


def chat_interface():
    """Get the chat router for FastAPI integration."""
    return router