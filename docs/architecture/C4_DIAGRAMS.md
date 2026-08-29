# System Architecture & C4 Diagrams

This document is automatically generated and updated by `scripts/generate_c4_diagram.py`.

> [!TIP]
> For an interactive visual architecture map with source-code tracing, see [Archify Architecture](ARCHIFY.md) and open [`archify.html`](archify.html).

---

## 1. System Context Diagram (Level 1)

High-level view of Marketing OS and external systems.

```mermaid
C4Context
    title System Context Diagram for Marketing OS
    Person(user, "User / Admin", "Interacts via Chat UI or REST API")
    System(mos, "Marketing OS", "Unified MCP Server & AI Chat Agent")
    System_Ext(sendgrid, "SendGrid API", "Email Delivery & Webhooks")
    System_Ext(marketo, "Marketo API", "Leads & Campaigns")
    System_Ext(llm, "LLM Provider", "OpenAI / Gemini")

    Rel(user, mos, "Uses Web UI & REST")
    Rel(mos, sendgrid, "Send Emails & Stats")
    Rel(mos, marketo, "Sync Leads & Campaigns")
    Rel(mos, llm, "Process Prompts & Intents")
```

---

## 2. Container Diagram (Level 2)

Deployable units and containers within Marketing OS.

```mermaid
C4Container
    title Container Diagram for Marketing OS
    Person(user, "User / API Client", "Accesses Web Interface or CLI")
    System_Boundary(c1, "Marketing OS") {
        Container(web_app, "FastAPI Web Server", "Python / FastAPI", "REST endpoints & Chat UI")
        Container(chat_agent, "AI Chat Engine", "Python", "Intent Routing & Tools Dispatch")
        ContainerDb(db, "Database", "PostgreSQL / SQLite", "Persists events, leads, and campaigns")
        Container(cli, "CLI Utility", "Python / Click", "Command Line Tasks")
    }
    System_Ext(sendgrid, "SendGrid API", "Email Service")
    System_Ext(marketo, "Marketo API", "Marketing Automation")

    Rel(user, web_app, "HTTP Requests")
    Rel(user, cli, "Runs Commands")
    Rel(web_app, chat_agent, "In-Process Call")
    Rel(web_app, db, "Webhook Events")
    Rel(chat_agent, db, "Reads / Writes")
    Rel(chat_agent, sendgrid, "HTTPS API")
    Rel(chat_agent, marketo, "HTTPS API")
```

---

## 3. Component Diagram (Level 3)

Internal application components inside the FastAPI Web & MCP Server.

```mermaid
C4Component
    title Component Diagram for Marketing OS Application
    Container_Boundary(c2, "FastAPI Application") {
        Component(server, "Server Routes", "FastAPI (`server.py`)", "GET /, GET /chat, GET /ui, GET /health, GET /health/detailed, GET /sentry-debug")
        Component(chat_engine, "Chat Engine", "Python (`chat_agent/`)", "Intent Parser & Router")
        Component(tools, "Integration Tools", "Python (`tools/`)", "marketo_tools, sendgrid_email")
        Component(data_layer, "Data Layer", "SQLAlchemy (`models/`)", "SendGridEmailRequest, SendGridEmailActivityRequest, SendGridStatsRequest, SendGridSuppressionRequest, SendGridContactsRequest, SendGridEvent")
        Component(health, "Health Monitor", "Python (`health/`)", "System Checks")
    }
    System_Ext(ext_sendgrid, "SendGrid API", "External API")
    System_Ext(ext_marketo, "Marketo API", "External API")
    ContainerDb(ext_db, "Database", "PostgreSQL / SQLite")

    Rel(server, chat_engine, "Dispatches /chat")
    Rel(server, health, "Queries Status")
    Rel(chat_engine, tools, "Invokes Tools")
    Rel(tools, ext_sendgrid, "Calls API")
    Rel(tools, ext_marketo, "Calls API")
    Rel(tools, data_layer, "Reads / Writes")
    Rel(data_layer, ext_db, "SQL Queries")
```

---

*Last automatically generated on code change.*
