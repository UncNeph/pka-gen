"""CI script: validate JSON outputs in a generated workspace.
Usage: python scripts/ci_validate_workspace.py /path/to/workspace
"""
import json
import sys
from pathlib import Path

if len(sys.argv) < 2:
    print("Usage: ci_validate_workspace.py <workspace_path>", file=sys.stderr)
    sys.exit(1)

ws = Path(sys.argv[1])

errors = []

settings = ws / ".claude" / "settings.local.json"
if settings.exists():
    try:
        data = json.loads(settings.read_text(encoding="utf-8"))
        if "env" not in data:
            errors.append(f"settings.local.json: missing 'env' section")
        else:
            print(f"OK: settings.local.json (env keys: {list(data['env'].keys())})")
    except json.JSONDecodeError as e:
        errors.append(f"settings.local.json: invalid JSON — {e}")
else:
    errors.append("settings.local.json: file not found")

entitlements = ws / "Team" / "AGENT_TOOL_ENTITLEMENTS.json"
if entitlements.exists():
    try:
        data = json.loads(entitlements.read_text(encoding="utf-8"))
        agent_count = len(data) if isinstance(data, dict) else len(data)
        print(f"OK: AGENT_TOOL_ENTITLEMENTS.json ({agent_count} entries)")
    except json.JSONDecodeError as e:
        errors.append(f"AGENT_TOOL_ENTITLEMENTS.json: invalid JSON — {e}")
else:
    errors.append("AGENT_TOOL_ENTITLEMENTS.json: file not found")

if errors:
    for e in errors:
        print(f"FAIL: {e}", file=sys.stderr)
    sys.exit(1)

print("All JSON outputs valid.")
