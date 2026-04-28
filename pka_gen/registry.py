"""
registry.py — Workspace registry (~/.pka_workspaces.json)
Tracks all pka_gen-created workspaces.
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

REGISTRY_FILE = Path.home() / ".pka_workspaces.json"


def _load() -> list:
    if not REGISTRY_FILE.exists():
        return []
    try:
        return json.loads(REGISTRY_FILE.read_text(encoding="utf-8"))
    except Exception:
        return []


def _save(workspaces: list) -> None:
    REGISTRY_FILE.write_text(
        json.dumps(workspaces, indent=2, default=str),
        encoding="utf-8"
    )


def register(name: str, path: str, preset: str, agents: list[str]) -> None:
    workspaces = _load()
    # Remove existing entry for same path
    workspaces = [w for w in workspaces if w.get("path") != str(path)]
    workspaces.append({
        "name": name,
        "path": str(path),
        "preset": preset,
        "agents": agents,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "pka_gen_version": "0.1.0",
    })
    _save(workspaces)


def list_workspaces() -> list:
    return _load()


def remove(path: str) -> bool:
    workspaces = _load()
    before = len(workspaces)
    workspaces = [w for w in workspaces if w.get("path") != str(path)]
    if len(workspaces) < before:
        _save(workspaces)
        return True
    return False


def print_registry() -> None:
    workspaces = list_workspaces()
    if not workspaces:
        print("No workspaces registered.")
        print(f"Registry: {REGISTRY_FILE}")
        return

    print(f"\n{'='*60}")
    print(f"  pka_gen Workspaces ({len(workspaces)} total)")
    print(f"  Registry: {REGISTRY_FILE}")
    print(f"{'='*60}")
    for w in workspaces:
        print(f"\n  {w['name']}")
        print(f"    Path:    {w['path']}")
        print(f"    Preset:  {w['preset']}")
        print(f"    Agents:  {', '.join(w.get('agents', []))}")
        print(f"    Created: {w.get('created_at', 'unknown')[:10]}")
    print()
