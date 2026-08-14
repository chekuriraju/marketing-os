import os
import logging
from typing import Optional, List, Dict, Any
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
import time

from . import logging_config
from .core.mcp_router import router, registry
from .tools import register_all_tools
from .tools.sendgrid_email import get_event_manager
from .health import get_health_status, get_detailed_health_status
from .utils.env import get_env
from .database import init_db
from .chat_agent.interface import chat_interface
from .models import (
    SendGridEvent,
    SendGridEventResponse,
    SendGridStatsResponse,
    MarketoLead,
    MarketoLeadQuery,
    MarketoLeadCreateUpdate,
    MarketoResponse,
)

# Setup logging
logging_config.setup_logging()

logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager for startup and shutdown events."""
    # Startup
    try:
        init_db()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        # Don't fail startup if database initialization fails
        # The application will still work with in-memory fallback
    
    yield
    
    # Shutdown (if needed)
    logger.info("Application shutting down")

app = FastAPI(
    title="Marketing OS API",
    description="""
    Unified API for SendGrid email marketing operations and Marketo marketing automation.
    
    ## Features
    * **SendGrid Email Operations**: Send emails, track activity, manage suppressions
    * **Email Analytics**: Get statistics, query email activity
    * **Event Webhook**: Real-time event ingestion and tracking
    * **Marketo Integration**: Lead management, campaigns, programs, and automation
    * **MCP Integration**: Model Context Protocol for AI agent integration
    * **Database Layer**: Persistent storage for events, leads, campaigns, and activities
    * **Chat Agent**: Natural language interface for marketing task execution
    
    ## SendGrid Webhook Setup
    To enable real-time event tracking, configure your SendGrid account:
    1. Go to SendGrid Settings > Mail Settings
    2. Enable Event Webhook
    3. Set webhook URL to: `https://your-domain.com/sendgrid/webhook`
    4. Select events to track: opens, clicks, bounces, etc.
    
    ## Marketo Setup
    Configure Marketo credentials:
    - MARKETO_BASE_URL: Your Marketo instance URL
    - MARKETO_CLIENT_ID: OAuth client ID
    - MARKETO_CLIENT_SECRET: OAuth client secret
    
    ## Database Setup
    Configure database connection via environment variables:
    - DATABASE_URL: Full database connection string (PostgreSQL or SQLite)
    - Or use individual components: DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD
    - For development, SQLite will be used automatically if PostgreSQL is not configured
    
    ## Chat Agent
    Use natural language to execute marketing tasks:
    - POST /chat/ with your message
    - Try: "Send email to user@example.com with subject Welcome"
    - Try: "Show email statistics"
    - Try: "Get events from the database"
    """,
    version="2.2.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Get shared event manager instance
event_manager = get_event_manager()

# Register tools at startup
register_all_tools(registry)

# Include MCP router
app.include_router(router)

# Include Chat Agent router
app.include_router(chat_interface())

# Configure CORS
cors_origins = get_env("CORS_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve static files for chat interface
app.mount("/static", StaticFiles(directory="marketing_os/static"), name="static")

# Add request logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all API requests with timing information."""
    start_time = time.time()
    
    response = await call_next(request)
    
    duration_ms = (time.time() - start_time) * 1000
    logging_config.log_api_request(
        method=request.method,
        path=request.url.path,
        status_code=response.status_code,
        duration_ms=duration_ms
    )
    
    return response

@app.get("/", tags=["General"])
def root():
    """Root endpoint - API health check."""
    return {"status": "ok", "message": "marketing-os MCP server running", "version": "2.2.0"}

@app.get("/chat", tags=["Chat Agent"])
def chat_interface():
    """Serve the chat interface HTML page."""
    import os
    try:
        # Try multiple possible paths for the static file
        possible_paths = [
            "marketing_os/static/chat.html",
            "marketing_os/chat_agent/static/chat.html", 
            "static/chat.html",
            "/app/marketing_os/static/chat.html"
        ]
        
        for path in possible_paths:
            if os.path.exists(path):
                with open(path, "r") as f:
                    return HTMLResponse(content=f.read())
        
        return HTMLResponse(content="<h1>Chat interface not found - checked multiple paths</h1>", status_code=404)
    except Exception as e:
        return HTMLResponse(content=f"<h1>Error loading chat interface: {str(e)}</h1>", status_code=500)

@app.get("/ui", tags=["Chat Agent"])
def ui_redirect():
    """Redirect to chat interface."""
    from fastapi.responses import RedirectResponse
    return RedirectResponse(url="/chat")

@app.get("/health", tags=["Health"])
def health():
    """Basic health check endpoint."""
    return get_health_status()

@app.get("/health/detailed", tags=["Health"])
def detailed_health():
    """Detailed health check with component status."""
    return get_detailed_health_status()

@app.post(
    "/sendgrid/webhook",
    tags=["SendGrid Webhook"],
    summary="Receive SendGrid event webhook",
    description="""
    Receives and processes SendGrid event webhooks in real-time.
    
    This endpoint should be configured in your SendGrid account under Settings > Mail Settings > Event Webhook.
    
    **Example Webhook Payload:**
    ```json
    [
      {
        "email": "recipient@example.com",
        "event": "open",
        "timestamp": 1234567890,
        "sg_event_id": "abc123",
        "sg_message_id": "msg123"
      }
    ]
    ```
    
    **Supported Event Types:**
    - processed, delivered, open, click, bounce, dropped
    - spam_report, unsubscribe, group_resubscribe, group_unsubscribe
    """,
    responses={
        200: {"description": "Events processed successfully"},
        400: {"description": "Invalid payload format"},
        500: {"description": "Server error"}
    }
)
async def sendgrid_webhook(
    request: Request,
    events: List[Dict[str, Any]] = None
):
    """
    Process SendGrid webhook events.
    
    Args:
        request: FastAPI request object
        events: Array of SendGrid event objects (parsed from JSON body)
    
    Returns:
        Processing summary with received/processed/stored counts
    """
    try:
        # Parse JSON payload if not already provided
        if events is None:
            payload = await request.json()
        else:
            payload = events
        
        # Validate payload is a list
        if not isinstance(payload, list):
            raise HTTPException(
                status_code=400, 
                detail="SendGrid webhook payload must be an array of events"
            )
        
        # Process and store events
        processed_count = event_manager.process_events(payload)
        
        return {
            "status": "accepted", 
            "received": len(payload),
            "processed": processed_count,
            "total_stored": event_manager.get_event_count()
        }
    except HTTPException:
        # Let HTTP exceptions propagate normally
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing webhook: {str(e)}")

@app.get(
    "/sendgrid/events",
    tags=["SendGrid Events"],
    summary="Get stored SendGrid events",
    description="""
    Retrieve stored SendGrid webhook events with optional filtering.
    
    **Query Parameters:**
    - `limit`: Maximum number of events to return (default: 100)
    - `event_type`: Filter by event type (e.g., 'open', 'click', 'bounce')
    
    **Example Response:**
    ```json
    {
      "status": "success",
      "count": 5,
      "events": [
        {
          "event_type": "open",
          "email": "user@example.com",
          "timestamp": 1234567890,
          "sg_event_id": "abc123"
        }
      ]
    }
    ```
    """,
    responses={
        200: {"description": "Events retrieved successfully"},
        500: {"description": "Server error"}
    }
)
async def get_sendgrid_events(
    limit: int = Query(100, description="Maximum number of events to return", ge=1, le=1000),
    event_type: Optional[str] = Query(None, description="Filter by event type (e.g., 'open', 'click', 'bounce')")
):
    """Retrieve stored SendGrid events with optional filtering."""
    try:
        events = event_manager.get_events(limit=limit, event_type=event_type)
        return {
            "status": "success",
            "count": len(events),
            "events": events
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving events: {str(e)}")


@app.get(
    "/sendgrid/events/email/{email}",
    tags=["SendGrid Events"],
    summary="Get events for specific email",
    description="""
    Retrieve SendGrid webhook events for a specific email address.
    
    **Path Parameters:**
    - `email`: Email address to filter events by
    
    **Query Parameters:**
    - `limit`: Maximum number of events to return (default: 100)
    
    **Example:**
    `GET /sendgrid/events/email/user@example.com?limit=50`
    """,
    responses={
        200: {"description": "Events retrieved successfully"},
        500: {"description": "Server error"}
    }
)
async def get_sendgrid_events_by_email(
    email: str,
    limit: int = Query(100, description="Maximum number of events to return", ge=1, le=1000)
):
    """Retrieve SendGrid webhook events for a specific email address."""
    try:
        events = event_manager.get_events_by_email(email, limit=limit)
        return {
            "status": "success",
            "count": len(events),
            "email": email,
            "events": events
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving events: {str(e)}")


@app.get(
    "/sendgrid/events/stats",
    tags=["SendGrid Events"],
    summary="Get event statistics",
    description="""
    Get statistics about stored SendGrid webhook events.
    
    **Example Response:**
    ```json
    {
      "status": "success",
      "stats": {
        "total_events": 150,
        "by_type": {
          "open": 80,
          "click": 50,
          "bounce": 20
        },
        "oldest_timestamp": 1234567890,
        "newest_timestamp": 1234567900
      }
    }
    ```
    """,
    responses={
        200: {"description": "Statistics retrieved successfully"},
        500: {"description": "Server error"}
    }
)
async def get_sendgrid_event_stats():
    """Get statistics about stored SendGrid webhook events."""
    try:
        stats = event_manager.get_event_stats()
        return {
            "status": "success",
            "stats": stats
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving event stats: {str(e)}")


@app.delete(
    "/sendgrid/events",
    tags=["SendGrid Events"],
    summary="Clear stored events",
    description="""
    Clear all stored SendGrid events or events of a specific type.
    
    **Query Parameters:**
    - `event_type`: Optional - only clear events of this type (e.g., 'bounce')
    
    **Example:**
    - `DELETE /sendgrid/events` - Clear all events
    - `DELETE /sendgrid/events?event_type=bounce` - Clear only bounce events
    """,
    responses={
        200: {"description": "Events cleared successfully"},
        500: {"description": "Server error"}
    }
)
async def clear_sendgrid_events(
    event_type: Optional[str] = Query(None, description="Optional: only clear events of this type")
):
    """Clear all stored SendGrid events or events of a specific type."""
    try:
        if event_type:
            count = event_manager.clear_events_by_type(event_type)
        else:
            count = event_manager.clear_events()
        return {
            "status": "success",
            "cleared": count,
            "message": f"Cleared {count} events" + (f" of type '{event_type}'" if event_type else "")
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error clearing events: {str(e)}")


@app.get(
    "/marketo/health",
    tags=["Marketo"],
    summary="Marketo connection health check",
    description="""
    Check if Marketo credentials are configured and connection is working.
    
    **Example Response:**
    ```json
    {
      "status": "success",
      "marketo_configured": true,
      "message": "Marketo connection successful"
    }
    ```
    """,
    responses={
        200: {"description": "Health check completed"},
        500: {"description": "Server error"}
    }
)
async def marketo_health():
    """Check Marketo connection health."""
    try:
        from .core.marketo_client import get_marketo_client_from_env
        client = get_marketo_client_from_env()
        # Try to make a simple request to verify connection
        client.request("/rest/v1/leads.json", "GET", params={"filterType": "email", "filterValues": "nonexistent@example.com", "fields": "id"})
        return {
            "status": "success",
            "marketo_configured": True,
            "message": "Marketo connection successful"
        }
    except Exception as e:
        return {
            "status": "error",
            "marketo_configured": False,
            "message": str(e)
        }
