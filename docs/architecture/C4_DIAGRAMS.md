# System Architecture & C4 Diagrams

This document is automatically generated and updated by `scripts/generate_c4_diagram.py`.

---

## 1. System Context Diagram (Level 1)

High-level view of Marketing OS and external systems.

```mermaid
flowchart TD
    User["User / Admin (Chat UI & REST API)"]
    MOS["Marketing OS (MCP Server & Chat Agent)"]
    SendGrid["SendGrid API (Emails & Webhooks)"]
    Marketo["Marketo API (Leads & Campaigns)"]
    LLM["LLM Provider (OpenAI / Gemini)"]

    User -->|"Uses"| MOS
    MOS -->|"Send Emails"| SendGrid
    MOS -->|"Sync Leads"| Marketo
    MOS -->|"Process Prompts"| LLM
```

---

## 2. Container Diagram (Level 2)

Deployable units and containers within Marketing OS.

```mermaid
flowchart TD
    User["User / API Client"]
    WebApp["FastAPI Web & MCP Server"]
    ChatAgent["AI Chat Engine"]
    DB[("Database - PostgreSQL / SQLite")]
    CLI["CLI Utility"]
    SendGrid["SendGrid API"]
    Marketo["Marketo API"]

    User -->|"HTTP / Port 4000"| WebApp
    User -->|"Shell Commands"| CLI
    WebApp -->|"In-Process Call"| ChatAgent
    WebApp -->|"Webhook Events"| DB
    ChatAgent -->|"Reads / Writes State"| DB
    ChatAgent -->|"HTTPS API"| SendGrid
    ChatAgent -->|"HTTPS API"| Marketo
```

---

## 3. Component Diagram (Level 3)

Internal application components inside the FastAPI Web & MCP Server.

```mermaid
flowchart TD
    Server["Server Routes & MCP Handlers (server.py)"]
    ChatEngine["Chat Agent Engine (chat_agent/)"]
    Tools["Integration Tools (tools/)"]
    DataLayer["Data Layer & ORM (models/)"]
    Health["Health Monitor (health/)"]
    ExtSendGrid["SendGrid API"]
    ExtMarketo["Marketo API"]
    Database[("Database")]

    Server -->|"Dispatches /chat"| ChatEngine
    Server -->|"Queries Status"| Health
    ChatEngine -->|"Invokes Tools"| Tools
    Tools -->|"Calls API"| ExtSendGrid
    Tools -->|"Calls API"| ExtMarketo
    Tools -->|"Reads / Writes"| DataLayer
    DataLayer -->|"SQL Queries"| Database
```

---

*Last automatically generated on code change.*
