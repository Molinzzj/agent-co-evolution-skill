**English** | [简体中文](README_CN.md)

# Agent Co-Evolution Skill (`agent-co-evolution`)

An **agent-agnostic, token-economical, security-first Co-Evolution Skill** built for any AI coding assistant (**Antigravity, Claude Code, OpenAI Codex, Cursor, Gemini CLI, OpenCode**).

Instead of stuffing monolithic rules into every prompt, this skill establishes a sustainable **human–agent co-evolution loop**: keep a tiny permanent personal core, onboard new projects via structured interviews and 3-tier capability discovery, guard scope and compact session state during work, promote only verified lessons through a 3-tier retrospective funnel, audit external extensions before installation, and back up sanitized memory to Git without polluting your personal Git identity.

## Three North Stars

1. **Economy (Token Discipline)** — Progressive disclosure (`SKILL.md` index + on-demand `references/*.md`), targeted searches over whole-file reads, and least-scope project installations.
2. **Security (Zero Leakage & Supply-Chain Gate)** — Zero plaintext secrets, local-only `.sync-denylist.local`, and mandatory 5-step security audits before installing any third-party Skill, MCP server, or Plugin.
3. **Quality (Verified Reusability)** — Only lessons proven through real execution and cross-project reuse are promoted to global memory, always with user diff approval.

## Co-Evolution Lifecycle

```mermaid
flowchart TD
    Boot["1. Bootstrap Personal Core<br>(bootstrap-interview.md)"] --> Onboard["2. New Project Onboarding<br>(project-onboarding.md)"]
    Onboard -->|"Scope & Compaction"| Work["3. Daily Engineering Loop<br>(scope-and-compaction.md)"]
    Work -->|"External Tools Needed"| Audit["4. Extension Security Gate<br>(extension-security-audit.md)"]
    Audit --> Work
    Work -->|"Milestone / Wrap-up"| Retro["5. 3-Tier Retro & Evolution<br>(retro-funnel.md)"]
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
└── skills/
    └── agent-co-evolution/
        ├── SKILL.md                                  # Master progressive-disclosure router
        ├── references/
        │   ├── bootstrap-interview.md                # 1. One-by-one personal core setup
        │   ├── project-onboarding.md                 # 2. Project interview & 3-tier capability discovery
        │   ├── scope-and-compaction.md               # 3. Scope guard & <=60-line state compaction
        │   ├── retro-funnel.md                       # 4. 3-tier lesson promotion & anti-bloat audit
        │   ├── extension-security-audit.md           # 5. Pre-install 5-step security audit gate
        │   ├── memory-sync-and-git.md                # 6. Allowlist sync, denylist scan & Agent Git attribution
        │   └── platform-adapters.md                  # 7. Path mapping for 6 major AI coding agents + hooks
        ├── assets/
        │   └── templates/
        │       ├── global-core.md                    # <=70-line personal core starter
        │       ├── projects-index.md                 # Sanitized cross-project index starter
        │       ├── standard-engineering/             # AGENT_RULES.md + docs/{spec,decisions,state}.md
        │       └── remote-ops-kb/                    # Progressive ops KB starter
        └── scripts/
            └── memory_sync_template.py               # Zero-dependency allowlist sync, secret scan & restore
```

## Installation Across Agents

Copy or symlink `skills/agent-co-evolution/` into your agent's global or project skills folder (see [Platform Adapters](skills/agent-co-evolution/references/platform-adapters.md) for full details):

| Agent | Global Skills Path | Project Skills Path | Manual Trigger |
| :--- | :--- | :--- | :--- |
| **Antigravity** | `~/.gemini/config/skills/agent-co-evolution/` | `<repo>/.agents/skills/agent-co-evolution/` | `/agent-co-evolution` |
| **Claude Code** | `~/.claude/skills/agent-co-evolution/` | `<repo>/.claude/skills/agent-co-evolution/` | `/agent-co-evolution` |
| **OpenAI Codex** | `~/.codex/skills/agent-co-evolution/` | `<repo>/.agents/skills/agent-co-evolution/` | `$agent-co-evolution` |
| **Cursor** | `~/.cursor/skills/agent-co-evolution/` | `<repo>/.cursor/skills/agent-co-evolution/` | `/agent-co-evolution` |
| **Gemini CLI** | `~/.gemini/skills/agent-co-evolution/` | `<repo>/.gemini/skills/agent-co-evolution/` | `/agent-co-evolution` |
| **OpenCode** | `~/.config/opencode/skills/agent-co-evolution/` | `<repo>/.opencode/skills/agent-co-evolution/` | Auto / Skill tool |

### Quick Install Example (Antigravity / Codex Project-Local)

```bash
git clone https://github.com/Molinzzj/agent-co-evolution-skill.git
mkdir -p ~/.gemini/config/skills
cp -r agent-co-evolution-skill/skills/agent-co-evolution ~/.gemini/config/skills/
```

## Example Prompts

- **Build your personal core from scratch**: *"Use `agent-co-evolution` to interview me one question at a time and set up my personal agent core and memory system."*
- **Onboard a new project**: *"Initialize this new workspace with `agent-co-evolution`: align requirements, search useful MCP/skills, audit them, and scaffold the directory."*
- **Wrap up a milestone**: *"Run a `retro` with `agent-co-evolution`, update `docs/state.md`, and propose only verified cross-project rules."*
- **Audit a third-party skill/MCP**: *"Run the `agent-co-evolution` security audit before installing `<repo-url>`."*

## License

[MIT License](LICENSE) © 2026 Molinzzj
