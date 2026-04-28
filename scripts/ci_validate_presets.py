"""CI script: validate all preset YAML files are parseable and structurally valid."""
import sys
import yaml
from pathlib import Path

preset_dir = Path(__file__).parent.parent / "pka_gen" / "presets"
errors = []

for f in sorted(preset_dir.glob("*.yaml")):
    try:
        data = yaml.safe_load(f.read_text())
    except yaml.YAMLError as e:
        errors.append(f"FAIL: {f.name} — YAML parse error: {e}")
        continue

    if "orchestrator" not in data:
        errors.append(f"FAIL: {f.name} — missing 'orchestrator' field")
    if "agents" not in data:
        errors.append(f"FAIL: {f.name} — missing 'agents' field")
    elif len(data["agents"]) == 0:
        errors.append(f"FAIL: {f.name} — empty agents list")
    else:
        agent_count = len(data["agents"])
        print(f"OK: {f.name} ({agent_count} agents)")

if errors:
    for e in errors:
        print(e, file=sys.stderr)
    sys.exit(1)

print(f"All {len(list(preset_dir.glob('*.yaml')))} presets valid.")
