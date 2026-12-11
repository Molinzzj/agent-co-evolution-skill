---
name: co-evo-init
description: "Bootstrap ~/.co-evo/ personal brain across all detected AI hosts, or scaffold a host-neutral <repo>/.co-evo/ workspace (light or standard tier). 一键初始化跨AI个人大脑与自动多宿主投影，或建好新项目.co-evo工作区骨架。"
license: MIT
compatibility: "Works with any Agent Skills client (Antigravity, Claude Code, Codex, Cursor, DeepSeek Harness, Gemini CLI, OpenCode, WorkBuddy). Scripts require Python 3.10+."
metadata:
  author: Molinzzj
  version: "3.3.0"
---

# Personal Brain & Workspace Bootstrap (`co-evo-init`)

> Always converse and generate user-facing docs in the user's active language.

Replace long questionnaires with **inspect first -> propose 1-turn default -> deterministic script execution**.

## Core Rules
1. **Zero-Friction Opt-Out**: If the user says "quick scratch test / keep minimal", skip scaffolding immediately and mention `.agent-no-init`.
2. **Inspect First, Decide in One Turn**: Probe installed AI hosts or the current folder read-only; pre-fill defaults marked `Recommended` so the user only tweaks exceptions.
3. **Host-Neutral SSOT**: Personal memory lives in `~/.co-evo/` and project memory lives in `<repo>/.co-evo/`. Host rule files receive compact non-destructive managed blocks only.

## Mode A: Bootstrap Personal Brain (`~/.co-evo/`) Across All Installed AIs
1. Detect installed hosts and existing config files (read-only):
   ```bash
   python ../co-evo-sync/scripts/brain_engine.py detect
   ```
2. If existing host rules (e.g., `GEMINI.md`, `CLAUDE.md`, `AGENTS.md`) exist, read them to pre-fill a concise `profile.md` (`<= 50` lines) and starter `growth/compass.md` (`<= 50` lines) instead of starting from scratch.
3. Present the proposed `~/.co-evo/` layout and target hosts. Once approved, run:
   ```bash
   python ../co-evo-sync/scripts/brain_engine.py init
   python ../co-evo-sync/scripts/brain_engine.py project --hosts auto
   ```
   (For multi-host path details or optional `SessionStart` hooks, read [references/platform-adapters.md](references/platform-adapters.md).)

## Mode B: Scaffold a Project Workspace (`<repo>/.co-evo/`)
1. **One-Turn Alignment**: Pre-fill defaults for (a) goal & deliverable, (b) stack/env, (c) confidentiality boundary, and (d) tier: **`light` (Recommended default — `.co-evo/` only, zero extra docs)** or **`standard` (adds `docs/spec.md` & `docs/decisions.md`)**.
2. **Low-Cost Capability Lookup**: Check `~/.co-evo/projects/index.md` and installed plugins first (0 cost), then official catalog (1 lookup); any third-party extension **must pass `co-evo-audit`** before installation.
3. **Deterministic Scaffold (Preview First)**:
   ```bash
   python scripts/scaffold_project.py --target <repo> --name <project> --tier light --hosts auto --modules <m1,m2> --dry-run
   ```
   Remove `--dry-run` after approval (optionally pass `--projects-index ~/.co-evo/projects/index.md`).

## Verification Checklist
- `profile.md <= 50` lines, `.co-evo/state.md <= 40` lines, zero plaintext secrets, and report verified vs. unverified items honestly.
