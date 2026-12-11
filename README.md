**English** | [简体中文](README_CN.md)

# Agent Co-Evolution (`agent-co-evolution` v3.0)

**Carry your memory, habits, cross-project lessons, and growth seamlessly across different AI assistants—and let your AI upgrade the delivery layer whenever stronger paradigms beyond Skill or MCP appear.**

Works across **Antigravity, Claude Code, OpenAI Codex, Cursor, DeepSeek Harness (DSH), Gemini CLI, OpenCode, and WorkBuddy (Desktop & CLI)**. Zero external dependencies (Python 3.10+ stdlib only), zero background daemon, strict zero-plaintext-secret guards.

## When to Use (and When Not To)

- **Great fit**: You switch between **2+ AI coding clients**, want one portable profile/pattern/growth layer projected safely into each host's native rule file, or need structured cross-session memory for multi-module projects.
- **Skip or keep minimal**: If you only use one AI client on small repos, stick with host-native memory (`--native-memory` or plain `CLAUDE.md` / Cursor rules) — no need for extra scaffolding. In shared team repos, keep `.co-evo/state.md` and `.co-evo/modules/` in `.gitignore` (our default) to avoid merge conflicts.
- **Schema stability**: `schema_version: "3.0"` is frozen across all v3.x releases — future updates are backward-compatible. See [CHANGELOG.md](CHANGELOG.md).

## Why v3.0 Exists

Most AI workflows break when you switch tools or when a new AI standard replaces today's format. v3.0 separates **what you and your AI know** from **how today's client loads it**:

1. **Carrier-Agnostic Canonical Brain (`~/.co-evo/` & `<repo>/.co-evo/`)**: Your collaboration profile, cross-project patterns, human growth compass, project index, and workspace state live in plain, versioned files—never locked inside a vendor folder or disguised as a `SKILL.md`.
2. **One-Shot Multi-Host Projection**: `brain_engine.py project --hosts auto` detects every AI tool installed on your machine and compiles your compact `profile.md` (`<= 50` lines) into non-destructive managed blocks (`<!-- co-evo:managed:start v3.0 --> ... <!-- co-evo:managed:end -->`) without touching your existing rules or relying on symlinks. Switch AIs and it already knows you on Turn 1.
3. **True Two-Way Human-AI Growth**: Captures not only rules for the AI (`profile.md`) and reusable cross-project solutions (`patterns/` with fast index search), but also a restrained human growth compass (`growth/compass.md` + `growth/log.md` for mental models, recurring blind spots, and active focus domains).
4. **Paradigm-Agnostic Evolution (`co-evo-evolve`)**: Maps durable intents to replaceable carriers in `capabilities/registry.json`. A throttled Capability Radar monitors official host/spec releases, evaluates stronger post-Skill / post-MCP candidates via a 5-axis rubric + mandatory `co-evo-audit` security gate, and migrates adapters/schemas losslessly with automatic rollback backups upon your approval.
5. **Progressive Two-Layer UX**: Out of the box, start in lightweight mode (`.co-evo/` only, zero extra docs). Opt in to engineering governance (scope guard, `docs/spec.md`, ADRs, security audit, blind review, Git mirror backup) only when needed.

## 2-Minute Quickstart

### 1. Install
```bash
# Standard cross-agent install (recommended)
npx skills add Molinzzj/agent-co-evolution-skill
```

Or via Plugin Marketplace (auto-enables `SessionStart` hook):
```bash
# Claude Code
/plugin marketplace add Molinzzj/agent-co-evolution-skill
/plugin install agent-co-evolution@agent-co-evolution-skill

# WorkBuddy Code CLI
codebuddy plugin marketplace add Molinzzj/agent-co-evolution-skill
codebuddy plugin install agent-co-evolution@agent-co-evolution-skill
```

> **DeepSeek Harness (DSH)**: DSH discovers user skills at `~/.dsh/skills/` and project skills at `<repo>/.dsh/skills/`. Copy each `skills/co-evo-*` directory there as a flat `<name>/SKILL.md` bundle (don't nest the whole repo). `project --hosts auto` then writes the managed block into `$DSH_HOME/AGENTS.md` (default `~/.dsh/AGENTS.md`).

### 2. Initialize Once Across All Installed AIs
Just tell your AI:
> "Initialize my `~/.co-evo/` personal brain, detect my installed AI hosts, and project my profile across them."

Or run directly (existing host rule files keep their original CRLF/LF line endings and get an automatic backup in `~/.co-evo/backups/` before first edit):
```bash
python skills/co-evo-sync/scripts/brain_engine.py detect
python skills/co-evo-sync/scripts/brain_engine.py init --env "macOS / zsh / Python, TypeScript"
python skills/co-evo-sync/scripts/brain_engine.py project --hosts auto
```
*(If you run `init` without `--env`, edit `~/.co-evo/profile.md` to replace the `<OS / Shell / primary tools or domains>` placeholder before projecting, or pass `--allow-placeholders`.)*

### 3. Upgrading from v2.0 (Lossless + Rollback)
Existing v2.0 `project-memory/SKILL.md` and `docs/state.md` projects keep working immediately. To upgrade a workspace to cross-AI `.co-evo/`:
```bash
python skills/co-evo-evolve/scripts/migrate_brain.py migrate-project --workspace <repo> --dry-run
python skills/co-evo-evolve/scripts/migrate_brain.py migrate-project --workspace <repo>
```

### 4. Reading the Output (Preview vs. Write)
Every script prints `VERB` + detail at a fixed column, and `--dry-run` changes the prefix only — never the wording:

```text
CREATED  ~/.claude/CLAUDE.md (claude)
[DRY-RUN] CREATED  ~/.claude/CLAUDE.md (claude)
```

`--json` returns the same strings marker-free plus a top-level `dry_run` flag, so a consumer reads the flag instead of parsing a prefix.

**WorkBuddy Desktop is a reference-only host.** Its `MEMORY.md` belongs to the host, which rewrites it on its own schedule, so `project` reports `REFERENCE  ~/.co-evo/profile.md` and never writes there. The profile still reaches the agent because the `SessionStart` hook names the canonical file to read on demand.

## The 6 Focused Skills

| Skill | Tier | Responsibility | Deterministic Scripts |
| :--- | :--- | :--- | :--- |
| [co-evo-init](skills/co-evo-init/SKILL.md) | Core | Bootstrap `~/.co-evo/` across all installed AIs, or scaffold `<repo>/.co-evo/` (`light` or `standard` tier) | [scaffold_project.py](skills/co-evo-init/scripts/scaffold_project.py) |
| [co-evo-memory](skills/co-evo-memory/SKILL.md) | Core + Opt-in | Probe/refresh `.co-evo/` project state, search cross-project patterns on demand, and opt-in Scope Guard | [session_probe.py](skills/co-evo-memory/scripts/session_probe.py) |
| [co-evo-retro](skills/co-evo-retro/SKILL.md) | Core + Opt-in | 1-line post-task capture into `~/.co-evo/`, two-way milestone retros, brain/rule health checks, and Skill blind review | [rule_health_check.py](skills/co-evo-retro/scripts/rule_health_check.py) |
| [co-evo-evolve](skills/co-evo-evolve/SKILL.md) | Evolution | Capability Radar, 5-axis evaluation of post-Skill/post-MCP paradigms, and approval-gated lossless migration with rollback | [capability_radar.py](skills/co-evo-evolve/scripts/capability_radar.py), [migrate_brain.py](skills/co-evo-evolve/scripts/migrate_brain.py) |
| [co-evo-audit](skills/co-evo-audit/SKILL.md) | Security Gate | Automated pre-scan (stealth Unicode, prompt injection, exec payloads, manifests, domains) + 5-step risk review | [audit_extension.py](skills/co-evo-audit/scripts/audit_extension.py) |
| [co-evo-sync](skills/co-evo-sync/SKILL.md) | Core + Opt-in | Multi-host projection engine, sanitized private Git mirror backup/restore of `~/.co-evo/`, and per-commit Agent Git attribution | [brain_engine.py](skills/co-evo-sync/scripts/brain_engine.py), [memory_sync_template.py](skills/co-evo-sync/scripts/memory_sync_template.py), [check_update.py](skills/co-evo-sync/scripts/check_update.py) |

## Canonical Directory Layout

```text
~/.co-evo/                                # Personal brain (host-agnostic SSOT)
├── manifest.json                         # Schema v3.0 metadata & projection hashes
├── profile.md                            # <= 50 lines: inline-projected to all installed AIs
├── patterns/
│   ├── index.json                        # Fast tag/keyword index (zero body preloading)
│   └── <pattern-id>.md                   # Reusable cross-project fixes & gotchas
├── growth/
│   ├── compass.md                        # <= 50 lines: mental models, blind spots, active focus
│   └── log.md                            # Compact dated growth milestones
├── projects/index.md                     # Sanitized cross-project registry
├── capabilities/registry.json            # Durable Intent -> Current Carrier -> Retirement Trigger
└── backups/<timestamp>/                  # Automatic pre-migration rollback snapshots
```

Full multi-host mapping and optional `SessionStart` hook setup: [Cross-Agent Host Projection Guide](skills/co-evo-init/references/platform-adapters.md).

## Running Offline Self-Tests

```bash
python -m unittest discover -s tests -v
```

## License

[MIT License](LICENSE) © 2026 Molinzzj
