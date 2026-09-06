# Archify System Architecture & Interactive Diagram

This document and associated interactive visual models are automatically generated and kept in sync with the codebase by `scripts/generate_archify_diagram.py` and the GitHub Actions workflow `.github/workflows/archify-diagram.yml`.

---

## Interactive Architecture Viewer

Open the standalone interactive viewer locally:
- **Interactive HTML Viewer**: [`docs/architecture/archify.html`](archify.html)
- **Typed Archify IR Specification**: [`docs/architecture/marketing_os.architecture.json`](marketing_os.architecture.json)

> [!TIP]
> The interactive viewer provides dark/light themes, zoom/pan navigation, source code traceability to exact line numbers, focus views, and SVG export.

---

## Architectural Breakdown

### 1. Client & Entry Surfaces
- **FastAPI Web Server** (`marketing_os/server.py`): Core application exposing REST API, Webhooks, and Chat endpoints.
- **AI Chat Web Interface** (`marketing_os/static/chat.html`): Responsive web interface for interacting with the AI marketing agent.
- **CLI Utility** (`marketing_os/cli.py`): Command-line tools for manual execution and testing.

### 2. Core Engines & Intent Routing
- **AI Chat Agent** (`marketing_os/chat_agent/agent.py`): Orchestrates natural language processing and task execution.
- **Intent Classifier** (`marketing_os/chat_agent/intents.py`): Maps user intents to SendGrid, Marketo, and Database actions (14 intents detected: `send_email`, `get_email_stats`, `get_email_activity`, `get_suppressions`, `get_lead`, `create_lead`, `get_campaigns`, `trigger_campaign`, `get_lead_activity`, `get_events`, `get_event_stats`, `get_campaign_performance`, `help`, `status`).
- **MCP Router** (`marketing_os/core/mcp_router.py` & `marketing_os/core/tool_registry.py`): Standardized Model Context Protocol handler.

### 3. Integration Tools
| Tool Module | Source Path | Tools Registered |
|:---|:---|:---|
| `marketo_tools` | [`marketing_os/tools/marketo_tools.py`](marketing_os/tools/marketo_tools.py) | 27 tools (`marketo_get_forms`, `marketo_get_form_by_id`, `marketo_clone_form`, `marketo_approve_form`...) |
| `sendgrid_email` | [`marketing_os/tools/sendgrid_email.py`](marketing_os/tools/sendgrid_email.py) | 9 tools (`sendgrid_send_email`, `sendgrid_get_email_activity`, `sendgrid_get_stats`, `sendgrid_get_suppressions`...) |

### 4. Verified API Routes
| Method | Route Path | Source Reference |
|:---|:---|:---|
| `GET` | `/` | [`marketing_os/server.py:L182`](marketing_os/server.py#L182) |
| `GET` | `/chat` | [`marketing_os/server.py:L187`](marketing_os/server.py#L187) |
| `GET` | `/ui` | [`marketing_os/server.py:L407`](marketing_os/server.py#L407) |
| `GET` | `/archify.html` | [`marketing_os/server.py:L413`](marketing_os/server.py#L413) |
| `GET` | `/architecture` | [`marketing_os/server.py:L414`](marketing_os/server.py#L414) |
| `GET` | `/metrics` | [`marketing_os/server.py:L425`](marketing_os/server.py#L425) |
| `GET` | `/health` | [`marketing_os/server.py:L445`](marketing_os/server.py#L445) |
| `GET` | `/health/detailed` | [`marketing_os/server.py:L450`](marketing_os/server.py#L450) |
| `GET` | `/sentry-debug` | [`marketing_os/server.py:L817`](marketing_os/server.py#L817) |

### 5. Persistent Data Layer (ORM Models)
| Model Name | Source Reference |
|:---|:---|
| `EmailEvent` | [`marketing_os/database/models.py:L15`](marketing_os/database/models.py#L15) |
| `Campaign` | [`marketing_os/database/models.py:L54`](marketing_os/database/models.py#L54) |
| `Lead` | [`marketing_os/database/models.py:L84`](marketing_os/database/models.py#L84) |
| `LeadActivity` | [`marketing_os/database/models.py:L128`](marketing_os/database/models.py#L128) |

---

## Continuous Synchronization in CI/CD Pipeline

Whenever changes are pushed to `main` or pull requests are opened:
1. GitHub Actions triggers `.github/workflows/archify-diagram.yml`.
2. Python executes `scripts/generate_archify_diagram.py`.
3. AST parses all routes, database models, tools, and chat intents to regenerate `marketing_os.architecture.json`, `archify.html`, and `ARCHIFY.md`.
4. Any changes are automatically committed and pushed back into the branch with `[skip ci]`.

---
*Last synchronized on: 2026-09-06 15:27:02 UTC*
