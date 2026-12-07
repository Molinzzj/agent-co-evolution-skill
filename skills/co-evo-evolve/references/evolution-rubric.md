# Paradigm-Agnostic Evolution Rubric & Adapter Migration Guide

Use this reference when evaluating a candidate capability (such as a host-native feature, new open standard, or a post-Skill / post-MCP mechanism) to decide whether to upgrade an adapter in `capabilities/registry.json`.

## 1. Core Principle: Durable Intent vs. Replaceable Carrier
- **Canonical knowledge never depends on today's carrier**: `~/.co-evo/` (`profile.md`, `patterns/`, `growth/`, `projects/index.md`) and `<repo>/.co-evo/` (`state.md`, `modules/*.md`, `decisions.md`) remain plain, versioned files regardless of whether the delivery layer uses Rules, Skills, Hooks, MCP, or a stronger future protocol.
- **Upgrade the adapter, not the truth**: Every entry in `capabilities/registry.json` pairs a stable `intent` with a replaceable `current_carrier` and an explicit `retirement_trigger`.

## 2. Five-Axis Adoption Rubric (Score 0–2 per Axis, Max 10)

| Axis | 0 (Reject) | 1 (Partial) | 2 (Strong) |
| :--- | :--- | :--- | :--- |
| **1. Friction Reduction** | Adds new setup steps or manual upkeep | Similar effort to today | Eliminates manual hooks, scripts, or sync steps |
| **2. Token & Latency Impact** | Increases startup tokens or tool chatter | Neutral | Measurably lowers startup tokens or tool round-trips |
| **3. Cross-Host Portability** | Locks knowledge inside one vendor | Supported by 1 host with clean fallback | Open standard or natively supported by `>= 2` hosts |
| **4. Maturity & Stability** | Brand-new hype, breaking API, or unmaintained | Beta official feature with clear migration path | Stable official spec or shipping release |
| **5. Security & Privacy** | Fails `co-evo-audit` (`HIGH`/`BLOCK`) or exfiltrates secrets | `MEDIUM` with clear sandboxing | `LOW` risk, local-first, zero plaintext secret exposure |

### Hard Rejection Gates
- **Security**: Any `BLOCK` finding from `co-evo-audit` rejects adoption outright; `HIGH` findings require full semantic review and explicit user approval before continuing.
- **Anti-Hype**: Reject if **Maturity = 0** or total score `< 7 / 10`. Wait and re-check on the next radar cycle.

## 3. Safe Adapter Upgrade & Rollback Protocol
1. **Audit first**: Run `python ../co-evo-audit/scripts/audit_extension.py <spec-or-adapter-path> --strict`.
2. **Present migration diff**: Show the user:
   - Which `intent` in `capabilities/registry.json` is upgrading and what old workaround gets retired;
   - Exact adapter/config files to add or modify;
   - Proof that `~/.co-evo/` and `<repo>/.co-evo/` remain intact;
   - Exact rollback command (`migrate_brain.py rollback --target <dir> --backup <id>`).
3. **Wait for explicit user approval** before modifying adapters, hooks, or schemas.
4. **Execute & Verify**: Create snapshot backup -> apply adapter/schema update -> run `rule_health_check.py` + `brain_engine.py status` -> report verified vs. unverified results honestly.
