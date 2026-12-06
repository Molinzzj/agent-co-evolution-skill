**English** | [简体中文](README_CN.md)

# Agent Co-Evolution Skill (`agent-co-evolution`)

An **agent-agnostic, token-economical, security-first Co-Evolution Skill** built for any AI coding assistant (**Antigravity, Claude Code, OpenAI Codex, Cursor, Gemini CLI, OpenCode, WorkBuddy**).

Instead of stuffing monolithic rules into every prompt, this skill sets up a practical **human–agent co-evolution workflow**: keep a tiny permanent personal config, onboard new projects via focused Q&A and 3-step capability lookup, keep scope focused and use host-native memory (or modular local `project-memory/` snapshots when cross-client sharing is needed), promote only verified lessons after milestones, audit external extensions before installation, and back up sanitized rules/memory to Git without touching your personal Git identity.

## Four Core Principles

1. **Economy (Token Discipline)** — Progressive disclosure (`SKILL.md` index + on-demand `references/*.md`), targeted searches over whole-file reads, and project-local installations by default.
2. **Security (Zero Leakage & Supply-Chain Check)** — Zero plaintext secrets, local-only `.sync-denylist.local`, and mandatory 5-step security checks before installing any third-party Skill, MCP server, Plugin, or Hook.
3. **Quality (Verified Reusability)** — Only lessons proven through real execution and cross-project reuse are added to global rules, always with user diff approval.
4. **Host-Native First** — When the host already provides native workspace memory (e.g., WorkBuddy Desktop's `.workbuddy/memory/`), write there directly instead of duplicating `project-memory/` unless cross-client sharing is needed.

## Co-Evolution Workflow

```mermaid
flowchart TD
    Boot["1. Setup Global Config<br>(bootstrap-interview.md)"] --> Onboard["2. New Project Onboarding<br>(project-onboarding.md)"]
    Onboard -->|"Scope Guard & Compaction"| Work["3. Daily Engineering Work<br>(scope-and-compaction.md)"]
    Work -->|"External Tools Needed"| Audit["4. Extension Security Check<br>(extension-security-audit.md)"]
    Audit --> Work
    Work -->|"Milestone / Wrap-up"| Retro["5. 3-Step Retro & Cleanup<br>(retro-funnel.md)"]
    Retro -->|"Diff Approved"| Sync["6. Sanitized Sync & Agent Git<br>(memory-sync-and-git.md)"]
    Sync --> Boot
```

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
│   └── hooks.json                                    # Optional SessionStart GitHub update-check hook
└── skills/
    └── agent-co-evolution/
        ├── SKILL.md                                  # Entry router (agentskills.io compliant)
        ├── references/
        │   ├── bootstrap-interview.md                # One-by-one personal config setup
        │   ├── project-onboarding.md                 # Project interview & 3-step capability lookup
        │   ├── scope-and-compaction.md               # Scope guard & modular project-memory compaction
        │   ├── retro-funnel.md                       # 3-step lesson review & rule cleanup
        │   ├── extension-security-audit.md           # Pre-install 5-step security check
        │   ├── memory-sync-and-git.md                # Allowlist sync, denylist scan & Agent Git attribution
        │   ├── platform-adapters.md                  # Path mapping for 7 major AI coding agents + native-memory & hooks
        │   └── skill-blind-review.md                 # Single-skill authoring & context-isolated blind review
        ├── assets/
        │   └── templates/
        │       ├── global-core.md                    # <=70-line personal rules starter
        │       ├── projects-index.md                 # Sanitized cross-project index starter
        │       ├── standard-engineering/             # AGENT_RULES.md + project-memory/ (SKILL.md.tmpl) + docs/*
        │       └── remote-ops-kb/                    # Progressive ops KB starter (uses SKILL.md.tmpl)
        └── scripts/
            ├── check_update.py                       # Throttled (6h) SessionStart GitHub update checker
            └── memory_sync_template.py               # Zero-dependency allowlist sync, secret scan & restore
```

## Installation Across Agents

### One-Command Install (Agent Skills CLI — `npx skills`)

```bash
npx skills add Molinzzj/agent-co-evolution-skill
```

### Claude Code / WorkBuddy Code CLI Plugin Marketplace

```bash
# Claude Code
/plugin marketplace add Molinzzj/agent-co-evolution-skill
/plugin install agent-co-evolution@agent-co-evolution-skill

# WorkBuddy Code CLI (compatible with .claude-plugin/plugin.json)
codebuddy plugin marketplace add Molinzzj/agent-co-evolution-skill
codebuddy plugin install agent-co-evolution@agent-co-evolution-skill
```

> **Note**: References and starter templates under `skills/agent-co-evolution/` are written in Simplified Chinese; modern coding agents apply them natively regardless of your project language.

### Manual Copy Across Agents

Copy or symlink `skills/agent-co-evolution/` into your agent's global or project skills folder (see [Platform Adapters](skills/agent-co-evolution/references/platform-adapters.md) for full details; manual trigger syntax depends on your client version):

| Agent | Global Skills Path | Project Skills Path | Manual Trigger |
| :--- | :--- | :--- | :--- |
| **Antigravity** | `~/.gemini/config/skills/agent-co-evolution/` | `<repo>/.agents/skills/agent-co-evolution/` | `/agent-co-evolution` |
| **Claude Code** | `~/.claude/skills/agent-co-evolution/` | `<repo>/.claude/skills/agent-co-evolution/` | `/agent-co-evolution` |
| **OpenAI Codex** | `~/.codex/skills/agent-co-evolution/` | `<repo>/.agents/skills/agent-co-evolution/` | `$agent-co-evolution` |
| **Cursor** | `~/.cursor/skills/agent-co-evolution/` | `<repo>/.cursor/skills/agent-co-evolution/` | `/agent-co-evolution` |
| **Gemini CLI** | `~/.gemini/skills/agent-co-evolution/` | `<repo>/.gemini/skills/agent-co-evolution/` | `/agent-co-evolution` |
| **OpenCode** | `~/.config/opencode/skills/agent-co-evolution/` | `<repo>/.opencode/skills/agent-co-evolution/` | Auto / Skill tool |
| **WorkBuddy (Desktop / CLI)** | Desktop: `~/.workbuddy/skills/agent-co-evolution/`<br>CLI: `~/.codebuddy/skills/agent-co-evolution/` | Desktop: `<repo>/.workbuddy/skills/agent-co-evolution/`<br>CLI: `<repo>/.codebuddy/skills/agent-co-evolution/` | Auto / `/agent-co-evolution` |

### Manual Clone Example (Antigravity Global)

```bash
git clone https://github.com/Molinzzj/agent-co-evolution-skill.git
mkdir -p ~/.gemini/config/skills
cp -r agent-co-evolution-skill/skills/agent-co-evolution ~/.gemini/config/skills/
```

## Example Prompts

- **Set up your personal rules from scratch**: *"Use `agent-co-evolution` to ask me one question at a time and set up my global rules and project index."*
- **Onboard a new project**: *"Initialize this new workspace with `agent-co-evolution`: align requirements, search useful MCP/skills, audit them, and scaffold the directory."*
- **Wrap up a milestone**: *"Run a `retro` with `agent-co-evolution`, refresh `project-memory/`, and propose only verified cross-project rules."*
- **Blind-review a skill**: *"Use `agent-co-evolution` to run a context-isolated blind review on `<skill-path>` against the 4-dimension checklist."*
- **Audit a third-party skill/MCP**: *"Run the `agent-co-evolution` security audit before installing `<repo-url>`."*

## License

[MIT License](LICENSE) © 2026 Molinzzj
