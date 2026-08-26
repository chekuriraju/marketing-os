# System Architecture & C4 Diagrams

This document is automatically generated and updated by `scripts/generate_c4_diagram.py`.

---

## 1. System Context Diagram (Level 1)

High-level view of Marketing OS and external systems.

```mermaid
graph TD
    User["👤 Marketing Specialist / Admin<br/><i>(Interacts via Chat UI or REST API)</i>"]

    subgraph SystemBoundary [" 🟢 Marketing OS System "]
        MOS["<b>Marketing OS</b><br/>Unified MCP Server & AI Chat Agent"]
    end

    SendGrid["📧 <b>SendGrid API</b><br/>Email Delivery & Webhooks"]
    Marketo["📊 <b>Marketo API</b><br/>Leads & Campaigns"]
    LLM["🧠 <b>LLM Provider</b><br/>OpenAI / Gemini"]

    User -->|"Uses Web UI & REST"| MOS
    MOS -->|"Send Emails & Stats"| SendGrid
    MOS -->|"Sync Leads & Campaigns"| Marketo
    MOS -->|"Process Prompts & Intents"| LLM
```

---

## 2. Container Diagram (Level 2)

Deployable units and containers within Marketing OS.

```mermaid
graph TD
    User["👤 User / API Client"]

    subgraph AppBoundary [" 📦 Marketing OS Container Boundary "]
        direction TB
        WebApp["🌐 <b>FastAPI Web & MCP Server</b><br/>REST Endpoints & Chat UI"]
        ChatAgent["🤖 <b>AI Chat Engine</b><br/>Intent Routing & Tools Dispatch"]
        DB[( "🗄️ <b>Database</b><br/>PostgreSQL / SQLite" )]
        CLI["💻 <b>CLI Utility</b><br/>Command Line Tasks"]
    end

    SendGrid["📧 SendGrid API"]
    Marketo["📊 Marketo API"]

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
graph TD
    subgraph ServerBoundary [" ⚙️ FastAPI Application Components "]
        direction TB
        Server["<b>Server Routes & MCP Handlers</b><br/><code>server.py</code><br/>-------------------<br/>• GET /<br/>• GET /chat<br/>• GET /ui<br/>• GET /health<br/>• GET /health/detailed<br/>• GET /sentry-debug"]
        ChatEngine["<b>Chat Agent Engine</b><br/><code>chat_agent/</code><br/>Intent Parser & Router"]
        Tools["<b>Integration Tools</b><br/><code>tools/</code><br/>-------------------<br/>• marketo_tools<br/>• sendgrid_email"]
        DataLayer["<b>Data Layer & ORM</b><br/><code>models/</code><br/>-------------------<br/>• SendGridEmailRequest<br/>• SendGridEmailActivityRequest<br/>• SendGridStatsRequest<br/>• SendGridSuppressionRequest<br/>• SendGridContactsRequest<br/>• SendGridEvent"]
        Health["<b>Health Monitor</b><br/><code>health/</code><br/>System Checks"]
    end

    ExtSendGrid["📧 SendGrid API"]
    ExtMarketo["📊 Marketo API"]
    Database[("🗄️ Database")]

    Server -->|"Dispatches /chat"| ChatEngine
    Server -->|"Queries Status"| Health
    ChatEngine -->|"Invokes Tools"| Tools
    Tools -->|"Calls REST API"| ExtSendGrid
    Tools -->|"Calls REST API"| ExtMarketo
    Tools -->|"Reads / Writes"| DataLayer
    DataLayer -->|"SQL Queries"| Database
```

---

*Last automatically generated on code change.*
