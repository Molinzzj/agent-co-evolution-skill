# `<project-name>` Project State

> Canonical source: `.co-evo/state.md` (keep snapshot `<= 40` lines; zero plaintext secrets, tokens, or private IPs).

## Snapshot (<= 40 lines)
- **Phase**: P0 Initialized
- **Recent Verified Change**: Scaffolded host-neutral `.co-evo/` project brain
- **In Progress / Next**: Confirm initial goals and start implementation
- **Blockers**: None
- **Key Decisions**: ADR-001 Initialize `.co-evo/` canonical project memory
- **Last Self-Check**: YYYY-MM-DD | `<test-command>` | Initialized

## Module Index
> Read ONLY the specific `modules/<module>.md` matched by the current task. Never preload all module files.

| Module | Responsibility | Key Entry / Location | Detail File |
| :--- | :--- | :--- | :--- |
| `<module>` | `<one-line role>` | `<src/module or port>` | [modules/_template.md](modules/_template.md) |

## Sync Rule
- After substantial changes (new feature, interface/config change, or milestone end), overwrite only the touched `modules/<module>.md` with current verified truth and refresh the snapshot above.
- Record major trade-offs as ADRs in `decisions.md` (or `docs/decisions.md` in standard tier); keep only 1-line `ADR-xxx` summaries here.
