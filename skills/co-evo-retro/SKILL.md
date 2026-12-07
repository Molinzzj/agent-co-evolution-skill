---
name: co-evo-retro
description: "Capture a verified habit, cross-project pattern, or human growth insight into ~/.co-evo/, run two-way milestone retros & health checks, or blind-review a Skill. 顺手记录习惯/解法/人类成长笔记、双向阶段复盘体检及单Skill盲审。"
license: MIT
compatibility: "Works with any Agent Skills client. Scripts require Python 3.10+."
metadata:
  author: Molinzzj
  version: "3.0.3"
---

# Bidirectional Growth, Retro & Skill Review (`co-evo-retro`)

> Always converse and write user-facing notes in the user's active language.

Zero overhead during normal coding; activate only after a reusable correction/insight, at milestone retros, or when authoring/reviewing a Skill.

## Mode 1: One-Line Micro-Capture (After Completing Current Task)
When the user corrects a reusable workflow habit, solves a cross-project gotcha, or discovers a meaningful mental model / blind spot:
1. **Finish the active task first** — never interrupt coding or silently mutate `~/.co-evo/`.
2. **Append 1 concise line at the end of your reply**:
   `Save to ~/.co-evo? [<profile|pattern|growth>: <one-line summary>]`
3. Once the user confirms, record atomically (and auto-project all hosts when updating `profile`):
   ```bash
   python ../co-evo-sync/scripts/brain_engine.py remember --kind profile --entry "<rule>" --project-after
   python ../co-evo-sync/scripts/brain_engine.py remember --kind pattern --title "<title>" --tags "<t1,t2>" --summary "<summary>" --body "<guidance>"
   python ../co-evo-sync/scripts/brain_engine.py remember --kind growth --category <model|blindspot|focus|milestone> --entry "<note>"
   ```

## Mode 2: Two-Way Milestone Retro & Brain Health Check
1. **Run deterministic health diagnostics**:
   ```bash
   python scripts/rule_health_check.py --brain ~/.co-evo --skills-dir <skills-dir> --project <repo>
   ```
2. **Promote only verified experience (3 tiers)**:
   - **Project (`.co-evo/`)**: Workspace-specific paths, constraints, and ADRs.
   - **Cross-project (`~/.co-evo/patterns/` & `projects/index.md`)**: Reusable fixes and gotchas (lazy-loaded via index, never preloaded).
   - **Global Profile (`~/.co-evo/profile.md`, `<= 50` lines)**: Must be proven in real work and reusable across `>= 2` projects; show diff/summary before editing, then project across hosts (`co-evo-sync`).
3. **Human Growth Check (Restrained, Never Preachy)**:
   - Briefly review `~/.co-evo/growth/compass.md` (`<= 50` lines): add newly mastered mental models (useful for future analogies), flag any repeated decision blind spot from this milestone, and prune completed focus items. Log 1-line milestones in `growth/log.md`.

## Mode 3: Isolated Single-Skill Blind Review
Read [references/skill-blind-review.md](references/skill-blind-review.md) on demand and delegate 1 round of context-isolated review (no main-session history or author self-praise).
