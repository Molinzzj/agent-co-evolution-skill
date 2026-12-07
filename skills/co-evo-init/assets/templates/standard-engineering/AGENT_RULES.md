# `<project-name>` — Engineering Rules

> Concise workspace rules (`<= 100` lines). Keep project truth host-neutral inside `.co-evo/`.

## 1. Context & On-Demand Reading
1. Read `.co-evo/state.md` on demand when starting work, debugging, or checking architecture.
2. Read ONLY the single `.co-evo/modules/<module>.md` matched by the current task; never preload all module files.
3. Check `docs/spec.md` for scope (`AC-n` / Backlog) and `docs/decisions.md` for major trade-offs.

## 2. Directory Map
- `src/`: Core source code
- `tests/`: Automated unit and integration tests
- `scripts/`: Utility and verification scripts
- `.co-evo/`: Carrier-agnostic project memory (`state.md` + `modules/*.md`, gitignored by default)
- `docs/`: `spec.md` (acceptance criteria & backlog), `decisions.md` (ADR log)

## 3. Workspace Boundaries & Security
- **Runtime**: `<Python venv / Conda / Node version and isolation requirements>`
- **Security**: Zero plaintext secrets, API keys, private IPs, or confidential parameters; record `.env` paths and variable names only.
- **Evidence**: Report verified file paths, commands, and test outputs only; mark unverified items `[unverified]`.

## 4. Definition of Done
- Acceptance criteria satisfied and verification command (`<test command>`) passes.
- After substantial changes (feature, architecture/interface/config change, or milestone end), update only the touched `.co-evo/modules/<module>.md` and refresh `.co-evo/state.md` (`<= 40` lines).
