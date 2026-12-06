**English** | [简体中文](README_CN.md)

# Agent Co-Evolution Skill (`agent-co-evolution` v2.0)

An **agent-agnostic, context-aware, token-economical, security-first Co-Evolution Skill Suite** for AI coding assistants (**Antigravity, Claude Code, OpenAI Codex, Cursor, Gemini CLI, OpenCode, WorkBuddy**).

## What Changed in v2.0

1. **Split 1 monolithic manual into 5 focused skills**: each skill has a crisp, non-overlapping `description`, improving automatic matching during normal coding conversations without manual invocation.
2. **Live `SessionStart` awareness hook**: automatically detects brand-new empty workspaces (offering quick default setup) or existing `project-memory/` / native memory entries with a lightweight ~40-token pointer + Git summary, alongside a 6-hour throttled GitHub update check.
3. **Deterministic zero-dependency Python scripts**: scaffolding, workspace probing, rule/skill health diagnostics, third-party extension pre-scanning, and allowlist Git sync are handled by scripts instead of error-prone manual generation.
4. **Probe-first defaults & inline micro-learning**: initialization inspects existing config/files first and proposes a single default plan for quick approval; when you correct a reusable habit mid-task, the agent finishes the work and offers a 1-line rule candidate at the end.

## The 5 Focused Skills

| Skill | When It Triggers | Bundled Scripts / Templates |
| :--- | :--- | :--- |
| [co-evo-init](skills/co-evo-init/SKILL.md) | Bootstrapping `<=70`-line global rules & project index, or onboarding a new workspace | [scaffold_project.py](skills/co-evo-init/scripts/scaffold_project.py), starter templates |
| [co-evo-memory](skills/co-evo-memory/SKILL.md) | Guarding scope, resolving technical forks (`<=3` options), or compacting `project-memory/` | [session_probe.py](skills/co-evo-memory/scripts/session_probe.py) |
| [co-evo-retro](skills/co-evo-retro/SKILL.md) | Capturing a correction lesson, milestone retro, rule health check, or single-skill blind review | [rule_health_check.py](skills/co-evo-retro/scripts/rule_health_check.py) |
| [co-evo-audit](skills/co-evo-audit/SKILL.md) | Running automated pre-scan and 5-step review before installing third-party extensions/MCPs | [audit_extension.py](skills/co-evo-audit/scripts/audit_extension.py) |
| [co-evo-sync](skills/co-evo-sync/SKILL.md) | Allowlist sanitized backup, machine restore, separate Agent Git attribution, or update check | [memory_sync_template.py](skills/co-evo-sync/scripts/memory_sync_template.py), [check_update.py](skills/co-evo-sync/scripts/check_update.py) |

## Repository Structure

```text
agent-co-evolution-skill/
├── README.md
├── README_CN.md
├── LICENSE
├── .gitignore
├── .claude-plugin/
│   ├── marketplace.json                              # Claude Code plugin marketplace catalog
│   └── plugin.json                                   # Claude Code plugin manifest
├── hooks/
│   ├── hooks.json                                    # Unified SessionStart hook config
│   └── session_start.py                              # Workspace/memory probe + 6h GitHub update check
└── skills/
    ├── co-evo-init/                                  # Global rules bootstrap + new project scaffold
    ├── co-evo-memory/                                # Scope guard + modular project-memory & probe
    ├── co-evo-retro/                                 # Micro-learn + retro health check + blind review
    ├── co-evo-audit/                                 # Extension pre-scan & 5-step security audit
    └── co-evo-sync/                                  # Allowlist sanitized sync + Agent Git attribution
```

## Installation Across Agents

### One-Command Install (Agent Skills CLI — `npx skills`)

```bash
npx skills add Molinzzj/agent-co-evolution-skill
```

### Claude Code / WorkBuddy Code CLI Plugin Marketplace (includes `SessionStart` Hook)

```bash
# Claude Code
/plugin marketplace add Molinzzj/agent-co-evolution-skill
/plugin install agent-co-evolution@agent-co-evolution-skill

# WorkBuddy Code CLI (compatible with .claude-plugin/plugin.json)
codebuddy plugin marketplace add Molinzzj/agent-co-evolution-skill
codebuddy plugin install agent-co-evolution@agent-co-evolution-skill
```

> **Note**: Skill instructions and starter templates under `skills/co-evo-*` are written primarily in Simplified Chinese with bilingual frontmatter triggers; modern coding agents apply them natively regardless of your project language.

### Manual Copy Across Agents

Copy `skills/co-evo-*` into your agent's global or project skills folder (see [Platform Adapters](skills/co-evo-init/references/platform-adapters.md) for details and optional `hooks/session_start.py` wiring):

| Agent | Global Skills Path | Project Skills Path |
| :--- | :--- | :--- |
| **Antigravity** | `~/.gemini/config/skills/co-evo-*/` | `<repo>/.agents/skills/co-evo-*/` |
| **Claude Code** | `~/.claude/skills/co-evo-*/` | `<repo>/.claude/skills/co-evo-*/` |
| **OpenAI Codex** | `~/.codex/skills/co-evo-*/` | `<repo>/.agents/skills/co-evo-*/` |
| **Cursor** | `~/.cursor/skills/co-evo-*/` | `<repo>/.cursor/skills/co-evo-*/` |
| **Gemini CLI** | `~/.gemini/skills/co-evo-*/` | `<repo>/.gemini/skills/co-evo-*/` |
| **OpenCode** | `~/.config/opencode/skills/co-evo-*/` | `<repo>/.opencode/skills/co-evo-*/` |
| **WorkBuddy (Desktop / CLI)** | Desktop: `~/.workbuddy/skills/co-evo-*/`<br>CLI: `~/.codebuddy/skills/co-evo-*/` | Desktop: `<repo>/.workbuddy/skills/co-evo-*/`<br>CLI: `<repo>/.codebuddy/skills/co-evo-*/` |

## Natural Usage Examples

- **Onboard a new project**: *"Inspect this workspace and propose a default project setup, then scaffold the files."*
- **Guard scope & compact state**: *"Put that new idea in Backlog for now, and update `project-memory/` for the modules we just changed."*
- **Capture a correction**: *"Always run pytest from `.venv` instead of global python."* (the agent finishes the task and offers a 1-line rule candidate at the end)
- **Audit a third-party extension**: *"Scan `<local-or-repo-path>` and run the security audit before installing."*
- **Check rule health & back up**: *"Run a health check on my rules/skills, then run a sanitized sync to my backup repo."*

## License

[MIT License](LICENSE) © 2026 Molinzzj
