import os
import logging
from pathlib import Path
from typing import Optional, List, Dict, Any
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException, Query, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, Response
import time
import threading
from collections import defaultdict

from . import logging_config
from .auth import require_api_key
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

# In-process metrics store
_metrics: dict = {
    "requests_total": defaultdict(int),       # key: "METHOD /path STATUS"
    "request_duration_ms": defaultdict(list),  # key: "/path" -> [ms, ...]
    "start_time": time.time(),
}
_metrics_lock = threading.Lock()

# Setup Sentry Application Monitoring
sentry_dsn = os.environ.get("SENTRY_DSN")
if sentry_dsn:
    import sentry_sdk
    from sentry_sdk.integrations.fastapi import FastApiIntegration
    from sentry_sdk.integrations.starlette import StarletteIntegration
    from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration

    from sentry_sdk.integrations.logging import LoggingIntegration

    sentry_sdk.init(
        dsn=sentry_dsn,
        environment=os.environ.get("APP_ENV", "development"),
        traces_sample_rate=float(os.environ.get("SENTRY_TRACES_SAMPLE_RATE", "1.0")),
        profiles_sample_rate=float(os.environ.get("SENTRY_PROFILES_SAMPLE_RATE", "1.0")),
        send_default_pii=False,  # Do not send Personally Identifiable Information (IPs, cookies, headers)
        auto_session_tracking=False,  # GlitchTip does not support sessions
        debug=True,  # Enable debug logging
        integrations=[
            StarletteIntegration(transaction_style="endpoint"),
            FastApiIntegration(),
            SqlalchemyIntegration(),
            LoggingIntegration(level=logging.INFO, event_level=logging.ERROR),
        ],
    )

    logger.info("Sentry monitoring initialized successfully")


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
    version="2.2.1",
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

    with _metrics_lock:
        key = f"{request.method} {request.url.path} {response.status_code}"
        _metrics["requests_total"][key] += 1
        _metrics["request_duration_ms"][request.url.path].append(duration_ms)

    return response

@app.get("/", tags=["General"])
def root():
    """Root endpoint - API health check."""
    return {"status": "ok", "message": "marketing-os MCP server running", "version": "2.2.0"}

@app.get("/chat", tags=["Chat Agent"])
def serve_chat_interface():
    """Serve the chat interface HTML page."""
    chat_html = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Marketing OS Chat Agent</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; display: flex; justify-content: center; align-items: center; padding: 20px; }
        .chat-container { background: white; border-radius: 20px; box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3); width: 100%; max-width: 600px; height: 700px; display: flex; flex-direction: column; overflow: hidden; }
        .chat-header { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 20px; text-align: center; }
        .chat-header h1 { font-size: 24px; margin-bottom: 5px; }
        .chat-header p { font-size: 14px; opacity: 0.9; }
        .chat-messages { flex: 1; padding: 20px; overflow-y: auto; background: #f8f9fa; }
        .message { margin-bottom: 15px; max-width: 80%; padding: 12px 16px; border-radius: 18px; line-height: 1.4; word-wrap: break-word; }
        .message.user { background: #667eea; color: white; margin-left: auto; border-bottom-right-radius: 4px; }
        .message.agent { background: white; color: #333; border: 1px solid #e0e0e0; border-bottom-left-radius: 4px; }
        .chat-input { padding: 20px; background: white; border-top: 1px solid #e0e0e0; }
        .input-container { display: flex; gap: 10px; }
        .chat-input input { flex: 1; padding: 12px 16px; border: 2px solid #e0e0e0; border-radius: 25px; font-size: 16px; outline: none; transition: border-color 0.3s; }
        .chat-input input:focus { border-color: #667eea; }
        .chat-input button { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; border: none; padding: 12px 24px; border-radius: 25px; font-size: 16px; cursor: pointer; transition: transform 0.2s, box-shadow 0.2s; }
        .chat-input button:hover { transform: translateY(-2px); box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4); }
        .chat-input button:disabled { opacity: 0.6; cursor: not-allowed; transform: none; }
        .loading { display: inline-block; width: 20px; height: 20px; border: 2px solid #f3f3f3; border-top: 2px solid #667eea; border-radius: 50%; animation: spin 1s linear infinite; }
        @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }
        .suggestions { padding: 10px 20px; background: #f8f9fa; border-top: 1px solid #e0e0e0; }
        .suggestion-btn { background: white; border: 1px solid #e0e0e0; padding: 6px 12px; border-radius: 15px; font-size: 12px; cursor: pointer; margin-right: 8px; margin-bottom: 8px; transition: all 0.2s; }
        .suggestion-btn:hover { background: #667eea; color: white; border-color: #667eea; }
    </style>
</head>
<body>
    <div class="chat-container">
        <div class="chat-header">
            <h1>🤖 Marketing OS Chat Agent</h1>
            <p>Natural language marketing assistant</p>
        </div>
        <div class="chat-messages" id="chatMessages">
            <div class="message agent">
                Hello! I'm your marketing assistant. I can help you with email campaigns, analytics, lead management, and more. Try asking me to "Show email statistics" or "Get event stats"!
            </div>
        </div>
        <div class="suggestions" id="suggestions">
            <button class="suggestion-btn" onclick="sendSuggestion('Show email statistics')">Show email statistics</button>
            <button class="suggestion-btn" onclick="sendSuggestion('Get event stats')">Get event stats</button>
            <button class="suggestion-btn" onclick="sendSuggestion('What can you do?')">What can you do?</button>
            <button class="suggestion-btn" onclick="sendSuggestion('Status check')">Status check</button>
        </div>
        <div class="chat-input">
            <div class="input-container">
                <input type="text" id="messageInput" placeholder="Ask me about marketing tasks..." onkeypress="handleKeyPress(event)">
                <button id="sendButton" onclick="sendMessage()">Send</button>
            </div>
        </div>
    </div>
    <script>
        const API_URL = '/chat/api/';
        function handleKeyPress(event) { if (event.key === 'Enter') sendMessage(); }
        function sendSuggestion(text) { document.getElementById('messageInput').value = text; sendMessage(); }
        
        function formatResultData(result) {
            let formatted = '';
            
            // Handle supported intents
            if (result.supported_intents) {
                formatted += '<br><br><strong>Supported intents:</strong><br>';
                result.supported_intents.forEach(intent => {
                    formatted += '• ' + intent + '<br>';
                });
            }

            // Handle total_count for SendGrid stats (show before stats for better UX)
            if (result.total_count !== undefined) {
                formatted += '<br><strong>Total available: ' + result.total_count + ' data points</strong><br>';
            }

            // Handle statistics (both nested and direct formats)
            if (result.stats) {
                formatted += '<br><br><strong>Statistics:</strong><br>';
                if (result.stats.total_events !== undefined) {
                    formatted += 'Total events: ' + result.stats.total_events + '<br>';
                }
                if (result.stats.by_type) {
                    formatted += 'By type:<br>';
                    for (const [type, count] of Object.entries(result.stats.by_type)) {
                        formatted += '  - ' + type + ': ' + count + '<br>';
                    }
                }
                if (Array.isArray(result.stats)) {
                    formatted += 'Data points: ' + result.stats.length + '<br>';
                    // Show first few data points
                    if (result.stats.length > 0) {
                        formatted += '<br><strong>Sample data:</strong><br>';
                        result.stats.slice(0, 3).forEach((point, idx) => {
                            formatted += `  ${idx + 1}. ` + JSON.stringify(point).substring(0, 100) + '...<br>';
                        });
                        if (result.stats.length > 3) {
                            formatted += `  ... and ${result.stats.length - 3} more data points<br>`;
                        }
                    }
                }
            } else if (result.total_events !== undefined) {
                // Handle direct event stats format
                formatted += '<br><br><strong>Statistics:</strong><br>';
                formatted += 'Total events: ' + result.total_events + '<br>';
                if (result.by_type) {
                    formatted += 'By type:<br>';
                    for (const [type, count] of Object.entries(result.by_type)) {
                        formatted += '  - ' + type + ': ' + count + '<br>';
                    }
                }
                if (result.oldest_timestamp) {
                    formatted += 'Oldest event: ' + new Date(result.oldest_timestamp * 1000).toLocaleString() + '<br>';
                }
                if (result.newest_timestamp) {
                    formatted += 'Newest event: ' + new Date(result.newest_timestamp * 1000).toLocaleString() + '<br>';
                }
            }
            
            // Handle events
            if (result.events) {
                const email = result.email ? ' for ' + result.email : '';
                formatted += '<br><br><strong>Recent Events' + email + ' (' + result.count + '):</strong><br>';
                result.events.slice(0, 5).forEach(event => {
                    const timestamp = event.timestamp ? new Date(event.timestamp * 1000).toLocaleString() : 'Unknown time';
                    formatted += '• ' + event.event_type + ' - ' + timestamp + '<br>';
                });
                if (result.count > 5) {
                    formatted += '... and ' + (result.count - 5) + ' more<br>';
                }
            }
            
            // Handle system status
            if (result.status && result.components) {
                formatted += '<br><br><strong>System Status:</strong><br>';
                formatted += 'Overall: ' + result.status + '<br>';
                formatted += 'Components:<br>';
                for (const [component, status] of Object.entries(result.components)) {
                    formatted += '  - ' + component + ': ' + status.status + '<br>';
                }
            }
            
            // Handle activity (SendGrid email activity: list of message dicts)
            if (result.activity) {
                formatted += '<br><br><strong>Email Activity (' + result.count + '):</strong><br>';
                result.activity.slice(0, 5).forEach(activity => {
                    const time = activity.last_event_time || activity.last_eventTime || '';
                    const timeStr = time ? new Date(time).toLocaleString() : 'unknown time';
                    const subject = activity.subject || '(no subject)';
                    const toEmail = activity.to_email || '';
                    const status = activity.status || '';
                    const opens = activity.opens_count !== undefined ? activity.opens_count : null;
                    const clicks = activity.clicks_count !== undefined ? activity.clicks_count : null;
                    let line = '• ' + subject + ' — ' + status + ' — ' + timeStr;
                    if (toEmail) line += ' — to: ' + toEmail;
                    if (opens !== null || clicks !== null) {
                        const eng = [];
                        if (opens !== null) eng.push(opens + ' open' + (opens === 1 ? '' : 's'));
                        if (clicks !== null) eng.push(clicks + ' click' + (clicks === 1 ? '' : 's'));
                        line += ' (' + eng.join(', ') + ')';
                    }
                    formatted += line + '<br>';
                });
                if (result.count > 5) {
                    formatted += '... and ' + (result.count - 5) + ' more<br>';
                }
            }

            // Handle notes
            if (result.note) {
                formatted += '<br><br><em>Note: ' + result.note + '</em>';
            }
            
            // Handle suppressions
            if (result.suppressions) {
                formatted += '<br><br><strong>Suppression Records (' + result.count + '):</strong><br>';
                result.suppressions.slice(0, 5).forEach(suppression => {
                    formatted += '• ' + JSON.stringify(suppression).substring(0, 100) + '...<br>';
                });
            }
            
            // Handle lead information
            if (result.email && result.note) {
                formatted += '<br><br><strong>Lead Information:</strong><br>';
                formatted += 'Email: ' + result.email + '<br>';
                formatted += 'Note: ' + result.note + '<br>';
            }
            
            return formatted;
        }
        async function sendMessage() {
            const input = document.getElementById('messageInput');
            const button = document.getElementById('sendButton');
            const message = input.value.trim();
            if (!message) return;
            addMessage(message, 'user');
            input.value = '';
            button.disabled = true;
            button.innerHTML = '<span class="loading"></span>';
            try {
                const response = await fetch(API_URL, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ message: message }) });
                const data = await response.json();
                let agentMessage = data.message;
                
                // Format and append result data if available
                if (data.result) {
                    agentMessage += formatResultData(data.result);
                }

                addMessage(agentMessage, 'agent');
            } catch (error) {
                addMessage('Sorry, I encountered an error. Please try again.', 'agent');
                console.error('Error:', error);
            } finally {
                button.disabled = false;
                button.textContent = 'Send';
                input.focus();
            }
        }
        function addMessage(text, type, intent = null, confidence = null) {
            const messagesDiv = document.getElementById('chatMessages');
            const messageDiv = document.createElement('div');
            messageDiv.className = `message ${type}`;
            let content = text;
            // Don't show intent/confidence to users - this is debugging information
            messageDiv.innerHTML = content;
            messagesDiv.appendChild(messageDiv);
            messagesDiv.scrollTop = messagesDiv.scrollHeight;
        }
        document.getElementById('messageInput').focus();
    </script>
</body>
</html>
"""
    response = Response(content=chat_html, media_type="text/html")
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response

@app.get("/ui", tags=["Chat Agent"])
def ui_redirect():
    """Redirect to chat interface."""
    from fastapi.responses import RedirectResponse
    return RedirectResponse(url="/chat")

@app.get("/archify.html", tags=["Architecture"], response_class=HTMLResponse)
@app.get("/architecture", tags=["Architecture"], response_class=HTMLResponse)
def serve_archify_diagram():
    """Serve the interactive Archify architecture diagram."""
    archify_path = Path(__file__).parent.parent / "docs" / "architecture" / "archify.html"
    if archify_path.exists():
        return HTMLResponse(content=archify_path.read_text(), status_code=200)
    return HTMLResponse(
        content="<h1>Architecture diagram not found. Please run scripts/generate_archify_diagram.py</h1>",
        status_code=404
    )

@app.get("/metrics", tags=["Monitoring"], summary="Application runtime metrics")
def get_metrics():
    """Expose in-process counters: request counts, latency summaries, uptime."""
    with _metrics_lock:
        latency = {}
        for path, ms_list in _metrics["request_duration_ms"].items():
            if ms_list:
                s = sorted(ms_list)
                latency[path] = {
                    "count": len(s),
                    "avg_ms": round(sum(s) / len(s), 2),
                    "p50_ms": round(s[len(s) // 2], 2),
                    "p99_ms": round(s[min(int(len(s) * 0.99), len(s) - 1)], 2),
                }
        return {
            "uptime_seconds": round(time.time() - _metrics["start_time"], 1),
            "requests_total": dict(_metrics["requests_total"]),
            "latency_by_path": latency,
        }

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
    },
    dependencies=[Depends(require_api_key)],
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


@app.get(
    "/sendgrid/events/export",
    tags=["SendGrid Events"],
    summary="Export stored SendGrid events as CSV",
    description="""
    Stream stored SendGrid events as a CSV file for download. When the application
    uses a database backend this endpoint will paginate results and stream them to
    the client to avoid large memory usage.
    """,
    responses={
        200: {"description": "CSV file streamed successfully"},
        500: {"description": "Server error"}
    }
)
async def export_sendgrid_events(event_type: Optional[str] = Query(None, description="Optional event type to filter")):
    """Export stored SendGrid events as CSV (streamed)."""
    try:
        from .database.event_repository import EmailEventRepository
        import csv
        import io
        from fastapi.responses import StreamingResponse
        manager = event_manager

        # If using DB, stream in chunks to avoid large memory usage
        use_db = getattr(manager, "_use_database", False)
        if use_db:
            repo = EmailEventRepository()
            total = repo.get_event_count()
            chunk_size = 500

            def iter_csv():
                header = [
                    "id", "event_type", "email", "timestamp", "sg_event_id",
                    "sg_message_id", "url", "user_agent", "ip", "response",
                    "reason", "category", "processed_at", "lead_id"
                ]
                # Yield header
                out = io.StringIO()
                writer = csv.writer(out)
                writer.writerow(header)
                yield out.getvalue()
                out.truncate(0); out.seek(0)

                offset = 0
                while True:
                    rows = repo.get_events(limit=chunk_size, event_type=event_type, offset=offset)
                    if not rows:
                        break
                    out = io.StringIO()
                    writer = csv.writer(out)
                    for r in rows:
                        writer.writerow([r.get(h) for h in header])
                    yield out.getvalue()
                    offset += len(rows)

            filename = f"sendgrid_events_{int(time.time())}.csv"
            return StreamingResponse(iter_csv(), media_type="text/csv", headers={
                "Content-Disposition": f'attachment; filename="{filename}"'
            })
        else:
            # In-memory fallback: collect events and return as single CSV response
            events = manager.get_events(limit=manager.get_event_count(), event_type=event_type)
            header = [
                "id", "event_type", "email", "timestamp", "sg_event_id",
                "sg_message_id", "url", "user_agent", "ip", "response",
                "reason", "category", "processed_at", "lead_id"
            ]
            out = io.StringIO()
            writer = csv.writer(out)
            writer.writerow(header)
            for r in events:
                writer.writerow([r.get(h) for h in header])
            filename = f"sendgrid_events_{int(time.time())}.csv"
            return Response(content=out.getvalue(), media_type="text/csv", headers={
                "Content-Disposition": f'attachment; filename="{filename}"'
            })
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error exporting events: {str(e)}")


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
    },
    dependencies=[Depends(require_api_key)],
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


@app.get("/sentry-debug", tags=["Monitoring"], summary="Trigger test error for Sentry")
async def trigger_sentry_error():
    """Trigger a test error to test Sentry integration."""
    import time
    import random
    logger.info("Triggering intentional test exception for Sentry monitoring")
    # Generate a unique error message to avoid deduplication
    unique_id = random.randint(10000, 99999)
    raise RuntimeError(f"Test error #{unique_id} for Sentry monitoring at {time.time()}")

