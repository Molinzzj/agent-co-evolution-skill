# Project Memory Placement & Onboarding Existing Repos (v3.0)

Pick ONE primary source of truth per project to prevent dual-file drift:

## 1. Cross-AI / Multi-Module Projects (Recommended Default: `<repo>/.co-evo/`)
Store canonical project state inside `<repo>/.co-evo/`:
- `.co-evo/state.md` (`<= 40`-line snapshot + module index)
- `.co-evo/modules/<module>.md` (lazy-loaded truth per module)
- `.co-evo/meta.json` (schema version & projected adapters)

Every installed AI host gets a thin managed pointer block (`GEMINI.md`, `CLAUDE.md`, `AGENTS.md`, `.cursor/rules/co-evo.mdc`, `CODEBUDDY.md`) pointing here — zero duplication across hosts.

## 2. Tiny Single-Host Projects (Host-Native Memory)
Only when working strictly in one AI client without modular docs, pass `--native-memory` to `scaffold_project.py` and rely on host-native memory:
- **Claude Code**: `CLAUDE.md` + built-in Auto Memory (`~/.claude/projects/<project>/memory/MEMORY.md`).
- **WorkBuddy Desktop**: `<repo>/.workbuddy/memory/MEMORY.md` (`<= 3000` chars) + daily `YYYY-MM-DD.md`.
- **WorkBuddy Code CLI**: `CODEBUDDY.md` + `~/.codebuddy/memories/<project-id>/MEMORY.md`.

`MEMORY.md` is host-owned in both WorkBuddy clients: the host writes it, summarises it, and may replace it. co-evo therefore treats those files as **read-only references** — `brain_engine.py project` emits `REFERENCE` and never writes a managed block into them, and `scaffold_project.py` leaves `<repo>/.workbuddy/memory/` alone. `<repo>/.co-evo/state.md` stays the project source of truth even there, and the `SessionStart` hook names `~/.co-evo/profile.md` so the agent reads it on demand.

## 3. Onboarding an Existing Repo or Upgrading v2.0
1. **Top-Level Scan Only**: Inspect top-level folders, entry files, and existing docs (never read the whole repo).
2. **Legacy v2.0 Upgrade**: If `.*/skills/project-memory/SKILL.md` or `docs/state.md` already exists, run `co-evo-evolve` (`migrate_brain.py migrate-project --workspace <repo> --dry-run`) to upgrade losslessly into `.co-evo/` with an automatic rollback backup.
3. **Keep Git Clean**: Ensure `.co-evo/state.md`, `.co-evo/modules/`, and `.co-evo/backups/` are in `.gitignore` unless the team explicitly opts in to sharing them.
