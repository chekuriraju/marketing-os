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

    routes_summary = "<br/>".join([f"• {r[0]} {r[1]}" for r in routes[:6]]) if routes else "API Endpoints"
    models_summary = "<br/>".join([f"• {m}" for m in models[:6]]) if models else "Data Models"
    tools_summary = "<br/>".join([f"• {t}" for t in tools[:6]]) if tools else "Integration Tools"

    content = f"""# System Architecture & C4 Diagrams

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
        Server["<b>Server Routes & MCP Handlers</b><br/><code>server.py</code><br/>-------------------<br/>{routes_summary}"]
        ChatEngine["<b>Chat Agent Engine</b><br/><code>chat_agent/</code><br/>Intent Parser & Router"]
        Tools["<b>Integration Tools</b><br/><code>tools/</code><br/>-------------------<br/>{tools_summary}"]
        DataLayer["<b>Data Layer & ORM</b><br/><code>models/</code><br/>-------------------<br/>{models_summary}"]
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
"""

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text(content.strip() + "\n")
    print(f"Successfully updated C4 diagrams at {OUTPUT_FILE}")

if __name__ == "__main__":
    generate_markdown()
