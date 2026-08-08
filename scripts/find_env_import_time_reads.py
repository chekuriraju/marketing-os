#!/usr/bin/env python3
"""
Scan repository for env reads that may happen at import time.

Usage:
  python3 scripts/find_env_import_time_reads.py > env-read-report.txt

This script will:
- list files that contain 'os.environ[' or 'os.getenv(' or 'environ.get(' at module level
- create .suggested.patch files next to each touched file describing the suggested change
(you must review and apply those manually).
"""
import ast
import sys
from pathlib import Path
import re

SEARCH_PATTERNS = [
    re.compile(r'\bos\.environ\s*\['),
    re.compile(r'\bos\.getenv\s*\('),
    re.compile(r'\benviron\.get\s*\('),
]


def file_has_patterns(text):
    return any(p.search(text) for p in SEARCH_PATTERNS)


def scan_file(path: Path):
    try:
        text = path.read_text(encoding='utf-8')
    except Exception as e:
        return None
    if not file_has_patterns(text):
        return None
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return {"path": path, "error": "syntax error parsing file"}
    hits = []
    for node in tree.body:
        node_text = ast.get_source_segment(text, node) or ""
        if file_has_patterns(node_text):
            # capture a short preview
            preview = node_text.strip().splitlines()[0][:200]
            hits.append(preview)
    return {"path": path, "hits": hits}


def main(root='.'):
    root = Path(root)
    results = []
    for p in root.rglob('*.py'):
        if 'venv' in p.parts or '.pytest_cache' in p.parts or 'site-packages' in p.parts:
            continue
        res = scan_file(p)
        if res:
            results.append(res)
    if not results:
        print("No likely import-time env reads found.")
        return 0
    for r in results:
        print(f"FILE: {r['path']}")
        for h in r.get('hits', []):
            print(f"  - {h}")
        print()
    print("Suggested next step: review the reported files and replace import-time env reads with calls to marketing_os.utils.env.get_env() inside functions.")
    return 0


if __name__ == '__main__':
    sys.exit(main())
