---
name: co-evo-evolve
description: "Run Capability Radar, evaluate new capabilities stronger than Skill or MCP, and safely migrate adapters or v2->v3 knowledge schemas with rollback. 能力雷达探测、评估超越Skill/MCP的新范式、审批制无损升级知识体系与v2迁移。"
license: MIT
compatibility: "Works with any Agent Skills client. Scripts require Python 3.10+."
metadata:
  author: Molinzzj
  version: "3.0.1"
---

# Paradigm-Agnostic Evolution & Migration (`co-evo-evolve`)

> Always converse and write migration proposals in the user's active language.

Keep canonical knowledge (`~/.co-evo/` and `<repo>/.co-evo/`) durable while letting the delivery/adapter layer evolve whenever stronger native features or post-Skill / post-MCP paradigms mature.

## 1. Sense: Run Capability Radar
Check local host capabilities and throttled official sources (metadata-only; never executes or blindly trusts remote text):
```bash
python scripts/capability_radar.py probe-local
python scripts/capability_radar.py check --ttl-days 14
```
If the user supplies a new protocol spec, release note, or tool URL, inspect it directly instead of waiting for the 14-day window.

## 2. Audit & Evaluate (Anti-Hype + Anti-Poisoning Gate)
1. **Mandatory Security Gate**: Run `co-evo-audit` (`../co-evo-audit/scripts/audit_extension.py`) on any downloaded adapter, tool, or extension spec. Reject `BLOCK` risks outright; require explicit semantic review and user approval for `HIGH` risks.
2. **5-Axis Objective Scoring**: Generate an evaluation sheet and consult [references/evolution-rubric.md](references/evolution-rubric.md):
   ```bash
   python scripts/capability_radar.py evaluate --name "<candidate>" --replaces "<intent-id>" --source "<url>"
   ```
   Adopt ONLY when Security is `LOW`/`MEDIUM`, Maturity `>= 1`, and total score `>= 7/10`.

## 3. Propose with Rollback (Human Approval Required)
Present a concise migration proposal before touching any file:
- Which `capabilities/registry.json` workaround is retired and what replaces it;
- Confirmation that `~/.co-evo/` canonical knowledge stays lossless;
- Exact rollback command (`migrate_brain.py rollback --target <dir> --backup <id>`).

## 4. Execute Lossless Migration & Verify
- **Upgrade v2.0 project (`project-memory/SKILL.md` or `docs/state.md`) to `.co-evo/`**:
  ```bash
  python scripts/migrate_brain.py migrate-project --workspace <repo> --dry-run
  python scripts/migrate_brain.py migrate-project --workspace <repo>
  ```
- **Import legacy personal rules into `~/.co-evo/`**:
  ```bash
  python scripts/migrate_brain.py migrate-personal --from-rules <path> --dry-run
  ```
- **Upgrade brain schema / rollback**:
  ```bash
  python scripts/migrate_brain.py upgrade-schema --dry-run
  python scripts/migrate_brain.py rollback --target <dir> --backup <YYYYMMDD-HHMMSS>
  ```
After any upgrade, run `../co-evo-retro/scripts/rule_health_check.py` and `../co-evo-sync/scripts/brain_engine.py status` to verify zero data loss.
