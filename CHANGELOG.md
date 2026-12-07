# Changelog

All notable changes to `agent-co-evolution-skill` are documented in this file.

> **v3.x Schema Freeze**: The `~/.co-evo/` and `<repo>/.co-evo/` directory layouts and `schema_version: "3.0"` file formats are frozen for the entire v3.x series. Subsequent v3.x releases are strictly backward-compatible bug fixes and additive enhancements.

## [3.0.1] - 2026-12-07

### Fixed
- **Context-aware security pre-scan (`audit_extension.py`)**: Differentiate test fixtures (`tests/`), regex pattern definitions (`re.compile(...)`), leading Python module docstrings, and inline backtick mentions in Markdown prose from executable payloads—eliminating false `BLOCK` verdicts on self-scans while keeping `BLOCK`/`HIGH` enforcement intact for real executable scripts, manifests, prompt injections, and stealth Unicode controls.
- **Security gate alignment (`co-evo-evolve`)**: Aligned `co-evo-evolve/SKILL.md` and `evolution-rubric.md` with `co-evo-audit`: reject `BLOCK` outright and require explicit semantic review plus user approval for `HIGH`.
- **Line-ending preservation (`brain_engine.py`, `scaffold_project.py`)**: Preserve existing CRLF or LF line endings when updating host rule files so dotfiles repos do not get whole-file diff noise.
- **First-touch host rule backup (`brain_engine.py`)**: Automatically back up existing non-managed host rule files byte-for-byte into `~/.co-evo/backups/pre-project-<timestamp>/` (or `<repo>/.co-evo/backups/`) before inserting the first managed block.
- **Template placeholder guard (`brain_engine.py`)**: Block projecting unfilled template placeholders (such as `<OS / Shell / primary tools or domains>`) into host global rules by default. Added `init --env "<summary>"` for clean one-line setup, `--allow-placeholders` as an explicit override, and `--workspace-only` for project migrations (`migrate_brain.py`).
- **Cross-platform hook launcher (`hooks/hooks.json`)**: Prefer `python3` with automatic fallback to `python` across macOS, Linux, and Windows shells.

### Added
- Cross-platform GitHub Actions CI matrix (`ubuntu-latest` + `windows-latest`, Python 3.11 & 3.12) running `unittest`, strict self-audit, and skill health checks.
- Clear **"When to Use (and When Not To)"** applicability guidance in `README.md` and `README_CN.md`.
- Regression tests covering strict self-audit, malicious payload enforcement, CRLF preservation, first-touch backups, placeholder blocking, and cross-platform hook wiring.

## [3.0.0] - 2026-12-07

### Changed (Breaking Architecture Upgrade, with Lossless v2 Migrator & Rollback)
- Introduced carrier-agnostic `~/.co-evo/` personal brain and `<repo>/.co-evo/` project brain (`schema_version: "3.0"`).
- Added multi-host managed-block projection (`brain_engine.py`) across 8 AI hosts without symlinks.
- Added 4-layer bidirectional human-AI growth model (`profile.md`, indexed `patterns/`, `growth/compass.md` + `growth/log.md`, `projects/index.md`).
- Added `co-evo-evolve` with throttled Capability Radar, 5-axis rubric, and lossless v2-to-v3 migrator with timestamped rollback backups.

## [2.0.0] - 2026-12-06

### Changed
- Refactored into a 5-skill suite (`co-evo-init`, `co-evo-memory`, `co-evo-retro`, `co-evo-audit`, `co-evo-sync`) with unified `SessionStart` hook and deterministic Python scripts.

## [1.4.x] - 2026-12-06

### Added
- WorkBuddy Desktop & CLI support, host-native memory guidance, throttled GitHub update checker, and hardened secret scanner.
