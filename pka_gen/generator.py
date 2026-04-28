"""
generator.py — Core workspace generation logic for pka_gen.
"""

import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import yaml

from . import __version__
from . import templates
from .registry import register

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

PKG_DIR = Path(__file__).resolve().parent
PRESETS_DIR = PKG_DIR / "presets"

# PKA scripts source — look in package-bundled scripts first, fall back to none
PKA_SCRIPTS_SOURCE = PKG_DIR / "scripts"

# Scripts to copy (portable, use Path(__file__) for ROOT internally)
PORTABLE_SCRIPTS = [
    "pka_lib.py",
    "pka_session_gate.py",
    "pka_process_audit.py",
    "pka_guardrails.py",
    "pka_post_tool_hook.py",
    "pka_entitlement_check.py",
    "pka_task_cli.py",
    "pka_message_cli.py",
    "pka_doctor.py",
    "pka_agent_readiness.py",
    "pka_evidence_pack.py",
    "pka_observability.py",
    "pka_scorecard.py",
    "pka_runtime.py",
    "pka_runtime_check.py",
    "pka_resilience_test.py",
    "pka_e2e_test.py",
    "pka_full_validation.py",
    "pka_telemetry.py",
    "pka_operator_run.py",
    "pka_journal_compact.py",
    "pka_recovery_playbook.py",
    "pka_memory_sync.py",
    "pka_proof_dashboard.py",
    "pka_dream.py",
    "pka_cost_tracker.py",
    "pka_machine_health.py",
]

TODAY = datetime.now(timezone.utc).strftime("%Y-%m-%d")


# ---------------------------------------------------------------------------
# Preset loading
# ---------------------------------------------------------------------------

def list_presets() -> list[dict]:
    presets = []
    for f in sorted(PRESETS_DIR.glob("*.yaml")):
        try:
            data = yaml.safe_load(f.read_text(encoding="utf-8"))
            presets.append({
                "id": f.stem,
                "name": data.get("name", f.stem),
                "description": data.get("description", ""),
                "agents": len(data.get("agents", [])) + 1,  # +1 for orchestrator
            })
        except Exception as e:
            presets.append({"id": f.stem, "name": f.stem, "description": f"(error: {e})", "agents": 0})
    return presets


def load_preset(preset_id: str) -> dict:
    path = PRESETS_DIR / f"{preset_id}.yaml"
    if not path.exists():
        raise FileNotFoundError(f"Preset '{preset_id}' not found. Available: {[p['id'] for p in list_presets()]}")
    return yaml.safe_load(path.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# Interactive mode for custom preset
# ---------------------------------------------------------------------------

def collect_custom_preset(orchestrator_name: str = None) -> dict:
    print("\n=== Custom Workspace Setup ===\n")

    preset_name = input("Business type (e.g. 'Law Firm', 'VC Fund'): ").strip() or "Custom Business"
    preset_description = input("One-line description: ").strip() or ""

    orch_name = orchestrator_name or input("Orchestrator agent name (e.g. CEO, BOSS, DIRECTOR): ").strip().upper() or "CEO"
    orch_role = input(f"  {orch_name} role title (e.g. 'Chief Executive Officer'): ").strip() or "Chief Executive Officer"
    orch_mission = input(f"  {orch_name} mission (one sentence): ").strip() or f"Route every task to the right team member. Own business outcomes."

    agents = []
    print("\nNow define your team agents (enter blank name when done):")
    while True:
        name = input("  Agent name (or ENTER to finish): ").strip().upper()
        if not name:
            break
        role = input(f"    {name} role title: ").strip() or f"{name} Specialist"
        mission = input(f"    {name} mission (one sentence): ").strip() or f"Execute {name.lower()} tasks with precision."
        model = input(f"    {name} model [claude-sonnet-4-6]: ").strip() or "claude-sonnet-4-6"
        risk_tier = input(f"    {name} risk tier [operations]: ").strip() or "operations"
        agents.append({
            "name": name,
            "role": role,
            "mission": mission,
            "model": model,
            "risk_tier": risk_tier,
            "allowed_actions": [],
            "blocked_actions": [],
            "escalation_required": [],
            "deliverable_structure": ["Findings", "Recommendations", "Risks", "Next Steps"],
        })

    if not agents:
        print("  No agents defined — adding a default ANALYST.")
        agents.append({
            "name": "ANALYST",
            "role": "General Analyst",
            "mission": "Research and analyze tasks, deliver clear recommendations.",
            "model": "claude-sonnet-4-6",
            "risk_tier": "operations",
            "allowed_actions": [],
            "blocked_actions": [],
            "escalation_required": [],
            "deliverable_structure": ["Findings", "Recommendations", "Risks", "Next Steps"],
        })

    # Auto-generate routing table
    routing = []
    for a in agents:
        routing.append({
            "task_type": f"{a['role']} work",
            "route": f"{orch_name} -> {a['name']}"
        })
    routing.append({
        "task_type": "Complex / multi-step",
        "route": f"{orch_name} coordinates all agents"
    })

    return {
        "name": preset_name,
        "description": preset_description,
        "orchestrator": {
            "name": orch_name,
            "role": orch_role,
            "model": "claude-opus-4-6",
            "mission": orch_mission,
        },
        "agents": agents,
        "routing_table": routing,
    }


# ---------------------------------------------------------------------------
# Template rendering helpers
# ---------------------------------------------------------------------------

def _routing_table_md(routing_table: list[dict], include_header: bool = True) -> str:
    lines = []
    if include_header:
        lines.append("| Task Type | Route |")
        lines.append("|-----------|-------|")
    for row in routing_table:
        lines.append(f"| {row['task_type']} | {row['route']} |")
    return "\n".join(lines)


def _org_table_md(orchestrator: dict, agents: list[dict]) -> str:
    lines = [
        "| Agent | Role | Mission |",
        "|-------|------|---------|",
        f"| **{orchestrator['name']}** | {orchestrator['role']} (Orchestrator) | {orchestrator['mission'][:80].rstrip()} |",
    ]
    for a in agents:
        mission_short = a["mission"][:80].rstrip()
        lines.append(f"| **{a['name']}** | {a['role']} | {mission_short} |")
    return "\n".join(lines)


def _agent_roster_table_md(orchestrator: dict, agents: list[dict]) -> str:
    lines = [
        "| Agent | Role |",
        "|-------|------|",
        f"| **{orchestrator['name']}** | {orchestrator['role']} (Orchestrator) |",
    ]
    for a in agents:
        lines.append(f"| **{a['name']}** | {a['role']} |")
    return "\n".join(lines)


def _agent_roster_full_md(orchestrator: dict, agents: list[dict]) -> str:
    lines = []

    def entry(a, is_orch=False):
        tag = " — Orchestrator" if is_orch else ""
        lines.append(f"### {a['name']}{tag}")
        lines.append(f"**Role:** {a['role']}")
        mission = a.get("mission", "")
        lines.append(f"**Mission:** {mission[:120] if len(mission) > 120 else mission}")
        lines.append(f"**Model:** {a.get('model', 'claude-sonnet-4-6')}")
        lines.append("")

    entry(orchestrator, is_orch=True)
    for a in agents:
        entry(a)
    return "\n".join(lines)


def _deliverable_structure_md(structure: list[str]) -> str:
    items = [f"{i+1}. **{item}**" for i, item in enumerate(structure)]
    return "\n".join(items)


def _infer_dept(agent: dict, preset: dict) -> str:
    rt = preset.get("risk_tier", agent.get("risk_tier", "operations"))
    tier_map = {
        "financial": "Finance",
        "legal": "Legal",
        "marketing": "Marketing",
        "revenue": "Sales",
        "engineering": "Engineering",
        "architecture": "Engineering",
        "platform": "Engineering",
        "quality": "Quality",
        "content": "Content",
        "analytics": "Analytics",
        "research": "Research",
        "strategy": "Strategy",
        "design": "Design",
        "client": "Client Success",
        "people": "People",
        "product": "Product",
        "operations": "Operations",
    }
    risk_tier = agent.get("risk_tier", "operations")
    return tier_map.get(risk_tier, risk_tier.capitalize())


def _sub(template: str, mapping: dict) -> str:
    """Safe substitution — replaces {KEY} patterns from mapping, then unescape {{ }}."""
    result = template
    for k, v in mapping.items():
        result = result.replace("{" + k + "}", str(v))
    # Unescape literal braces (used in JSON templates)
    result = result.replace("{{", "{").replace("}}", "}")
    return result


# ---------------------------------------------------------------------------
# Directory skeleton
# ---------------------------------------------------------------------------

def create_skeleton(workspace_path: Path, agents: list[dict], orchestrator: dict) -> None:
    all_agent_names = [orchestrator["name"]] + [a["name"] for a in agents]

    dirs = [
        ".claude/agents",
        "Owner's Inbox/evidence",
        "Owner's Inbox/recovery",
        "Owner's Inbox/reports",
        "Board Inbox/resolved",
        "Team Inbox",
        "Team/hiring",
        "Team/messages/active/OUTBOX",
        "Team/messages/archive",
        "Team/runtime/approvals/pending",
        "Team/runtime/approvals/resolved",
        "Team/runtime/jobs/active",
        "Team/runtime/jobs/archive",
        "Team/runtime/kanban",
        "Team/tasks",
        "Goals/active",
        "Goals/archive",
        "scripts",
        "logs",
        "interop/a2a/cards",
    ]

    for a in all_agent_names:
        dirs.append(f"Team/{a}")

    for d in dirs:
        (workspace_path / d).mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# Main generation function
# ---------------------------------------------------------------------------

def generate(
    workspace_name: str,
    parent_path: Path,
    preset_data: dict,
    owner_name: str,
    owner_bio: str,
    model_override: Optional[str],
    no_git: bool,
    no_scripts: bool,
    dry_run: bool,
) -> Optional[Path]:
    """Generate a complete PKA workspace. Returns workspace path or None on error."""

    workspace_path = parent_path / workspace_name

    orchestrator = preset_data["orchestrator"]
    agents = preset_data.get("agents", [])
    routing_table = preset_data.get("routing_table", [])

    if model_override:
        orchestrator["model"] = model_override

    all_agent_names = [orchestrator["name"]] + [a["name"] for a in agents]

    # --- Validate path (WATCHDOG M-001: canonicalize + reject dangerous roots) ---
    workspace_path = workspace_path.resolve()
    _BLOCKED_ROOTS = {Path("/"), Path("C:\\"), Path("C:/"), Path.home().parent}
    if workspace_path in _BLOCKED_ROOTS or workspace_path.parent in _BLOCKED_ROOTS:
        print(f"ERROR: Refusing to create workspace at system root or user root: {workspace_path}")
        return False

    if workspace_path.exists() and not dry_run:
        print(f"ERROR: Directory already exists: {workspace_path}")
        return False

    seen_names = set()
    for a in agents:
        if a["name"] in seen_names:
            print(f"ERROR: Duplicate agent name: {a['name']}")
            return False
        seen_names.add(a["name"])
    if orchestrator["name"] in seen_names:
        print(f"ERROR: Orchestrator name conflicts with an agent name: {orchestrator['name']}")
        return False

    # --- Dry run output ---
    if dry_run:
        _print_dry_run(workspace_name, workspace_path, preset_data, owner_name, all_agent_names)
        return None

    print(f"\nGenerating workspace: {workspace_name}")
    print(f"  Location: {workspace_path}")
    print(f"  Preset:   {preset_data.get('name', 'custom')}")
    print(f"  Agents:   {len(all_agent_names)} total ({orchestrator['name']} + {len(agents)} team)")
    print()

    # --- Phase 1: Directory skeleton ---
    print("  [1/7] Creating directory skeleton...")
    try:
        create_skeleton(workspace_path, agents, orchestrator)
    except PermissionError as e:
        print(f"ERROR: Permission denied creating workspace at {workspace_path}")
        print(f"       {e}")
        shutil.rmtree(workspace_path, ignore_errors=True)
        return False

    # --- Shared substitution map ---
    routing_md = _routing_table_md(routing_table)
    org_table = _org_table_md(orchestrator, agents)
    agent_roster_table = _agent_roster_table_md(orchestrator, agents)
    agent_roster_full = _agent_roster_full_md(orchestrator, agents)

    sub_map = {
        "WORKSPACE": workspace_name,
        "ORCHESTRATOR": orchestrator["name"],
        "OWNER_NAME": owner_name,
        "OWNER_BIO_LINE": f"**Bio:** {owner_bio}" if owner_bio else "",
        "ROUTING_TABLE": routing_md,
        "ORG_TABLE": org_table,
        "AGENT_ROSTER_TABLE": agent_roster_table,
        "AGENT_ROSTER_FULL": agent_roster_full,
        "VERSION": __version__,
        "DATE": TODAY,
        "AGENT_COUNT": str(len(all_agent_names)),
        "WORKSPACE_PATH": str(workspace_path).replace("\\", "/"),
    }

    # --- Phase 2: Governance files ---
    print("  [2/7] Writing governance files...")

    def write(rel: str, content: str) -> None:
        (workspace_path / rel).write_text(content, encoding="utf-8")

    write("Team/CORE_RULES.md", _sub(templates.CORE_RULES_MD, sub_map))
    write("Team/OPERATING_MODEL.md", _sub(templates.OPERATING_MODEL_MD, sub_map))
    write("Team/MESSAGE_PROTOCOL.md", _sub(templates.MESSAGE_PROTOCOL_MD, sub_map))
    write("Team/TASK_BRIEF_TEMPLATE.md", _sub(templates.TASK_BRIEF_TEMPLATE_MD, sub_map))
    write("Team/roster.md", _sub(templates.ROSTER_MD, sub_map))
    write("Team/status.md", _sub(templates.STATUS_MD, sub_map))
    write("Team/handoff.md", _sub(templates.HANDOFF_MD, sub_map))
    write("Team/hiring/process.md", _sub(templates.HIRING_PROCESS_MD, sub_map))
    write("Team/tasks/README.md", _sub(templates.TASKS_README_MD, sub_map))
    write("Team/tasks/TASK_RECORD_TEMPLATE.md", _sub(templates.TASK_RECORD_TEMPLATE_MD, sub_map))
    write("Team/messages/README.md", _sub(templates.MESSAGE_PROTOCOL_MD, sub_map))

    # --- Phase 3: Agent files ---
    print("  [3/7] Writing agent files...")

    # Orchestrator
    orch_routing = _routing_table_md(routing_table, include_header=False)
    orch_map = {
        **sub_map,
        "AGENT_NAME": orchestrator["name"],
        "AGENT_ROLE": orchestrator["role"],
        "AGENT_MODEL": orchestrator.get("model", "claude-opus-4-6"),
        "AGENT_MISSION": orchestrator.get("mission", ""),
        "ROUTING_TABLE_AGENT": routing_md,
    }
    write(f".claude/agents/{orchestrator['name']}.md",
          _sub(templates.ORCHESTRATOR_AGENT_MD, orch_map))

    write(f"Team/{orchestrator['name']}/readme.md",
          _sub(templates.AGENT_README_MD, {
              **sub_map,
              "AGENT_NAME": orchestrator["name"],
              "AGENT_ROLE": orchestrator["role"],
              "AGENT_DEPT": "Executive",
              "AGENT_MODEL": orchestrator.get("model", "claude-opus-4-6"),
          }))
    write(f"Team/{orchestrator['name']}/journal.md",
          _sub(templates.AGENT_JOURNAL_MD, {
              **sub_map,
              "AGENT_NAME": orchestrator["name"],
          }))

    # Worker agents
    for a in agents:
        dept = _infer_dept(a, preset_data)
        ds = _deliverable_structure_md(a.get("deliverable_structure", [
            "Findings", "Recommendations", "Risks", "Next Steps"
        ]))
        mission = a.get("mission", "")
        mission_short = mission[:80].rstrip()
        a_map = {
            **sub_map,
            "AGENT_NAME": a["name"],
            "AGENT_ROLE": a["role"],
            "AGENT_MODEL": a.get("model", "claude-sonnet-4-6"),
            "AGENT_MISSION": mission,
            "AGENT_MISSION_SHORT": mission_short,
            "AGENT_DELIVERABLE_STRUCTURE": ds,
            "AGENT_DEPT": dept,
        }
        write(f".claude/agents/{a['name']}.md",
              _sub(templates.WORKER_AGENT_MD, a_map))
        write(f"Team/{a['name']}/readme.md",
              _sub(templates.AGENT_README_MD, a_map))
        write(f"Team/{a['name']}/journal.md",
              _sub(templates.AGENT_JOURNAL_MD, {**sub_map, "AGENT_NAME": a["name"]}))

    # --- Phase 4: Agent Tool Entitlements ---
    print("  [4/7] Writing entitlements and A2A cards...")

    entitlements = {}
    entitlements[orchestrator["name"]] = {
        "risk_tier": "orchestrator",
        "allowed": ["read_all_inboxes", "write_handoff", "write_status", "create_tasks", "route_work"],
        "blocked": ["execute_tasks_directly"],
        "escalation_required": [],
    }
    for a in agents:
        entitlements[a["name"]] = {
            "risk_tier": a.get("risk_tier", "operations"),
            "allowed": a.get("allowed_actions", []),
            "blocked": a.get("blocked_actions", []),
            "escalation_required": a.get("escalation_required", []),
        }
    write("Team/AGENT_TOOL_ENTITLEMENTS.json",
          json.dumps(entitlements, indent=2))

    # A2A directory
    a2a_cards = []
    for i, a in enumerate([orchestrator] + agents):
        is_orch = i == 0
        card = {
            "name": a["name"],
            "role": a["role"],
            "model": a.get("model", "claude-sonnet-4-6"),
            "department": "Executive" if is_orch else _infer_dept(a, preset_data),
            "reports_to": None if is_orch else orchestrator["name"],
            "is_orchestrator": is_orch,
            "mission": a.get("mission", ""),
            "capabilities": a.get("allowed_actions", []),
            "inbox": f"Owner's Inbox/",
            "journal": f"Team/{a['name']}/journal.md",
        }
        write(f"interop/a2a/cards/{a['name']}.json", json.dumps(card, indent=2))
        a2a_cards.append(a["name"])

    directory = {
        "workspace": workspace_name,
        "version": __version__,
        "orchestrator": orchestrator["name"],
        "agents": a2a_cards,
        "generated_at": TODAY,
    }
    write("interop/a2a/directory.json", json.dumps(directory, indent=2))

    # --- Phase 5: Root files ---
    print("  [5/7] Writing root files...")

    write("CLAUDE.md", _sub(templates.CLAUDE_MD, sub_map))
    write("README.md", _sub(templates.README_MD, sub_map))
    write("MEMORY.md", _sub(templates.MEMORY_MD, sub_map))
    write("AGENTS.md", _sub(templates.AGENTS_MD, sub_map))
    write("VERSION", _sub(templates.VERSION_FILE, sub_map))
    write("CHANGELOG.md", _sub(templates.CHANGELOG_MD, sub_map))
    write("RELEASE_PROCESS.md", _sub(templates.RELEASE_PROCESS_MD, sub_map))
    write(".gitignore", templates.GITIGNORE)

    write("Owner's Inbox/owner.md", _sub(templates.OWNER_MD, sub_map))
    write("Owner's Inbox/DELIVERY_MANIFEST.md", _sub(templates.DELIVERY_MANIFEST_MD, sub_map))
    write("Board Inbox/README.md", _sub(templates.BOARD_INBOX_README_MD, sub_map))

    # settings.local.json
    settings_map = {**sub_map, "WORKSPACE_PATH": str(workspace_path).replace("\\", "/")}
    write(".claude/settings.local.json",
          _sub(templates.SETTINGS_LOCAL_JSON, settings_map))

    # --- Phase 6: Scripts ---
    if no_scripts:
        print("  [6/7] Skipping scripts (--no-scripts)")
    else:
        print("  [6/7] Copying and patching operational scripts...")
        copied = 0
        patched = 0
        missing = []
        if PKA_SCRIPTS_SOURCE.exists():
            for script_name in PORTABLE_SCRIPTS:
                src = PKA_SCRIPTS_SOURCE / script_name
                if src.exists():
                    dest = workspace_path / "scripts" / script_name
                    content = src.read_text(encoding="utf-8", errors="replace")
                    # Portability patch: replace hardcoded AXIOM with actual orchestrator name
                    # Only patch literal string "AXIOM" references used as agent identity checks
                    orch_name = orchestrator["name"]
                    if orch_name != "AXIOM" and "AXIOM" in content:
                        content = content.replace('"AXIOM"', f'"{orch_name}"')
                        content = content.replace("'AXIOM'", f"'{orch_name}'")
                        content = content.replace("Team/AXIOM", f"Team/{orch_name}")
                        content = content.replace("/AXIOM/", f"/{orch_name}/")
                        content = content.replace("agent AXIOM", f"agent {orch_name}")
                        patched += 1
                    dest.write_text(content, encoding="utf-8")
                    copied += 1
                else:
                    missing.append(script_name)

            # Write workspace config for scripts to read
            config = {
                "workspace": workspace_name,
                "orchestrator": orchestrator["name"],
                "version": __version__,
                "generated_by": f"pka_gen v{__version__}",
                "generated_at": TODAY,
            }
            write("scripts/pka_config.json", json.dumps(config, indent=2))

            if missing:
                print(f"    WARNING: {len(missing)} scripts not found in source: {', '.join(missing[:5])}")
            print(f"    Copied {copied}/{len(PORTABLE_SCRIPTS)} scripts, patched {patched} (AXIOM -> {orchestrator['name']})")
        else:
            print(f"    Scripts directory created (no bundled scripts in this build)")
            print(f"    Use --no-scripts to suppress this message")

    # --- Phase 7: Git init + register ---
    if no_git:
        print("  [7/7] Skipping git init (--no-git)")
    else:
        print("  [7/7] Initializing git repository...")
        try:
            subprocess.run(["git", "init"], cwd=workspace_path, capture_output=True, check=True, timeout=30)
            subprocess.run(["git", "add", "-A"], cwd=workspace_path, capture_output=True, check=True, timeout=30)
            subprocess.run(
                ["git", "commit", "-m", f"Initial workspace generated by pka_gen v{__version__}"],
                cwd=workspace_path, capture_output=True, check=True, timeout=30
            )
            print("    git init + initial commit done")
        except subprocess.TimeoutExpired:
            print("    WARNING: git operation timed out — workspace created, commit manually")
        except subprocess.CalledProcessError as e:
            print(f"    WARNING: git error — {e.stderr.decode(errors='replace').strip()}")
        except FileNotFoundError:
            print("    WARNING: git not found — workspace created, init manually")

    # Register workspace
    register(
        name=workspace_name,
        path=str(workspace_path),
        preset=preset_data.get("name", "custom"),
        agents=all_agent_names,
    )

    # --- Summary ---
    print(f"\n  Workspace ready: {workspace_path}")
    print(f"  Agents: {', '.join(all_agent_names)}")
    print(f"\n  Next steps:")
    print(f"    1. cd \"{workspace_path}\"")
    print(f"    2. Open in Claude Code")
    print(f"    3. python scripts/pka_doctor.py")
    print()

    return workspace_path


# ---------------------------------------------------------------------------
# Dry run display
# ---------------------------------------------------------------------------

def _print_dry_run(
    workspace_name: str,
    workspace_path: Path,
    preset_data: dict,
    owner_name: str,
    all_agent_names: list[str],
) -> None:
    print(f"\n{'='*60}")
    print(f"  DRY RUN — {workspace_name}")
    print(f"{'='*60}")
    print(f"  Location: {workspace_path}")
    print(f"  Preset:   {preset_data.get('name', 'custom')}")
    print(f"  Owner:    {owner_name}")
    print(f"  Agents ({len(all_agent_names)}):")
    for a in all_agent_names:
        print(f"    - {a}")
    print(f"\n  Would create:")
    dirs = [
        ".claude/agents/",
        "Owner's Inbox/",
        "Board Inbox/",
        "Team Inbox/",
        "Team/{agent}/ (x{n})".format(agent="NAME", n=len(all_agent_names)),
        "Team/runtime/kanban/",
        "Goals/active/",
        "scripts/",
        "interop/a2a/",
    ]
    for d in dirs:
        print(f"    {d}")
    print(f"\n  Use --no-dry-run flag or remove --dry-run to actually generate.")
    print()
