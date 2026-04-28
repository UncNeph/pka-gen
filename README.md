# pka_gen

> Spin up a complete AI agent company in one command.

[![CI](https://github.com/UncNeph/pka-gen/actions/workflows/test.yml/badge.svg)](https://github.com/UncNeph/pka-gen/actions/workflows/test.yml)
[![PyPI version](https://badge.fury.io/py/pka-gen.svg)](https://pypi.org/project/pka-gen/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)

## What it does

`pka_gen` generates a complete, ready-to-use [Claude Code](https://claude.ai/code) multi-agent workspace in under 30 seconds.

One command gives you:
- **AI agent roster** — orchestrator + full team, each with identity, mission, and governance
- **Complete governance suite** — Core Rules, Operating Model, Message Protocol, Task Brief Template
- **Two inboxes + Board Inbox** — structured delivery model for agent output
- **27 operational scripts** — kanban, scorecard, doctor, goals, budget, observability
- **A2A interoperability cards** — machine-readable agent-to-agent directory
- **Git-initialized repository** — ready to push

## Install

```bash
# From source (until PyPI listing is live)
git clone https://github.com/UncNeph/pka-gen.git
cd pka-gen
pip install -e .
```

Or once on PyPI:
```bash
pip install pka-gen
```

## Quickstart

```bash
pka-gen create "My Marketing Agency" --preset marketing-agency --owner-name YourName
cd "My Marketing Agency"
claude .
```

Your orchestrator will greet you. Drop a task in `Team Inbox/`. Watch the team work.

## Presets

| Preset | Orchestrator | Agents | Use Case |
|--------|-------------|--------|---------|
| `marketing-agency` | DIRECTOR | 7 | Client campaigns, content, media buying |
| `software-company` | CEO | 8 | SaaS, apps, APIs, DevOps |
| `consulting-firm` | PARTNER | 7 | Research, strategy, client delivery |
| `ecommerce` | BOSS | 7 | Online stores, inventory, fulfillment |
| `general-business` | CEO | 8 | Full C-suite for any business |
| `custom` | You choose | You define | Interactive agent builder |

## Commands

```bash
# Create
pka-gen create "My Company" --preset software-company --owner-name Ron
pka-gen create "Test" --preset marketing-agency --dry-run    # preview only
pka-gen create "Custom" --preset custom                       # interactive builder

# Manage
pka-gen list                           # all generated workspaces
pka-gen presets                        # available presets + agent counts
pka-gen validate /path/to/workspace   # check structural integrity (exit 0/1)
pka-gen delete "My Company"           # remove workspace + registry entry
```

## Testing it yourself

```bash
# 1. Clone and install
git clone https://github.com/UncNeph/pka-gen.git
cd pka-gen
pip install -e .

# 2. Dry run (no files created)
pka-gen create "Test Agency" --preset marketing-agency --owner-name Test --dry-run

# 3. Generate a real workspace
pka-gen create "Test Agency" --preset marketing-agency --owner-name Test --path /tmp --no-git

# 4. Validate it
pka-gen validate /tmp/Test\ Agency

# 5. Open in Claude Code
cd /tmp/Test\ Agency && claude .
```

## The Inbox Loop

```
Drop task in Team Inbox/
        ↓
Orchestrator reads + routes to right agent
        ↓
Agent executes and delivers to Owner's Inbox/
        ↓
You review Owner's Inbox/
```

## What gets generated

```
My-Company/
├── .claude/
│   ├── agents/         ← Agent definitions (one .md per agent)
│   └── settings.local.json
├── Team/
│   ├── CORE_RULES.md
│   ├── OPERATING_MODEL.md
│   ├── AGENT_TOOL_ENTITLEMENTS.json
│   └── {AGENT_NAME}/   ← Per-agent working directory
├── Owner's Inbox/      ← Where agents deliver completed work
├── Team Inbox/         ← Where you drop tasks for the team
├── Board Inbox/        ← Approval requests
├── scripts/            ← 27 operational Python scripts
├── CLAUDE.md           ← Workspace identity (auto-loaded by Claude Code)
├── MEMORY.md           ← Memory index
└── AGENTS.md           ← Agent roster for startup read order
```

## How agents work

Each agent is a `.md` file in `.claude/agents/` with YAML frontmatter:

```yaml
---
name: STRATEGIST
description: Account Manager & Strategy Lead — owns client relationships...
model: claude-sonnet-4-6
---
```

Claude Code reads these automatically. When you open the workspace and invoke an agent, it loads with its full identity, mission, allowed actions, and escalation rules.

## Adding a custom preset

See [CONTRIBUTING.md](CONTRIBUTING.md) for the full guide. The short version:

```yaml
# my-preset.yaml
name: My Business Type
description: One-line description
orchestrator:
  name: BOSS
  role: CEO & Orchestrator
  model: claude-opus-4-6
  mission: >
    Route every task to the right team member...

agents:
  - name: ANALYST
    role: Business Analyst
    model: claude-sonnet-4-6
    risk_tier: analytics
    mission: Analyze data and produce insights.
    ...
```

Drop it in `pka_gen/presets/` and run `pka-gen presets` to verify.

## Built on Nexus-Corp

pka_gen was extracted from Nexus-Corp — a fully autonomous AI-run business where every
department is staffed by a Claude Code agent. The governance patterns, inbox model, and
scoring system were designed by running a real autonomous company, not imagining one.

The tool was itself designed, built, security-reviewed, and shipped by Nexus-Corp agents
(ORACLE, ARCHITECT, FORGE, WATCHDOG, SENTINEL) without direct human coding.

## License

MIT — use it, fork it, build on it.
