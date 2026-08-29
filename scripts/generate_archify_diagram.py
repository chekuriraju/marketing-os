"""
Automated Archify Architecture Diagram Generator for marketing-os.
Scans marketing_os FastAPI routes, database models, AI chat agent, MCP tools, and health checks
to generate typed Archify JSON IR, a self-contained interactive HTML visualization, and ARCHIFY.md.
"""
import ast
import json
import os
import re
from pathlib import Path
from datetime import datetime, timezone

BASE_DIR = Path(__file__).parent.parent
MARKETING_OS_DIR = BASE_DIR / "marketing_os"
DOCS_ARCH_DIR = BASE_DIR / "docs" / "architecture"
OUTPUT_JSON = DOCS_ARCH_DIR / "marketing_os.architecture.json"
OUTPUT_HTML = DOCS_ARCH_DIR / "archify.html"
OUTPUT_MD = DOCS_ARCH_DIR / "ARCHIFY.md"


def extract_routes():
    """Extract FastAPI routes with HTTP methods, paths, and line numbers."""
    routes = []
    server_file = MARKETING_OS_DIR / "server.py"
    if not server_file.exists():
        return routes
    
    content = server_file.read_text()
    lines = content.splitlines()
    for idx, line in enumerate(lines, 1):
        match = re.search(r'@app\.(get|post|put|delete|patch)\(["\']([^"\']+)["\']', line)
        if match:
            routes.append({
                "method": match.group(1).upper(),
                "path": match.group(2),
                "line": idx,
                "file": "marketing_os/server.py"
            })
    return routes


def extract_db_models():
    """Extract SQLAlchemy ORM models from database/models.py."""
    models = []
    models_file = MARKETING_OS_DIR / "database" / "models.py"
    if not models_file.exists():
        return models

    tree = ast.parse(models_file.read_text())
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            models.append({
                "name": node.name,
                "line": node.lineno,
                "file": "marketing_os/database/models.py"
            })
    return models


def extract_pydantic_models():
    """Extract Pydantic models from models/ directory."""
    models = []
    models_dir = MARKETING_OS_DIR / "models"
    if not models_dir.exists():
        return models

    for py_file in sorted(models_dir.glob("*.py")):
        if py_file.name == "__init__.py":
            continue
        rel_path = f"marketing_os/models/{py_file.name}"
        tree = ast.parse(py_file.read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                models.append({
                    "name": node.name,
                    "line": node.lineno,
                    "file": rel_path
                })
    return models


def extract_tools():
    """Extract MCP tool files and registered tool names."""
    tools = []
    tools_dir = MARKETING_OS_DIR / "tools"
    if not tools_dir.exists():
        return tools

    for py_file in sorted(tools_dir.glob("*.py")):
        if py_file.name == "__init__.py":
            continue
        rel_path = f"marketing_os/tools/{py_file.name}"
        content = py_file.read_text()
        tool_names = re.findall(r'(?:name=|_register_marketo_tool\(\s*registry,\s*)["\']([a-zA-Z0-9_-]+)["\']', content)
        if not tool_names:
            tree = ast.parse(content)
            tool_names = [node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and not node.name.startswith('_')]
        
        tools.append({
            "name": py_file.stem,
            "file": rel_path,
            "tools": tool_names,
            "line": 1
        })
    return tools


def extract_chat_agent_intents():
    """Extract supported intents from chat_agent/intents.py."""
    intents = []
    intents_file = MARKETING_OS_DIR / "chat_agent" / "intents.py"
    if not intents_file.exists():
        return intents
    
    tree = ast.parse(intents_file.read_text())
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name == "IntentType":
            for item in node.body:
                if isinstance(item, ast.Assign):
                    for target in item.targets:
                        if isinstance(target, ast.Name) and target.id != "UNKNOWN":
                            intents.append(target.id.lower())
    return intents


def generate_archify_ir():
    """Generate typed Archify JSON IR structure."""
    routes = extract_routes()
    db_models = extract_db_models()
    pydantic_models = extract_pydantic_models()
    tools = extract_tools()
    intents = extract_chat_agent_intents()

    routes_label = ", ".join([f"{r['method']} {r['path']}" for r in routes[:4]]) + ("..." if len(routes) > 4 else "")
    db_label = ", ".join([m["name"] for m in db_models]) if db_models else "Database Models"
    tools_label = ", ".join([t["name"] for t in tools]) if tools else "Integration Tools"

    ir = {
        "$schema": "https://raw.githubusercontent.com/tt-a1i/archify/main/schemas/architecture.schema.json",
        "schema_version": 1,
        "diagram_type": "architecture",
        "meta": {
            "title": "Marketing OS Runtime Architecture",
            "subtitle": "Unified MCP Server · SendGrid & Marketo Integration · AI Chat Agent · Persistent DB Layer",
            "output": "docs/architecture/archify.html",
            "visual_preset": "signal-flow",
            "quality_profile": "showcase",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "views": [
                {
                    "id": "runtime-dispatch",
                    "label": "Runtime & MCP Dispatch Flow",
                    "focus": ["users", "web_server", "mcp_router", "chat_agent", "tools", "database", "sendgrid_api", "marketo_api"],
                    "note": "FastAPI receives REST/MCP requests and routes them to AI Chat Agent or direct MCP tool execution."
                },
                {
                    "id": "email-webhook-pipeline",
                    "label": "SendGrid Webhook & Event Ingestion",
                    "focus": ["sendgrid_api", "web_server", "sendgrid_events", "event_repo", "database"],
                    "note": "Real-time webhook delivery events are validated and persisted to SQLite/PostgreSQL."
                },
                {
                    "id": "chat-agent-intents",
                    "label": "AI Chat Agent & Intent Routing",
                    "focus": ["users", "chat_ui", "web_server", "chat_agent", "intent_classifier", "tools", "llm_provider"],
                    "note": "Natural language chat messages are classified into domain intents and executed via tool dispatches."
                },
                {
                    "id": "database-persistence",
                    "label": "Data Persistence Layer",
                    "focus": ["event_repo", "db_models", "database", "sqlite_postgres"],
                    "note": "SQLAlchemy ORM layer persists EmailEvents, Campaigns, Leads, and Activities."
                }
            ]
        },
        "boundaries": [
            {
                "id": "b_client_layer",
                "label": "Client & User Surfaces",
                "type": "layer",
                "components": ["users", "chat_ui", "cli_utility"]
            },
            {
                "id": "b_marketing_os",
                "label": "Marketing OS Runtime Boundary",
                "type": "system",
                "components": ["web_server", "mcp_router", "chat_agent", "intent_classifier", "tools", "sendgrid_events", "event_repo", "db_models", "health_monitor"]
            },
            {
                "id": "b_external_services",
                "label": "External Cloud Services & APIs",
                "type": "external",
                "components": ["sendgrid_api", "marketo_api", "llm_provider", "sqlite_postgres"]
            }
        ],
        "components": [
            {
                "id": "users",
                "type": "external",
                "label": "User / Admin",
                "sublabel": "Web Browser · REST Client · CLI",
                "pos": [40, 180],
                "size": [140, 60],
                "tags": ["client", "actor"]
            },
            {
                "id": "chat_ui",
                "type": "frontend",
                "label": "Chat UI Webpage",
                "sublabel": "Static HTML/JS (/chat)",
                "pos": [220, 90],
                "size": [160, 60],
                "sources": [
                    {"path": "marketing_os/static/chat.html", "line": 1, "label": "Web Interface"}
                ],
                "tags": ["ui", "frontend"]
            },
            {
                "id": "cli_utility",
                "type": "frontend",
                "label": "Click CLI Interface",
                "sublabel": "CLI Utility (cli.py)",
                "pos": [220, 270],
                "size": [160, 60],
                "sources": [
                    {"path": "marketing_os/cli.py", "line": 1, "label": "CLI Entry"}
                ],
                "tags": ["cli"]
            },
            {
                "id": "web_server",
                "type": "backend",
                "label": "FastAPI Web Server",
                "sublabel": f"Routes: {len(routes)} registered ({routes_label})",
                "pos": [420, 180],
                "size": [200, 70],
                "sources": [
                    {"path": "marketing_os/server.py", "line": 1, "label": "FastAPI App & Endpoints"}
                ],
                "tags": ["server", "api", "entrypoint"]
            },
            {
                "id": "mcp_router",
                "type": "backend",
                "label": "MCP Protocol Router",
                "sublabel": "POST /mcp · Tool Registry & Dispatch",
                "pos": [660, 90],
                "size": [190, 65],
                "sources": [
                    {"path": "marketing_os/core/mcp_router.py", "line": 1, "label": "MCP Router"},
                    {"path": "marketing_os/core/tool_registry.py", "line": 1, "label": "Tool Registry"}
                ],
                "tags": ["mcp", "core"]
            },
            {
                "id": "chat_agent",
                "type": "backend",
                "label": "AI Chat Engine",
                "sublabel": "MarketingChatAgent (/chat/)",
                "pos": [660, 210],
                "size": [190, 65],
                "sources": [
                    {"path": "marketing_os/chat_agent/agent.py", "line": 1, "label": "Chat Agent"},
                    {"path": "marketing_os/chat_agent/interface.py", "line": 1, "label": "Chat Interface"}
                ],
                "tags": ["ai", "chat"]
            },
            {
                "id": "intent_classifier",
                "type": "backend",
                "label": "Intent Classifier",
                "sublabel": f"{len(intents)} intents (SendGrid, Marketo, DB)",
                "pos": [660, 310],
                "size": [190, 60],
                "sources": [
                    {"path": "marketing_os/chat_agent/intents.py", "line": 1, "label": "Intent Classifier"}
                ],
                "tags": ["nlp", "routing"]
            },
            {
                "id": "tools",
                "type": "backend",
                "label": "Integration MCP Tools",
                "sublabel": tools_label,
                "pos": [900, 140],
                "size": [190, 65],
                "sources": [
                    {"path": "marketing_os/tools/sendgrid_email.py", "line": 1, "label": "SendGrid Tools"},
                    {"path": "marketing_os/tools/marketo_tools.py", "line": 1, "label": "Marketo Tools"}
                ],
                "tags": ["tools", "integrations"]
            },
            {
                "id": "sendgrid_events",
                "type": "backend",
                "label": "SendGrid Event Ingestion",
                "sublabel": "Webhook parser & batch processor",
                "pos": [660, 410],
                "size": [190, 60],
                "sources": [
                    {"path": "marketing_os/core/sendgrid_events.py", "line": 1, "label": "SendGrid Event Manager"}
                ],
                "tags": ["webhooks", "ingestion"]
            },
            {
                "id": "event_repo",
                "type": "database",
                "label": "Event Repository",
                "sublabel": "EmailEventRepository queries & stats",
                "pos": [900, 360],
                "size": [190, 60],
                "sources": [
                    {"path": "marketing_os/database/event_repository.py", "line": 1, "label": "Event Repository"}
                ],
                "tags": ["repository", "data"]
            },
            {
                "id": "db_models",
                "type": "database",
                "label": "ORM Data Layer",
                "sublabel": db_label,
                "pos": [900, 260],
                "size": [190, 65],
                "sources": [
                    {"path": "marketing_os/database/models.py", "line": 1, "label": "SQLAlchemy Models"},
                    {"path": "marketing_os/database/connection.py", "line": 1, "label": "DB Connection Engine"}
                ],
                "tags": ["orm", "models"]
            },
            {
                "id": "health_monitor",
                "type": "backend",
                "label": "Health Monitor",
                "sublabel": "System & DB Checks (/health/detailed)",
                "pos": [420, 380],
                "size": [180, 55],
                "sources": [
                    {"path": "marketing_os/health/checks.py", "line": 1, "label": "Health Checks"}
                ],
                "tags": ["monitoring", "health"]
            },
            {
                "id": "sendgrid_api",
                "type": "external",
                "label": "SendGrid REST API",
                "sublabel": "Email dispatch, webhooks, analytics",
                "pos": [1140, 90],
                "size": [170, 60],
                "tags": ["external", "saas"]
            },
            {
                "id": "marketo_api",
                "type": "external",
                "label": "Marketo REST API",
                "sublabel": "Lead sync, smart lists, campaigns",
                "pos": [1140, 190],
                "size": [170, 60],
                "sources": [
                    {"path": "marketing_os/core/marketo_client.py", "line": 1, "label": "Marketo Client"}
                ],
                "tags": ["external", "saas"]
            },
            {
                "id": "llm_provider",
                "type": "external",
                "label": "LLM Inference API",
                "sublabel": "OpenAI / Google Gemini",
                "pos": [660, -10],
                "size": [170, 55],
                "tags": ["external", "ai"]
            },
            {
                "id": "sqlite_postgres",
                "type": "database",
                "label": "PostgreSQL / SQLite",
                "sublabel": "Persistent database storage",
                "pos": [1140, 310],
                "size": [170, 65],
                "tags": ["database", "storage"]
            }
        ],
        "connections": [
            {"from": "users", "to": "chat_ui", "label": "Accesses UI", "protocol": "HTTP"},
            {"from": "users", "to": "web_server", "label": "REST Requests", "protocol": "HTTP"},
            {"from": "users", "to": "cli_utility", "label": "Runs CLI", "protocol": "CLI"},
            {"from": "chat_ui", "to": "web_server", "label": "POST /chat/", "protocol": "HTTP/JSON"},
            {"from": "cli_utility", "to": "web_server", "label": "Invokes commands", "protocol": "In-process"},
            {"from": "web_server", "to": "mcp_router", "label": "POST /mcp", "protocol": "MCP Protocol"},
            {"from": "web_server", "to": "chat_agent", "label": "Dispatches /chat", "protocol": "In-process"},
            {"from": "web_server", "to": "health_monitor", "label": "Queries /health", "protocol": "Internal"},
            {"from": "web_server", "to": "sendgrid_events", "label": "POST /sendgrid/webhook", "protocol": "Webhook"},
            {"from": "chat_agent", "to": "intent_classifier", "label": "Classifies Intent", "protocol": "In-process"},
            {"from": "chat_agent", "to": "llm_provider", "label": "Prompt & Completion", "protocol": "HTTPS API"},
            {"from": "chat_agent", "to": "tools", "label": "Dispatches tool call", "protocol": "In-process"},
            {"from": "chat_agent", "to": "event_repo", "label": "Queries email stats", "protocol": "In-process"},
            {"from": "mcp_router", "to": "tools", "label": "Executes MCP tool", "protocol": "In-process"},
            {"from": "tools", "to": "sendgrid_api", "label": "Send emails & get stats", "protocol": "HTTPS REST"},
            {"from": "tools", "to": "marketo_api", "label": "Sync leads & campaigns", "protocol": "HTTPS REST"},
            {"from": "sendgrid_events", "to": "event_repo", "label": "Ingests event batch", "protocol": "ORM"},
            {"from": "event_repo", "to": "db_models", "label": "Query & Insert", "protocol": "SQLAlchemy"},
            {"from": "db_models", "to": "sqlite_postgres", "label": "SQL Transactions", "protocol": "PostgreSQL / SQLite"},
            {"from": "health_monitor", "to": "sqlite_postgres", "label": "Connection check", "protocol": "Ping / Query"}
        ]
    }
    return ir


def generate_interactive_html(ir):
    """Generate self-contained, responsive Archify interactive HTML."""
    ir_json_str = json.dumps(ir, indent=2)
    meta = ir["meta"]
    components = ir["components"]
    connections = ir["connections"]
    views = meta.get("views", [])

    min_x = min([c["pos"][0] for c in components]) - 60
    min_y = min([c["pos"][1] for c in components]) - 60
    max_x = max([c["pos"][0] + c["size"][0] for c in components]) + 60
    max_y = max([c["pos"][1] + c["size"][1] for c in components]) + 60
    width = max_x - min_x
    height = max_y - min_y

    comp_map = {c["id"]: c for c in components}

    edges_svg = []
    for e in connections:
        if e['from'] in comp_map and e['to'] in comp_map:
            c_from = comp_map[e['from']]
            c_to = comp_map[e['to']]
            x1 = c_from['pos'][0] + c_from['size'][0]
            y1 = c_from['pos'][1] + c_from['size'][1] // 2
            x2 = c_to['pos'][0]
            y2 = c_to['pos'][1] + c_to['size'][1] // 2
            mid_x = (x1 + x2) / 2
            mid_y = (y1 + y2) / 2
            label = e.get('label', '')
            edges_svg.append(f'''
        <g class="edge-container" data-from="{e['from']}" data-to="{e['to']}">
          <line class="edge" id="edge-{e['from']}-{e['to']}"
                x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"
                marker-end="url(#arrowhead)" />
          <text class="edge-label" x="{mid_x}" y="{mid_y + 12}">{label}</text>
        </g>''')

    nodes_svg = []
    for c in components:
        nodes_svg.append(f'''
        <g class="node type-{c.get('type', 'backend')}" id="node-{c['id']}" data-id="{c['id']}"
           transform="translate({c['pos'][0]}, {c['pos'][1]})" onclick="selectNode('{c['id']}')">
          <rect width="{c['size'][0]}" height="{c['size'][1]}" />
          <text class="node-title" x="12" y="24">{c['label']}</text>
          <text class="node-subtitle" x="12" y="44">{c.get('sublabel', '')[:26]}</text>
        </g>''')

    views_options = "".join([f'<option value="{v["id"]}">{v["label"]}</option>' for v in views])

    html = f"""<!DOCTYPE html>
<html lang="en" data-theme="dark" data-preset="signal-flow">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="generator" content="archify 2.16.0-dev.0">
  <title>{meta['title']}</title>
  <script>
    (function () {{
      try {{
        var theme = null;
        try {{
          var param = new URLSearchParams(window.location.search).get('theme');
          if (param === 'light' || param === 'dark') theme = param;
          if (new URLSearchParams(window.location.search).get('embed') === '1') {{
            document.documentElement.setAttribute('data-embed', 'true');
          }}
          if (new URLSearchParams(window.location.search).get('present') === '1') {{
            document.documentElement.setAttribute('data-present', 'true');
          }}
        }} catch (_) {{}}
        if (!theme) {{
          try {{ theme = localStorage.getItem('archify-theme'); }} catch (_) {{}}
        }}
        if (theme !== 'light' && theme !== 'dark') {{
          theme = window.matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark';
        }}
        document.documentElement.setAttribute('data-theme', theme);
      }} catch (_) {{}}
    }})();
  </script>
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600;700&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
  <style>
    :root, [data-theme="dark"] {{
      --bg: #030712;
      --panel: #0b1329;
      --panel-border: #1e293b;
      --text: #f8fafc;
      --text-muted: #94a3b8;
      --text-dim: #64748b;
      --grid: #111e38;
      --accent: #38bdf8;
      --accent-glow: rgba(56, 189, 248, 0.25);
      
      --c-external-fill: rgba(30, 41, 59, 0.6);
      --c-external-stroke: #64748b;
      --c-frontend-fill: rgba(14, 116, 144, 0.35);
      --c-frontend-stroke: #06b6d4;
      --c-backend-fill: rgba(16, 185, 129, 0.25);
      --c-backend-stroke: #10b981;
      --c-database-fill: rgba(139, 92, 246, 0.3);
      --c-database-stroke: #8b5cf6;
      
      --edge-stroke: #475569;
      --edge-active: #38bdf8;
    }}
    [data-theme="light"] {{
      --bg: #f8fafc;
      --panel: #ffffff;
      --panel-border: #e2e8f0;
      --text: #0f172a;
      --text-muted: #475569;
      --text-dim: #94a3b8;
      --grid: #e2e8f0;
      --accent: #0284c7;
      --accent-glow: rgba(2, 132, 199, 0.15);
      
      --c-external-fill: rgba(241, 245, 249, 0.9);
      --c-external-stroke: #94a3b8;
      --c-frontend-fill: rgba(207, 250, 254, 0.8);
      --c-frontend-stroke: #0891b2;
      --c-backend-fill: rgba(209, 250, 229, 0.8);
      --c-backend-stroke: #059669;
      --c-database-fill: rgba(237, 233, 254, 0.8);
      --c-database-stroke: #7c3aed;
      
      --edge-stroke: #94a3b8;
      --edge-active: #0284c7;
    }}

    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: 'Inter', system-ui, sans-serif;
      background: var(--bg);
      color: var(--text);
      overflow: hidden;
      height: 100vh;
      display: flex;
      flex-direction: column;
    }}

    header.arch-header {{
      background: var(--panel);
      border-bottom: 1px solid var(--panel-border);
      padding: 12px 24px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      z-index: 100;
    }}
    .title-group h1 {{
      font-size: 16px;
      font-weight: 700;
      letter-spacing: -0.01em;
      display: flex;
      align-items: center;
      gap: 10px;
    }}
    .badge {{
      font-size: 11px;
      font-family: 'JetBrains Mono', monospace;
      padding: 2px 8px;
      border-radius: 9999px;
      background: var(--accent-glow);
      color: var(--accent);
      border: 1px solid var(--accent);
    }}
    .title-group p {{
      font-size: 12px;
      color: var(--text-muted);
      margin-top: 2px;
    }}
    .controls {{
      display: flex;
      align-items: center;
      gap: 10px;
    }}
    .btn {{
      background: var(--bg);
      border: 1px solid var(--panel-border);
      color: var(--text);
      font-family: 'JetBrains Mono', monospace;
      font-size: 12px;
      padding: 6px 12px;
      border-radius: 6px;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      transition: all 0.15s ease;
    }}
    .btn:hover {{
      border-color: var(--accent);
      color: var(--accent);
    }}
    .view-select {{
      background: var(--bg);
      border: 1px solid var(--panel-border);
      color: var(--text);
      font-size: 12px;
      padding: 6px 10px;
      border-radius: 6px;
      cursor: pointer;
      outline: none;
    }}

    .viewport {{
      flex: 1;
      position: relative;
      overflow: hidden;
      background-image: radial-gradient(var(--grid) 1px, transparent 1px);
      background-size: 24px 24px;
      cursor: grab;
    }}
    .viewport:active {{
      cursor: grabbing;
    }}

    svg#diagram-canvas {{
      width: 100%;
      height: 100%;
      user-select: none;
    }}

    .node {{
      cursor: pointer;
      transition: transform 0.2s cubic-bezier(0.16, 1, 0.3, 1);
    }}
    .node rect {{
      stroke-width: 1.5px;
      rx: 8px;
      transition: all 0.2s ease;
    }}
    .node:hover rect {{
      stroke-width: 2.5px;
      filter: drop-shadow(0 0 10px var(--accent-glow));
    }}
    .node.type-external rect {{ fill: var(--c-external-fill); stroke: var(--c-external-stroke); }}
    .node.type-frontend rect {{ fill: var(--c-frontend-fill); stroke: var(--c-frontend-stroke); }}
    .node.type-backend rect {{ fill: var(--c-backend-fill); stroke: var(--c-backend-stroke); }}
    .node.type-database rect {{ fill: var(--c-database-fill); stroke: var(--c-database-stroke); }}

    .node-title {{
      font-size: 13px;
      font-weight: 600;
      fill: var(--text);
    }}
    .node-subtitle {{
      font-size: 10px;
      font-family: 'JetBrains Mono', monospace;
      fill: var(--text-muted);
    }}

    .edge {{
      fill: none;
      stroke: var(--edge-stroke);
      stroke-width: 1.5px;
      stroke-dasharray: 4 2;
      animation: flow 20s linear infinite;
      transition: stroke 0.2s, stroke-width 0.2s;
    }}
    .edge.active {{
      stroke: var(--edge-active);
      stroke-width: 2.5px;
      stroke-dasharray: 6 3;
    }}
    @keyframes flow {{
      to {{ stroke-dashoffset: -100; }}
    }}

    .edge-label {{
      font-size: 10px;
      font-family: 'JetBrains Mono', monospace;
      fill: var(--text-dim);
      text-anchor: middle;
      pointer-events: none;
    }}

    /* Drawer Info Panel */
    #drawer {{
      position: absolute;
      top: 16px;
      right: 16px;
      width: 340px;
      max-height: calc(100% - 32px);
      background: var(--panel);
      border: 1px solid var(--panel-border);
      border-radius: 8px;
      padding: 16px;
      box-shadow: 0 10px 25px rgba(0,0,0,0.4);
      display: none;
      flex-direction: column;
      gap: 12px;
      z-index: 50;
      overflow-y: auto;
    }}
    #drawer.visible {{
      display: flex;
    }}
    .drawer-header {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      border-bottom: 1px solid var(--panel-border);
      padding-bottom: 8px;
    }}
    .drawer-title {{
      font-size: 14px;
      font-weight: 700;
    }}
    .drawer-close {{
      background: none;
      border: none;
      color: var(--text-muted);
      cursor: pointer;
      font-size: 16px;
    }}
    .source-list {{
      list-style: none;
      margin-top: 6px;
      display: flex;
      flex-direction: column;
      gap: 6px;
    }}
    .source-item {{
      background: var(--bg);
      padding: 6px 10px;
      border-radius: 4px;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11px;
      border-left: 3px solid var(--accent);
    }}
  </style>
</head>
<body>
  <header class="arch-header">
    <div class="title-group">
      <h1>
        {meta['title']}
        <span class="badge">Archify v2.16</span>
      </h1>
      <p>{meta['subtitle']}</p>
    </div>
    <div class="controls">
      <select id="viewSelect" class="view-select">
        {views_options}
      </select>
      <button class="btn" onclick="toggleTheme()">🌗 Theme</button>
      <button class="btn" onclick="resetZoom()">⟲ Reset Zoom</button>
      <button class="btn" onclick="exportSvg()">⬇ Export SVG</button>
    </div>
  </header>

  <div class="viewport" id="viewport">
    <svg id="diagram-canvas" viewBox="{min_x} {min_y} {width} {height}">
      <defs>
        <marker id="arrowhead" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto">
          <polygon points="0 0, 8 3, 0 6" fill="var(--edge-stroke)" />
        </marker>
        <marker id="arrowhead-active" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto">
          <polygon points="0 0, 8 3, 0 6" fill="var(--edge-active)" />
        </marker>
      </defs>

      <!-- Connections / Edges -->
      <g id="edges-group">
        {''.join(edges_svg)}
      </g>

      <!-- Components / Nodes -->
      <g id="nodes-group">
        {''.join(nodes_svg)}
      </g>
    </svg>

    <!-- Side Drawer -->
    <div id="drawer">
      <div class="drawer-header">
        <span class="drawer-title" id="drawerTitle">Component Details</span>
        <button class="drawer-close" onclick="closeDrawer()">✕</button>
      </div>
      <div id="drawerContent"></div>
    </div>
  </div>

  <script>
    const IR_DATA = {ir_json_str};
    let currentTheme = document.documentElement.getAttribute('data-theme') || 'dark';

    function toggleTheme() {{
      currentTheme = currentTheme === 'dark' ? 'light' : 'dark';
      document.documentElement.setAttribute('data-theme', currentTheme);
      localStorage.setItem('archify-theme', currentTheme);
    }}

    function selectNode(nodeId) {{
      const node = IR_DATA.components.find(c => c.id === nodeId);
      if (!node) return;

      const drawer = document.getElementById('drawer');
      const title = document.getElementById('drawerTitle');
      const content = document.getElementById('drawerContent');

      title.textContent = node.label;
      let html = `<p style="font-size:12px; color:var(--text-muted); margin-bottom:8px;">${{node.sublabel || ''}}</p>`;
      html += `<p style="font-size:11px; font-weight:600; text-transform:uppercase; color:var(--text-dim); margin-top:8px;">Type: ${{node.type}}</p>`;
      
      if (node.sources && node.sources.length) {{
        html += `<p style="font-size:12px; font-weight:600; margin-top:12px;">Verified Source Evidence:</p>`;
        html += `<ul class="source-list">`;
        node.sources.forEach(s => {{
          html += `<li class="source-item"><strong>${{s.path}}</strong>:L${{s.line}}<br><span style="color:var(--text-muted);">${{s.label}}</span></li>`;
        }});
        html += `</ul>`;
      }}

      const outEdges = IR_DATA.connections.filter(c => c.from === nodeId);
      if (outEdges.length) {{
        html += `<p style="font-size:12px; font-weight:600; margin-top:12px;">Outgoing Calls (${{outEdges.length}}):</p>`;
        html += `<ul class="source-list">`;
        outEdges.forEach(e => {{
          html += `<li class="source-item">→ ${{e.to}} <span style="color:var(--accent);">[${{e.protocol || 'call'}}]</span>: ${{e.label}}</li>`;
        }});
        html += `</ul>`;
      }}

      drawer.classList.add('visible');
      content.innerHTML = html;
      highlightNode(nodeId);
    }}

    function highlightNode(nodeId) {{
      document.querySelectorAll('.edge').forEach(e => e.classList.remove('active'));
      document.querySelectorAll('.edge-container').forEach(c => {{
        if (c.dataset.from === nodeId || c.dataset.to === nodeId) {{
          const line = c.querySelector('.edge');
          if (line) {{
            line.classList.add('active');
            line.setAttribute('marker-end', 'url(#arrowhead-active)');
          }}
        }} else {{
          const line = c.querySelector('.edge');
          if (line) line.setAttribute('marker-end', 'url(#arrowhead)');
        }}
      }});
    }}

    function closeDrawer() {{
      document.getElementById('drawer').classList.remove('visible');
      document.querySelectorAll('.edge').forEach(e => {{
        e.classList.remove('active');
        e.setAttribute('marker-end', 'url(#arrowhead)');
      }});
    }}

    const svg = document.getElementById('diagram-canvas');
    let viewBox = {{ x: {min_x}, y: {min_y}, w: {width}, h: {height} }};
    const initialViewBox = {{ ...viewBox }};
    let isPanning = false;
    let startPoint = {{ x: 0, y: 0 }};

    const viewport = document.getElementById('viewport');
    viewport.addEventListener('mousedown', (e) => {{
      if (e.target.closest('.node') || e.target.closest('#drawer')) return;
      isPanning = true;
      startPoint = {{ x: e.clientX, y: e.clientY }};
    }});

    window.addEventListener('mousemove', (e) => {{
      if (!isPanning) return;
      const dx = (e.clientX - startPoint.x) * (viewBox.w / viewport.clientWidth);
      const dy = (e.clientY - startPoint.y) * (viewBox.h / viewport.clientHeight);
      viewBox.x -= dx;
      viewBox.y -= dy;
      svg.setAttribute('viewBox', `${{viewBox.x}} ${{viewBox.y}} ${{viewBox.w}} ${{viewBox.h}}`);
      startPoint = {{ x: e.clientX, y: e.clientY }};
    }});

    window.addEventListener('mouseup', () => {{ isPanning = false; }});

    viewport.addEventListener('wheel', (e) => {{
      e.preventDefault();
      const scale = e.deltaY > 0 ? 1.1 : 0.9;
      viewBox.w *= scale;
      viewBox.h *= scale;
      svg.setAttribute('viewBox', `${{viewBox.x}} ${{viewBox.y}} ${{viewBox.w}} ${{viewBox.h}}`);
    }}, {{ passive: false }});

    function resetZoom() {{
      viewBox = {{ ...initialViewBox }};
      svg.setAttribute('viewBox', `${{viewBox.x}} ${{viewBox.y}} ${{viewBox.w}} ${{viewBox.h}}`);
    }}

    function exportSvg() {{
      const serializer = new XMLSerializer();
      const source = serializer.serializeToString(svg);
      const blob = new Blob([source], {{ type: 'image/svg+xml;charset=utf-8' }});
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'marketing_os_architecture.svg';
      a.click();
      URL.revokeObjectURL(url);
    }}

    document.getElementById('viewSelect').addEventListener('change', (e) => {{
      const selectedView = IR_DATA.meta.views.find(v => v.id === e.target.value);
      if (!selectedView) return;
      
      document.querySelectorAll('.node').forEach(n => {{
        const id = n.dataset.id;
        if (selectedView.focus.includes(id)) {{
          n.style.opacity = '1';
        }} else {{
          n.style.opacity = '0.2';
        }}
      }});
    }});
  </script>
</body>
</html>"""
    return html


def generate_markdown(ir):
    """Generate ARCHIFY.md documentation with embedded architecture tables and sync instructions."""
    routes = extract_routes()
    db_models = extract_db_models()
    pydantic_models = extract_pydantic_models()
    tools = extract_tools()
    intents = extract_chat_agent_intents()

    routes_rows = "\n".join([f"| `{r['method']}` | `{r['path']}` | [`{r['file']}:L{r['line']}`]({r['file']}#L{r['line']}) |" for r in routes])
    models_rows = "\n".join([f"| `{m['name']}` | [`{m['file']}:L{m['line']}`]({m['file']}#L{m['line']}) |" for m in db_models])
    tools_rows = "\n".join([f"| `{t['name']}` | [`{t['file']}`]({t['file']}) | {len(t.get('tools', []))} tools ({', '.join([f'`{f}`' for f in t.get('tools', [])[:4]])}...) |" for t in tools])
    intents_list = ", ".join([f"`{i}`" for i in intents])

    content = f"""# Archify System Architecture & Interactive Diagram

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
- **Intent Classifier** (`marketing_os/chat_agent/intents.py`): Maps user intents to SendGrid, Marketo, and Database actions ({len(intents)} intents detected: {intents_list}).
- **MCP Router** (`marketing_os/core/mcp_router.py` & `marketing_os/core/tool_registry.py`): Standardized Model Context Protocol handler.

### 3. Integration Tools
| Tool Module | Source Path | Tools Registered |
|:---|:---|:---|
{tools_rows}

### 4. Verified API Routes
| Method | Route Path | Source Reference |
|:---|:---|:---|
{routes_rows}

### 5. Persistent Data Layer (ORM Models)
| Model Name | Source Reference |
|:---|:---|
{models_rows}

---

## Continuous Synchronization in CI/CD Pipeline

Whenever changes are pushed to `main` or pull requests are opened:
1. GitHub Actions triggers `.github/workflows/archify-diagram.yml`.
2. Python executes `scripts/generate_archify_diagram.py`.
3. AST parses all routes, database models, tools, and chat intents to regenerate `marketing_os.architecture.json`, `archify.html`, and `ARCHIFY.md`.
4. Any changes are automatically committed and pushed back into the branch with `[skip ci]`.

---
*Last synchronized on: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}*
"""
    return content


def main():
    DOCS_ARCH_DIR.mkdir(parents=True, exist_ok=True)
    ir = generate_archify_ir()
    
    OUTPUT_JSON.write_text(json.dumps(ir, indent=2) + "\n")
    print(f"Generated Archify JSON IR: {OUTPUT_JSON}")

    html = generate_interactive_html(ir)
    OUTPUT_HTML.write_text(html.strip() + "\n")
    print(f"Generated Archify Interactive HTML: {OUTPUT_HTML}")

    md = generate_markdown(ir)
    OUTPUT_MD.write_text(md.strip() + "\n")
    print(f"Generated Archify Markdown Documentation: {OUTPUT_MD}")


if __name__ == "__main__":
    main()
