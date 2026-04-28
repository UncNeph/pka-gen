"""
__main__.py — CLI entry point for pka_gen.

Usage:
    python -m pka_gen create "My Agency" --preset marketing-agency --owner-name Ron
    python -m pka_gen list
    python -m pka_gen presets
    python -m pka_gen delete "My Agency"
"""

import argparse
import sys
from pathlib import Path

from . import __version__
from .generator import generate, list_presets, load_preset, collect_custom_preset
from .registry import list_workspaces, print_registry, remove


def cmd_create(args) -> int:
    workspace_name = args.name.strip()
    if not workspace_name:
        print("ERROR: Workspace name cannot be empty.")
        return 1

    # Resolve parent path
    if args.path:
        parent = Path(args.path)
    else:
        parent = Path.home()

    if not parent.exists():
        print(f"ERROR: Parent directory does not exist: {parent}")
        return 1

    # Load or build preset
    if args.preset == "custom":
        preset_data = collect_custom_preset(orchestrator_name=None)
    else:
        try:
            preset_data = load_preset(args.preset)
        except FileNotFoundError as e:
            print(f"ERROR: {e}")
            return 1

    # Collect owner info
    owner_name = args.owner_name
    if not owner_name and not args.dry_run and sys.stdin.isatty():
        owner_name = input("Owner name [Owner]: ").strip() or "Owner"
    elif not owner_name:
        owner_name = "Owner"

    owner_bio = args.owner_bio or ""
    if not owner_bio and not args.dry_run and sys.stdin.isatty():
        owner_bio = input("One-line owner bio (optional, press ENTER to skip): ").strip()

    result = generate(
        workspace_name=workspace_name,
        parent_path=parent,
        preset_data=preset_data,
        owner_name=owner_name,
        owner_bio=owner_bio,
        model_override=args.model if hasattr(args, "model") and args.model else None,
        no_git=args.no_git,
        no_scripts=args.no_scripts,
        dry_run=args.dry_run,
    )

    # result is False = error, None = dry-run success, Path = real success
    if result is False:
        return 1
    return 0


def cmd_list(args) -> int:
    print_registry()
    return 0


def cmd_presets(args) -> int:
    presets = list_presets()
    if not presets:
        print("No presets found.")
        return 1

    print(f"\n{'='*60}")
    print(f"  Available Presets ({len(presets)})")
    print(f"{'='*60}")
    for p in presets:
        print(f"\n  {p['id']}")
        print(f"    Name:    {p['name']}")
        print(f"    Agents:  {p['agents']} total")
        print(f"    About:   {p['description']}")
    print()
    return 0


def cmd_validate(args) -> int:
    ws = Path(args.path).resolve()
    if not ws.exists():
        print(f"ERROR: Path does not exist: {ws}")
        return 1

    errors = []
    warnings = []

    # Required files
    required = [
        "CLAUDE.md", "MEMORY.md", "AGENTS.md", "VERSION", ".gitignore",
        ".claude/settings.local.json",
        "Team/CORE_RULES.md", "Team/OPERATING_MODEL.md", "Team/roster.md",
        "Team/AGENT_TOOL_ENTITLEMENTS.json",
        "Owner's Inbox/owner.md",
        "Board Inbox/README.md",
    ]
    for f in required:
        if not (ws / f).exists():
            errors.append(f"Missing required file: {f}")

    # Agent files with valid frontmatter
    agents_dir = ws / ".claude/agents"
    if not agents_dir.exists():
        errors.append("Missing .claude/agents/ directory")
    else:
        agent_files = list(agents_dir.glob("*.md"))
        if not agent_files:
            errors.append("No agent files found in .claude/agents/")
        for af in agent_files:
            content = af.read_text(encoding="utf-8", errors="replace")
            if not content.startswith("---"):
                errors.append(f"Agent {af.name}: missing YAML frontmatter (must start with ---)")
            else:
                # Extract frontmatter block between first and second ---
                parts = content.split("---", 2)
                fm = parts[1] if len(parts) >= 3 else ""
                if "name:" not in fm:
                    errors.append(f"Agent {af.name}: frontmatter missing 'name:' field")
                if "model:" not in fm:
                    errors.append(f"Agent {af.name}: frontmatter missing 'model:' field")

    # settings.local.json valid JSON
    settings_path = ws / ".claude/settings.local.json"
    if settings_path.exists():
        try:
            import json as _json
            data = _json.loads(settings_path.read_text(encoding="utf-8"))
            if "env" not in data:
                warnings.append("settings.local.json: missing 'env' section")
        except Exception as e:
            errors.append(f"settings.local.json: invalid JSON — {e}")

    # scripts directory
    scripts_dir = ws / "scripts"
    if not scripts_dir.exists():
        warnings.append("No scripts/ directory")
    else:
        n = len(list(scripts_dir.glob("*.py")))
        if n == 0:
            warnings.append("scripts/ directory is empty")

    # Report
    if errors:
        print(f"INVALID — {ws.name}")
        for e in errors:
            print(f"  ERROR: {e}")
        for w in warnings:
            print(f"  WARN:  {w}")
        print(f"\n  {len(errors)} error(s), {len(warnings)} warning(s)")
        return 1
    else:
        print(f"VALID — {ws.name}")
        print(f"  {len(list(agents_dir.glob('*.md')))} agents, {len(required)} required files present")
        if warnings:
            for w in warnings:
                print(f"  WARN: {w}")
        return 0


def cmd_delete(args) -> int:
    workspace_name = args.name

    # Find by name in registry
    workspaces = list_workspaces()
    matches = [w for w in workspaces if w["name"] == workspace_name]

    if not matches:
        print(f"No workspace named '{workspace_name}' in registry.")
        print("Run `python -m pka_gen list` to see registered workspaces.")
        return 1

    w = matches[0]
    path = Path(w["path"])

    print(f"Workspace: {w['name']}")
    print(f"Path:      {path}")

    if path.exists():
        confirm = input(f"\nDelete directory and all contents? [yes/no]: ").strip().lower()
        if confirm != "yes":
            print("Aborted.")
            return 0
        import shutil
        shutil.rmtree(path)
        print(f"Deleted: {path}")

    removed = remove(str(path))
    if removed:
        print("Removed from registry.")
    return 0


def main():
    parser = argparse.ArgumentParser(
        prog="pka_gen",
        description=f"AI Agent Workspace Generator v{__version__}",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python -m pka_gen create "My Agency" --preset marketing-agency --owner-name Ron
  python -m pka_gen create "My Startup" --preset software-company --owner-name Ron --path C:\\Users\\techai
  python -m pka_gen create "Custom Biz" --preset custom
  python -m pka_gen create "Test" --preset general-business --dry-run
  python -m pka_gen list
  python -m pka_gen presets
  python -m pka_gen delete "My Agency"
        """,
    )
    parser.add_argument("--version", action="version", version=f"pka_gen {__version__}")

    sub = parser.add_subparsers(dest="command", required=True)

    # create
    p_create = sub.add_parser("create", help="Generate a new AI agent workspace")
    p_create.add_argument("name", help="Workspace directory name")
    p_create.add_argument("--path", default=None, help="Parent directory (default: home directory)")
    p_create.add_argument("--preset", default="general-business",
                          help="Business preset (marketing-agency, software-company, consulting-firm, ecommerce, general-business, custom)")
    p_create.add_argument("--owner-name", default=None, help="Owner's name for owner.md")
    p_create.add_argument("--owner-bio", default=None, help="One-line owner description")
    p_create.add_argument("--model", default=None, help="Override orchestrator model")
    p_create.add_argument("--no-git", action="store_true", help="Skip git init")
    p_create.add_argument("--no-scripts", action="store_true", help="Skip copying operational scripts")
    p_create.add_argument("--dry-run", action="store_true", help="Preview without creating")

    # list
    p_list = sub.add_parser("list", help="List all generated workspaces")

    # presets
    p_presets = sub.add_parser("presets", help="List available presets")

    # validate
    p_validate = sub.add_parser("validate", help="Check a workspace's structural integrity")
    p_validate.add_argument("path", help="Path to the workspace directory")

    # delete
    p_delete = sub.add_parser("delete", help="Delete a workspace")
    p_delete.add_argument("name", help="Workspace name to delete")

    args = parser.parse_args()

    handlers = {
        "create": cmd_create,
        "list": cmd_list,
        "presets": cmd_presets,
        "validate": cmd_validate,
        "delete": cmd_delete,
    }

    handler = handlers.get(args.command)
    if not handler:
        parser.print_help()
        sys.exit(1)

    sys.exit(handler(args))


if __name__ == "__main__":
    main()
