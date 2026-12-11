# Cross-Agent Host Projection & Optional Hook Setup (v3.0)

In v3.0, your **single source of truth** never lives inside a vendor folder:
- **Personal brain**: `~/.co-evo/` (`profile.md`, `patterns/`, `growth/`, `projects/index.md`, `capabilities/registry.json`)
- **Project brain**: `<repo>/.co-evo/` (`meta.json`, `state.md`, `modules/*.md`, optional `decisions.md`)

Run `python skills/co-evo-sync/scripts/brain_engine.py project --hosts auto` to non-destructively project compact managed blocks (`<!-- co-evo:managed:start v3.0 --> ... <!-- co-evo:managed:end -->`) into every installed AI host without symlinks or clobbering existing rules.

## 1. Supported AI Hosts (9 Targets)

| Host | Detection Marker | Global Rule Target (Managed Block) | Project Rule Target | Global / Project Skills Dir |
| :--- | :--- | :--- | :--- | :--- |
| **Antigravity** | `~/.gemini/antigravity` or `~/.gemini/config` | `~/.gemini/GEMINI.md` *(shared with Gemini CLI, auto-deduped)* | `<repo>/GEMINI.md` | `~/.gemini/config/skills/` · `.agents/skills/` |
| **Claude Code** | `~/.claude` | `~/.claude/CLAUDE.md` | `<repo>/CLAUDE.md` | `~/.claude/skills/` · `.claude/skills/` |
| **OpenAI Codex** | `~/.codex` or `~/.agents` | `~/.codex/AGENTS.md` | `<repo>/AGENTS.md` | `~/.agents/skills/` · `.agents/skills/` |
| **Cursor** | `~/.cursor` | UI User Rules only -> auto-exports `~/.co-evo/exports/cursor-user-rules.txt` | `<repo>/.cursor/rules/co-evo.mdc` (`alwaysApply: true`) | `~/.cursor/skills/` · `.cursor/skills/` |
| **DeepSeek Harness** | `$DSH_HOME` or `~/.dsh` | `$DSH_HOME/AGENTS.md` (default `~/.dsh/AGENTS.md`) | `<repo>/AGENTS.md` *(deduped with Codex/OpenCode)* | `~/.dsh/skills/` · `.dsh/skills/` |
| **Gemini CLI** | `~/.gemini/settings.json` or `~/.gemini/skills` | `~/.gemini/GEMINI.md` *(deduped with Antigravity)* | `<repo>/GEMINI.md` | `~/.gemini/skills/` · `.gemini/skills/` |
| **OpenCode** | `~/.config/opencode` | `~/.config/opencode/AGENTS.md` | `<repo>/AGENTS.md` | `~/.config/opencode/skills/` · `.opencode/skills/` |
| **WorkBuddy Desktop** | `~/.workbuddy` | **Read-only reference** (host memory is host-owned; `~/.co-evo/profile.md` is named by the `SessionStart` hook) | same (reference only) | `~/.workbuddy/skills/` · `.workbuddy/skills/` |
| **WorkBuddy Code CLI** | `~/.codebuddy` | `~/.codebuddy/CODEBUDDY.md` | `<repo>/CODEBUDDY.md` | `~/.codebuddy/skills/` · `.codebuddy/skills/` |

> **Zero-duplication rule**: Shared files (such as `~/.gemini/GEMINI.md` or `<repo>/AGENTS.md`) are automatically deduplicated so each managed block is written exactly once.

> **DeepSeek Harness loading**: DSH reads `$DSH_HOME/AGENTS.md` (default `~/.dsh/AGENTS.md`) as the user-global instruction chain on the first request of every session, then the project chain (`<repo>/AGENTS.md` … working directory). No `SessionStart` hook is required — the projected managed block reaches the agent directly, and `DSH_HOME` is honored for the real user home only so `--home` test isolation stays authoritative.

> **Reference-only hosts**: WorkBuddy Desktop treats `MEMORY.md` as its own file and rewrites it on its own schedule, so a managed block placed there can be reflowed or dropped without notice — and a half-eaten block fails silently. `brain_engine.py project` therefore reports `REFERENCE  ~/.co-evo/profile.md` for that host and leaves the memory file untouched; `detect` shows it as `mode=reference`. The pointer reaches the agent through the `SessionStart` hook, which names the canonical file and says to read it on demand. Do not hand-edit a host's memory file to make the profile "show up" — that is the failure mode this avoids.

## 2. Optional `SessionStart` Hook Wiring

`hooks/session_start.py` combines workspace probing (`.co-evo/state.md` + v2 fallbacks), personal brain drift detection, 6h throttled upstream update checks, and 14-day throttled Capability Radar checks:
- **Claude Code / WorkBuddy Code CLI plugin marketplace**: Active automatically via `hooks/hooks.json` (if your Windows host runs hooks through PowerShell 5.1, see [hooks/README.md](../../../hooks/README.md) and [`hooks/hooks.powershell.json`](../../../hooks/hooks.powershell.json)).
- **Manual / `npx skills add` install**: Register the command below in your host's `SessionStart` hook config (auto-detects `agy`, `claude`, or `text` output format):
  ```bash
  python <co-evo-repo-or-plugin-dir>/hooks/session_start.py
  ```
  If only `co-evo-memory` was copied standalone, wire `co-evo-memory/scripts/session_probe.py` directly.
