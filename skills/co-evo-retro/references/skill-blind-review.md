# Single-Skill Authoring & Isolated Blind Review

Read this reference on demand when authoring a new Skill, slimming down an existing Skill, or rewriting external ideas into a clean Skill.

> **Security boundary**: If installing or updating an existing third-party Skill, MCP server, Plugin, or Hook, run `co-evo-audit` first instead of this flow.

---

## 1. Four-Dimension Quality Checklist

### 1. Structure & Triggering
- Frontmatter starts with `name` (lowercase kebab-case matching parent folder) and a single-line double-quoted `description` (no multiline `>-`, `>`, or `|` folded blocks).
- `description` states **what it does + when to trigger + key domain terms** (`<= 300` chars) without colliding with sibling skills.
- Keep main `SKILL.md` `<= 70` lines; move long tables, rubrics, or templates into sibling `references/` or `assets/`.
- Any template `SKILL.md` inside `assets/` must end with `.tmpl` so scanners never treat it as a live Skill.

### 2. Scope & Failure Boundaries
- State clearly when to use the skill and when **not** to use it.
- Call out common failure modes, prohibited actions, and exact fallbacks.
- Pair critical steps with verifiable commands or explicit exit checks instead of vague prose.

### 3. Signal Density
- Omit textbook basics the model already knows.
- Avoid corporate buzzwords and duplicated instructions across sections.
- Keep only concrete decision forks, paths, scripts, and constraints.

### 4. Executability & Safety
- All paths, flags, and commands must be valid on target platforms and use LF line endings.
- Zero plaintext passwords, API keys, tokens, private keys, personal domains, or private IPs.
- Respect local-read and token-budget rules (never tell the agent to read entire repos or loop unboundedly).

---

## 2. Context-Isolated Blind Review Workflow

1. **Trim before reviewing**: Prepare the clean candidate `SKILL.md` (and any referenced files).
2. **Isolate the reviewer** (prevents confirmation bias from author discussion):
   - Launch a read-only subagent (default lightweight model; stronger model if user requests deep audit) or open a fresh blank session.
   - Pass **ONLY 3 inputs**: (a) 1-sentence goal (what + when); (b) path to this checklist; (c) the clean draft text (plus sibling `name + description` list if checking trigger overlap).
   - **Never pass** main-session chat history, revision rounds, or author self-justifications.
3. **Single-Round Revision Cap**:
   - **PASS** or suggestions only: show the draft diff + review summary and wait for user approval before saving.
   - **Critical blockers**: fix at most **1 round** (no infinite revision loops), then present updated diff + blocker resolution summary to the user.

---

## 3. Blind Reviewer Prompt Template

```text
You are an independent Skill blind reviewer. Critique strictly against the goal and checklist—be direct and blunt.

1. Read checklist: <path-to-skill-blind-review.md>
2. If checking trigger collisions, inspect only the attached sibling `name + description` list.
3. Goal (one sentence): <WHAT / WHEN>
4. Clean draft to review:
<paste SKILL.md and required references>

Reply concisely in this exact format:
- Verdict: PASS / NEEDS_REVISION
- [Blocker] (must fix, with location and concrete fix; or "None")
- [Suggestion] (optional improvements; or "None")
- One-sentence summary
```
