---
name: co-evo-sync
description: "Project ~/.co-evo/ across installed AI hosts, back up sanitized brain to a private Git mirror, restore on a new machine, or commit with separate Agent Git attribution. 跨AI宿主同步投影个人大脑、脱敏备份到Git镜像仓、换机还原及独立Agent署名。"
license: MIT
compatibility: "Works with any Agent Skills client. Scripts require Python 3.10+ (and Git for backup/restore)."
metadata:
  author: Molinzzj
  version: "3.2.0"
---

# Multi-Host Projection, Backup & Agent Attribution (`co-evo-sync`)

> Always converse and write user-facing explanations in the user's active language.

Keep `~/.co-evo/` as the single source of truth. Never run `git init` directly inside vendor folders (`~/.gemini`, `~/.claude`, etc.).

## 1. Cross-Host Projection (Same Machine)
Compile `~/.co-evo/profile.md` (`<= 50` lines) into idempotent managed blocks (`<!-- co-evo:managed:start --> ... <!-- co-evo:managed:end -->`) across all detected AI hosts without disturbing existing user rules:
```bash
python scripts/brain_engine.py detect
python scripts/brain_engine.py project --hosts auto --dry-run
python scripts/brain_engine.py project --hosts auto
```
- For Cursor global rules (UI-only), tell the user `~/.co-evo/exports/cursor-user-rules.txt` was updated for one-click paste; project-level `.cursor/rules/co-evo.mdc` updates automatically when `--workspace <repo>` is passed.
- **Reference-only hosts**: WorkBuddy Desktop keeps its own memory file and rewrites it on its own schedule, so no managed block is written there. Its projection is a `REFERENCE` action pointing at `~/.co-evo/profile.md`, surfaced by the `SessionStart` hook. Never hand-edit a host's memory file to make the profile "show up".

## 1.1 Output Contract (all scripts)
Every action line is `VERB` + padding to column 9 + detail, rendered by one helper (`brain_engine._act`); `migrate_brain.py` and `scaffold_project.py` delegate to it. Two rules keep the logs machine-readable:
- **`actions` are plain data in `--json`**: no `[DRY-RUN] ` marker inside the strings. The envelope's `dry_run` field says whether they happened.
- **The marker is presentation only**: text output prefixes every action with `[DRY-RUN] ` when `dry_run` is true, so a preview differs from the real run by the prefix and nothing else.

## 2. Sanitized Git Mirror Backup & New-Machine Restore
1. **Initialize mirror repo** (once):
   ```bash
   python scripts/memory_sync_template.py init-config --dir <mirror-repo>
   ```
   Put personal domains, private IPs, and confidential names into gitignored `.sync-denylist.local`.
2. **Sync & mandatory leak scan** (exit code must be `0`; zero-echo reporting):
   ```bash
   python scripts/memory_sync_template.py sync --config <mirror-repo>/sync_config.json --dry-run
   python scripts/memory_sync_template.py sync --config <mirror-repo>/sync_config.json
   ```
   Show `git status --short` and `git diff --stat`; **wait for explicit user confirmation before `git push`**.
3. **Restore on a new machine**:
   ```bash
   python scripts/memory_sync_template.py restore --config <mirror-repo>/sync_config.json
   python scripts/brain_engine.py project --hosts auto
   ```

## 3. Separate Per-Commit Agent Git Attribution
Never mutate the user's global `git config user.name` or `user.email`. Inject per commit:
```bash
git -c user.name="<Agent-Display-Name>" \
    -c user.email="<agent-noreply@users.noreply.github.com>" \
    commit -m "<type>: <subject>" \
    -m "Co-authored-by: <User-Handle> <<github-id>+<User-Handle>@users.noreply.github.com>"
```

## 4. Manual Upstream Update Check
```bash
python scripts/check_update.py --force --format text
```
