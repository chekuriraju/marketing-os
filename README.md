# marketing-os

Unified MCP server for SendGrid + Marketo (Iteration 1: SendGrid only).

## Prerequisites

- Python 3.9+
- A [SendGrid](https://sendgrid.com) account with a **verified Sender Identity**
- Your `SENDGRID_API_KEY` from the SendGrid dashboard

## Setup

```bash
cd marketing-os
pip install -e .
```

## Run Locally

```bash
export SENDGRID_API_KEY="your-sendgrid-api-key-here"
uvicorn marketing_os.server:app --host 0.0.0.0 --port 4000
```

You can also configure SendGrid to post real-time events to:

```bash
http://localhost:4000/sendgrid/webhook
```

Health check:

```bash
curl http://localhost:4000/
# {"status":"ok","message":"marketing-os MCP server running"}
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

| Field | Type | Required | Description |
|---|---|---|---|
| `to` | string | ✅ | Recipient email address |
| `from` | string | ✅ | Sender email (must be verified in SendGrid) |
| `subject` | string | ✅ | Email subject line |
| `html` | string | ✅ | HTML body of the email |
| `text` | string | ❌ | Plain text body (optional fallback) |

**Success response:**

```json
{"status": "success", "message": "Email sent"}
```

**Error response:**

```json
{"status": "error", "message": "SENDGRID_API_KEY not set"}
```

## Notes

- The `from` address **must** be a verified Sender Identity in your SendGrid account.
  See: https://sendgrid.com/docs/for-developers/sending-email/sender-identity/
- Never commit your `SENDGRID_API_KEY` to version control. Use environment variables or a `.env` file.
