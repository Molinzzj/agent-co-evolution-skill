# `<ops-workspace-name>` — Remote Operations Rules

## 1. Execution Topology & Safety
- **Local Workspace**: Rules and `.co-evo/` service dossiers live locally and are edited with local file tools.
- **Remote Commands**: Run server checks and changes via `ssh <host-alias> "<cmd>"` (on Windows PowerShell, pipe scripts containing `$` or multiple lines through `Get-Content -Raw .\script.sh | ssh <host-alias> "tr -d '\r' | bash -s"`).
- **Non-Blocking Sudo**: Probe with `ssh <host-alias> "sudo -n true"` before elevated commands; if passwordless sudo is unavailable, hand the exact `sudo` command to the user instead of blocking.

## 2. On-Demand Service Dossiers
- Read `.co-evo/state.md` (or `<project-skills-dir>/ops-guide/SKILL.md` in legacy mode) first, then load ONLY the single `modules/<service>.md` (or `references/<service>.md`) required for the active task.

## 3. High-Risk Guards & Two-Way Sync
- Back up configs, validate syntax, and verify mount points before modifying system, network, firewall, or storage settings; ask for confirmation before reloading network/firewall rules.
- Zero plaintext secrets: record only remote `.env` paths and variable names.
- Refresh the touched service dossier and state snapshot after every real config or port change.
