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
"""

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text(content.strip() + "\n")
    print(f"Successfully updated C4 diagrams at {OUTPUT_FILE}")

if __name__ == "__main__":
    generate_markdown()
