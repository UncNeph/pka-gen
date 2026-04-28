# Contributing to pka_gen

## How to Add a Preset

A preset is a YAML file in `pka_gen/presets/`. Copy `general-business.yaml` as your starting point.

### Required fields

```yaml
name: My Business Type
description: One-line description
orchestrator:
  name: ORCHESTRATOR_NAME    # All caps, no spaces
  role: Role Title
  model: claude-opus-4-6     # or claude-sonnet-4-6
  mission: >
    One paragraph describing what the orchestrator does.

agents:
  - name: AGENT_NAME
    role: Role Title
    model: claude-sonnet-4-6
    risk_tier: operations     # See risk tiers below
    mission: One sentence mission.
    allowed_actions: [action1, action2]
    blocked_actions: [blocked1]
    escalation_required: [escalation_trigger]
    deliverable_structure:
      - "Section 1"
      - "Section 2"
      - "Section 3"

routing_table:
  - task_type: "Task description"
    route: "ORCH -> AGENT1 -> AGENT2"
```

### Risk tiers
`orchestrator`, `operations`, `engineering`, `product`, `marketing`, `financial`, `legal`, `quality`, `analytics`, `research`, `strategy`, `content`, `design`, `client`, `people`, `platform`

### Test your preset
```bash
python -m pka_gen create "Test" --preset your-preset-name --owner-name Test --path /tmp --no-git --dry-run
python -m pka_gen create "Test" --preset your-preset-name --owner-name Test --path /tmp --no-git
python -m pka_gen validate /tmp/Test
```

---

## Code Architecture

### Entry point: `__main__.py`
CLI argument parsing. 5 subcommands: `create`, `list`, `presets`, `validate`, `delete`.
Each command calls a `cmd_*` function that returns an exit code.

### Core generator: `generator.py`
`generate()` is the main function — takes workspace params, runs 7 phases:

1. **Validate** — path canonicalization, duplicate agent check
2. **Skeleton** — `create_skeleton()` builds directory tree
3. **Governance** — writes Team/ files from templates
4. **Agents** — writes `.claude/agents/*.md` + `Team/{NAME}/` working dirs
5. **Entitlements** — writes `AGENT_TOOL_ENTITLEMENTS.json` + A2A cards
6. **Root files** — writes CLAUDE.md, README.md, etc.
7. **Scripts** — copies + patches PKA scripts (AXIOM → actual orchestrator name)
8. **Git** — `git init` + initial commit

### Templates: `templates.py`
All file content as Python string constants. Substitution keys use `{KEY}` format.
`_sub(template, mapping)` does the replacement, then unescapes `{{` → `{` for JSON templates.

### Registry: `registry.py`
Reads/writes `~/.pka_workspaces.json`. Simple list of workspace records.

---

## Pull Request Guidelines

1. Run `python -m pka_gen validate` on any generated workspace from your preset
2. No new dependencies unless strictly necessary — stdlib + pyyaml only
3. Templates must pass `_sub()` substitution without KeyError
4. One preset per PR — keeps review focused
