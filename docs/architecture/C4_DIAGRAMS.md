# System Architecture & C4 Diagrams

This document is automatically generated and updated by `scripts/generate_c4_diagram.py`.

---

## 1. System Context Diagram (Level 1)

High-level view of Marketing OS and its external boundary actors.

```mermaid
C4Context
    title System Context Diagram for Marketing OS

    Person(user, "Marketing Specialist / Admin", "Interacts via Natural Language Chat UI or REST API.")
    System(marketing_os, "Marketing OS", "Unified MCP Server & AI Chat Agent for SendGrid + Marketo automation.")

    System_Ext(sendgrid, "SendGrid API", "Email delivery, status, and event webhooks.")
    System_Ext(marketo, "Marketo API", "Lead management, campaign triggers, and analytics.")
    System_Ext(llm, "LLM Provider (OpenAI/Gemini)", "Natural language intent classification and tool execution.")

    Rel(user, marketing_os, "Uses", "HTTP / REST / Web UI")
    Rel(marketing_os, sendgrid, "Sends emails & fetches stats", "HTTPS / REST")
    Rel(marketing_os, marketo, "Syncs leads & campaigns", "HTTPS / REST")
    Rel(marketing_os, llm, "Processes prompts & intents", "HTTPS / REST")
```

---

## 2. Container Diagram (Level 2)

Containers and deployable units within Marketing OS.

```mermaid
C4Container
    title Container Diagram for Marketing OS

    Person(user, "User / API Client", "Accesses Web Interface or REST/MCP Endpoints.")

    System_Boundary(marketing_os_boundary, "Marketing OS System") {
        Container(web_app, "FastAPI Web & MCP Server", "Python / FastAPI", "Exposes REST endpoints, Chat UI static files, and MCP protocol.")
        Container(chat_agent, "AI Chat Agent Engine", "Python", "Classifies user intent, constructs tools context, and executes actions.")
        ContainerDb(database, "Database", "PostgreSQL / SQLite", "Persists email events, lead records, campaigns, and execution logs.")
        Container(cli, "CLI Utility", "Python / Click", "Command-line tool for triggering marketing tasks and sync operations.")
    }

    System_Ext(sendgrid, "SendGrid", "Email Delivery Service")
    System_Ext(marketo, "Marketo", "Marketing Automation Platform")

    Rel(user, web_app, "HTTP Requests", "Port 4000")
    Rel(user, cli, "Runs CLI commands", "Shell")
    Rel(web_app, chat_agent, "Delegates chat & intent processing", "In-Process Call")
    Rel(chat_agent, database, "Reads / Writes state & logs", "SQLAlchemy ORM")
    Rel(web_app, database, "Persists webhook events & metrics", "SQLAlchemy ORM")
    Rel(chat_agent, sendgrid, "Executes email tools", "HTTPS")
    Rel(chat_agent, marketo, "Executes lead/campaign tools", "HTTPS")
```

---

## 3. Component Diagram (Level 3)

Internal components of the FastAPI Web & MCP Server application container.

```mermaid
C4Component
    title Component Diagram for Marketing OS Application

    Container_Boundary(app_boundary, "FastAPI / MCP Server Application") {
        Component(server, "Server Routes & MCP Handlers", "FastAPI (`server.py`)", "Endpoints: GET /, GET /chat, GET /ui, GET /health, GET /health/detailed, GET /sentry-debug")
        Component(chat_engine, "Chat Agent Engine", "Python (`chat_agent/`)", "Natural language parsing, intent router, tool dispatch.")
        Component(tools_layer, "Integration Tools", "Python (`tools/`)", "Available integrations: marketo_tools, sendgrid_email")
        Component(models_layer, "Data Layer & ORM", "SQLAlchemy (`models/`)", "Entities: SendGridEmailRequest, SendGridEmailActivityRequest, SendGridStatsRequest, SendGridSuppressionRequest, SendGridContactsRequest, SendGridEvent, SendGridWebhookPayload, SendGridEventResponse")
        Component(health_monitor, "Health Monitoring Module", "Python (`health/`)", "Performs readiness, liveness, and system checks.")
    }

    System_Ext(sendgrid_api, "SendGrid REST API", "External")
    System_Ext(marketo_api, "Marketo REST API", "External")
    ContainerDb(db, "Database (PostgreSQL / SQLite)", "Database")

    Rel(server, chat_engine, "Dispatches /chat requests")
    Rel(server, health_monitor, "Queries /health")
    Rel(chat_engine, tools_layer, "Invokes relevant marketing tools")
    Rel(tools_layer, sendgrid_api, "Makes API calls")
    Rel(tools_layer, marketo_api, "Makes API calls")
    Rel(tools_layer, models_layer, "Reads/Writes records")
    Rel(models_layer, db, "SQL Queries")
```

---

*Last automatically generated on code change.*
