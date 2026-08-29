# marketing-os

Unified MCP server for SendGrid + Marketo with persistent database storage and AI-powered chat agent.

## Features

- **SendGrid Integration**: Email sending, activity tracking, statistics, and webhook processing
- **Marketo Integration**: Lead management, campaigns, and marketing automation
- **Database Layer**: Persistent storage for events, leads, campaigns, and activities
- **Chat Agent**: Natural language interface for marketing task execution
- **MCP Server**: Model Context Protocol for AI agent integration
- **Health Monitoring**: Comprehensive health checks for all components
- **Architecture & C4 Diagrams**: Auto-updating interactive C4 diagrams in [`docs/architecture/C4_DIAGRAMS.md`](docs/architecture/C4_DIAGRAMS.md)
- **Archify Architecture & Diagrams**: Auto-updating interactive visual architecture in [`docs/architecture/ARCHIFY.md`](docs/architecture/ARCHIFY.md) and [`docs/architecture/archify.html`](docs/architecture/archify.html)

## Quick Start

```bash
# Install dependencies
pip install -e .

# Configure environment
cp .env.example .env
# Edit .env with your API keys

# Start the server
uvicorn marketing_os.server:app --host 0.0.0.0 --port 4000

# Access the chat interface
# Open http://localhost:4000/chat in your browser
```

## Chat Agent

The chat agent provides a natural language interface for marketing tasks:

### Access the Chat Interface
- **Web Interface**: `http://localhost:4000/chat`
- **API Endpoint**: `POST /chat/`
- **API Documentation**: `http://localhost:4000/docs`

### Example Commands
- "What can you do?" - Shows available intents
- "Show event statistics" - Retrieves email event stats from database
- "Find lead for user@example.com" - Look up lead information
- "Create lead for new@example.com" - Create new lead
- "Status check" - System health status
- "List all campaigns" - Retrieve marketing campaigns

### API Usage
```bash
curl -X POST http://localhost:4000/chat/ \
  -H "Content-Type: application/json" \
  -d '{"message": "Show event statistics"}'
```

### Supported Intents
- **SendGrid**: Send email, get stats, get activity
- **Marketo**: Get lead, create lead, get campaigns
- **Database**: Get events, get event statistics
- **System**: Help, status check

## Prerequisites

- Python 3.9+
- A [SendGrid](https://sendgrid.com) account with a **verified Sender Identity**
- Your `SENDGRID_API_KEY` from the SendGrid dashboard
- PostgreSQL database (optional - SQLite fallback for development)

## Setup

```bash
cd marketing_os
pip install -e .
```

## Database Configuration

The application supports both PostgreSQL (recommended for production) and SQLite (for development).

### Option 1: PostgreSQL (Recommended for Production)

Set the `DATABASE_URL` environment variable:

```bash
export DATABASE_URL="postgresql://user:password@localhost:5432/marketing_os"
```

Or configure individual components:

```bash
export DB_HOST=localhost
export DB_PORT=5432
export DB_NAME=marketing_os
export DB_USER=postgres
export DB_PASSWORD=your_password
```

### Option 2: SQLite (Development)

If no PostgreSQL configuration is provided, the application will automatically use SQLite:

```bash
export SQLITE_DB_PATH="./marketing_os.db"
# Or let it default to ./marketing_os.db
```

### Database Initialization

The database tables are automatically created on application startup. For production use, you may want to run migrations manually:

```bash
# Generate migration files (when schema changes)
alembic revision --autogenerate -m "description of changes"

# Apply migrations
alembic upgrade head
```

## Run Locally

```bash
export SENDGRID_API_KEY="your-sendgrid-api-key-here"
# Optional: configure database
export DATABASE_URL="postgresql://user:password@localhost:5432/marketing_os"
uvicorn marketing_os.server:app --host 0.0.0.0 --port 4000
```

You can also configure SendGrid to post real-time events to:

```bash
http://localhost:4000/sendgrid/webhook
```

Health check:

```bash
curl http://localhost:4000/
# {"status":"ok","message":"marketing-os MCP server running", "version":"2.1.0"}
```

Detailed health check (includes database status):

```bash
curl http://localhost:4000/health/detailed
# {"status":"healthy","components":{"sendgrid":{...},"marketo":{...},"database":{...}}}
```

## API — POST /mcp

All tool calls go through a single endpoint: `POST /mcp`. This supports Claude-style tool execution by using `type: "list_tools"` to discover available tools and `type: "call_tool"` to execute a selected tool.

### SendGrid tools

The following SendGrid tools are available:

- `sendgrid_send_email` — send an email through SendGrid.
- `sendgrid_get_email_activity` — query SendGrid email activity records for opens, clicks, bounces, spam reports, and delivery events.
- `sendgrid_get_stats` — fetch aggregate SendGrid statistics.
- `sendgrid_get_suppressions` — fetch suppression records such as bounces, blocks, spam reports, and unsubscribes.
- `sendgrid_list_contacts` — list SendGrid marketing contacts.

### `sendgrid_send_email`

Send an email via SendGrid.

**Request:**

```bash
curl -X POST http://localhost:4000/mcp \
  -H "Content-Type: application/json" \
  -d '{
    "type": "call_tool",
    "tool": "sendgrid_send_email",
    "arguments": {
      "to": "recipient@example.com",
      "from": "verified-sender@example.com",
      "subject": "Hello from MCP",
      "html": "<h1>This works!</h1>"
    }
  }'
```

**Arguments:**

|| Field | Type | Required | Description |
||---|---|---|---|
|| `to` | string | ✅ | Recipient email address |
|| `from` | string | ✅ | Sender email (must be verified in SendGrid) |
|| `subject` | string | ✅ | Email subject line |
|| `html` | string | ✅ | HTML body of the email |
|| `text` | string | ❌ | Plain text body (optional fallback) |

**Success response:**

```json
{"status": "success", "message": "Email sent"}
```

**Error response:**

```json
{"status": "error", "message": "SENDGRID_API_KEY not set"}
```

## System Architecture & Diagrams

Marketing OS maintains two automated, continuously synchronized architecture visualization models:

1. **Archify Interactive Architecture**:
   - Comprehensive interactive diagram with dark/light themes, zoom/pan navigation, source code traceability, and route inspection.
   - **Interactive HTML Viewer**: [`docs/architecture/archify.html`](docs/architecture/archify.html)
   - **Architecture Reference Doc**: [`docs/architecture/ARCHIFY.md`](docs/architecture/ARCHIFY.md)
   - **Typed IR Specification**: [`docs/architecture/marketing_os.architecture.json`](docs/architecture/marketing_os.architecture.json)
   - Auto-updated by `.github/workflows/archify-diagram.yml`

2. **C4 Architecture Diagrams**:
   - System Context (Level 1), Container (Level 2), and Component (Level 3) Mermaid diagrams in [`docs/architecture/C4_DIAGRAMS.md`](docs/architecture/C4_DIAGRAMS.md).
   - Auto-updated by `.github/workflows/c4-diagram.yml`

## Deployment

### Render Deployment
The application includes a `render.yaml` configuration file for easy deployment to Render:

1. Push your code to a Git repository
2. Go to [render.com](https://render.com) and create a new Web Service
3. Connect your repository - Render will auto-detect the configuration
4. Configure environment variables in the Render dashboard
5. Deploy!

### Fly.io Deployment
Alternative deployment using Fly.io with the included `fly.toml` configuration:

```bash
fly deploy
```

### Environment Variables for Production
```bash
SENDGRID_API_KEY=your_sendgrid_api_key
SENDGRID_FROM_EMAIL=noreply@yourdomain.com
DATABASE_URL=postgresql://user:password@host:5432/dbname
MARKETO_BASE_URL=https://your-instance.rest.marketo.com
MARKETO_CLIENT_ID=your_client_id
MARKETO_CLIENT_SECRET=your_client_secret
```

For detailed deployment instructions, see [DEPLOYMENT.md](DEPLOYMENT.md).

## Database Features

The application now includes persistent storage for:

- **Email Events**: All SendGrid webhook events (opens, clicks, bounces, etc.) are stored in the database
- **Campaigns**: Marketing campaign management and tracking
- **Leads**: Unified lead storage across SendGrid and Marketo
- **Lead Activities**: Tracking of lead interactions and engagement

### Event Storage Configuration

Control whether events are stored in the database using:

```bash
export USE_DATABASE_FOR_EVENTS=true  # default: true
```

When set to `false`, events will be stored in-memory (not recommended for production).

## Notes

- The `from` address **must** be a verified Sender Identity in your SendGrid account.
  See: https://sendgrid.com/docs/for-developers/sending-email/sender-identity/
- Never commit your `SENDGRID_API_KEY` or database credentials to version control. Use environment variables or a `.env` file.
- For production deployment, use PostgreSQL with proper connection pooling and security measures.
- The application will gracefully fallback to in-memory storage if the database is unavailable.
- The chat agent requires database connectivity for event statistics and campaign management.
- Health checks are available at `/health` (basic) and `/health/detailed` (comprehensive).

## Version History

- **v2.2.0**: Added AI-powered chat agent with natural language interface
- **v2.1.0**: Added persistent database layer for events, leads, and campaigns
- **v2.0.0**: Enhanced MCP router and Marketo integration
- **v1.0.0**: Initial release with SendGrid integration