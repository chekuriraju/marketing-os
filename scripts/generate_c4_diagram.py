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

    routes_summary = ", ".join([f"{r[0]} {r[1]}" for r in routes[:8]]) if routes else "API Endpoints"
    models_summary = ", ".join(models[:8]) if models else "Data Models"
    tools_summary = ", ".join(tools[:8]) if tools else "Integration Tools"

    content = f"""# System Architecture & C4 Diagrams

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

    System_Boundary(marketing_os_boundary, "Marketing OS System") {{
        Container(web_app, "FastAPI Web & MCP Server", "Python / FastAPI", "Exposes REST endpoints, Chat UI static files, and MCP protocol.")
        Container(chat_agent, "AI Chat Agent Engine", "Python", "Classifies user intent, constructs tools context, and executes actions.")
        ContainerDb(database, "Database", "PostgreSQL / SQLite", "Persists email events, lead records, campaigns, and execution logs.")
        Container(cli, "CLI Utility", "Python / Click", "Command-line tool for triggering marketing tasks and sync operations.")
    }}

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

    Container_Boundary(app_boundary, "FastAPI / MCP Server Application") {{
        Component(server, "Server Routes & MCP Handlers", "FastAPI (`server.py`)", "Endpoints: {routes_summary}")
        Component(chat_engine, "Chat Agent Engine", "Python (`chat_agent/`)", "Natural language parsing, intent router, tool dispatch.")
        Component(tools_layer, "Integration Tools", "Python (`tools/`)", "Available integrations: {tools_summary}")
        Component(models_layer, "Data Layer & ORM", "SQLAlchemy (`models/`)", "Entities: {models_summary}")
        Component(health_monitor, "Health Monitoring Module", "Python (`health/`)", "Performs readiness, liveness, and system checks.")
    }}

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
"""

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text(content.strip() + "\n")
    print(f"Successfully updated C4 diagrams at {OUTPUT_FILE}")

if __name__ == "__main__":
    generate_markdown()
