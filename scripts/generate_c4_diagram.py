"""
Automated C4 Architecture Diagram Generator for marketing-os.
Scans marketing_os modules, database models, FastAPI routes, and tools to produce up-to-date Mermaid C4 diagrams.
"""
import ast
import os
import re
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent
MARKETING_OS_DIR = BASE_DIR / "marketing_os"
OUTPUT_FILE = BASE_DIR / "docs" / "architecture" / "C4_DIAGRAMS.md"

def extract_routes():
    routes = []
    server_file = MARKETING_OS_DIR / "server.py"
    if not server_file.exists():
        return routes
    content = server_file.read_text()
    for match in re.finditer(r'@app\.(get|post|put|delete|patch)\(["\']([^"\']+)["\']', content):
        routes.append((match.group(1).upper(), match.group(2)))
    return routes

def extract_models():
    models = []
    models_dir = MARKETING_OS_DIR / "models"
    if not models_dir.exists():
        return models
    for py_file in models_dir.glob("*.py"):
        if py_file.name == "__init__.py":
            continue
        tree = ast.parse(py_file.read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                models.append(node.name)
    return models

def extract_tools():
    tools = []
    tools_dir = MARKETING_OS_DIR / "tools"
    if not tools_dir.exists():
        return tools
    for py_file in tools_dir.glob("*.py"):
        if py_file.name == "__init__.py":
            continue
        tools.append(py_file.stem)
    return tools

def generate_markdown():
    routes = extract_routes()
    models = extract_models()
    tools = extract_tools()

    routes_summary = ", ".join([f"{r[0]} {r[1]}" for r in routes[:6]]) if routes else "API Endpoints"
    models_summary = ", ".join(models[:6]) if models else "Data Models"
    tools_summary = ", ".join(tools[:6]) if tools else "Integration Tools"

    content = f"""# System Architecture & C4 Diagrams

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
    System_Boundary(c1, "Marketing OS") {{
        Container(web_app, "FastAPI Web Server", "Python / FastAPI", "REST endpoints & Chat UI")
        Container(chat_agent, "AI Chat Engine", "Python", "Intent Routing & Tools Dispatch")
        ContainerDb(db, "Database", "PostgreSQL / SQLite", "Persists events, leads, and campaigns")
        Container(cli, "CLI Utility", "Python / Click", "Command Line Tasks")
    }}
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
    Container_Boundary(c2, "FastAPI Application") {{
        Component(server, "Server Routes", "FastAPI (`server.py`)", "{routes_summary}")
        Component(chat_engine, "Chat Engine", "Python (`chat_agent/`)", "Intent Parser & Router")
        Component(tools, "Integration Tools", "Python (`tools/`)", "{tools_summary}")
        Component(data_layer, "Data Layer", "SQLAlchemy (`models/`)", "{models_summary}")
        Component(health, "Health Monitor", "Python (`health/`)", "System Checks")
    }}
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
"""

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text(content.strip() + "\n")
    print(f"Successfully updated C4 diagrams at {OUTPUT_FILE}")

if __name__ == "__main__":
    generate_markdown()
