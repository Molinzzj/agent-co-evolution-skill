---
name: co-evo-memory
description: "Probe or refresh host-neutral .co-evo/ project memory, search cross-project patterns on demand, and guard scope when requirements fork. 项目.co-evo记忆探测与增量压缩、跨项目经验检索及需求跑偏范围守卫。"
license: MIT
compatibility: "Works with any Agent Skills client. Scripts require Python 3.10+."
metadata:
  author: Molinzzj
  version: "3.3.0"
---

# Project Memory, Pattern Recall & Scope Guard (`co-evo-memory`)

> Always converse and author memory notes in the user's active language.

Keep project truth portable in `<repo>/.co-evo/`, recall past patterns without preloading files, and keep scope disciplined.

## 1. Probe & Refresh Project Memory (`.co-evo/`)
Trigger on **first onboarding of an existing repo**, **substantial changes** (feature, architecture/interface/config change), or **before switching sessions/AIs** (skip for pure Q&A or tiny edits):
1. **Probe entry first**:
   ```bash
   python scripts/session_probe.py --workspace <repo> --format text
   ```
   - Read `.co-evo/state.md` (or legacy fallback) and **ONLY the single matched `.co-evo/modules/<module>.md`** — never preload all modules.
   - If no memory exists yet, consult [references/host-memory-guide.md](references/host-memory-guide.md) and initialize via `co-evo-init` (or migrate v2.0 `project-memory/` via `co-evo-evolve`).
2. **Incremental Refresh**:
   - Overwrite **only touched `.co-evo/modules/<module>.md`** with current verified truth (drop dead trials).
   - Refresh `.co-evo/state.md` snapshot (`<= 40` lines) with changed paths, last verification exit status, and 1-line `ADR-xxx` references.
   - **Security floor**: Never record passwords, tokens, API keys, private keys, private IPs, or confidential values; record `.env` path and variable names only.

## 2. Cross-Project Pattern Recall (On Demand)
Before reinventing a recurring fix or workflow, query `~/.co-evo/patterns/index.json` first (reads metadata only):
```bash
python ../co-evo-sync/scripts/brain_engine.py search-patterns --query "<keywords>" --tags "<tag>"
```
Load ONLY the matched `patterns/<id>.md` file(s) if relevant.

## 3. Opt-In Scope Guard (When `spec.md` Exists or Scope Forks)
1. Check new ideas against `docs/spec.md` (`AC-n`) or the current goal in `.co-evo/state.md`.
2. Record out-of-scope ideas as `- [YYYY-MM-DD] <idea> (<reason>)` in Backlog and **do not implement unapproved scope**.
3. On technical forks, present `<= 3` concise options marking `Recommended`, wait for user approval, and log the decision in `decisions.md` (or `docs/decisions.md`). Never `pip/npm install` dependencies or refactor unrelated modules unasked.
