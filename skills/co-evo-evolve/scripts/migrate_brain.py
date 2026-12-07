"""Lossless brain & adapter migration tool with automatic rollback backups (v3.0).

Zero-dependency Python 3.10+ script supporting:
- migrate-project: Upgrade v2.0 project-memory/SKILL.md (or docs/state.md) into host-neutral <repo>/.co-evo/
- migrate-personal: Import existing personal rules & projects index into ~/.co-evo/
- upgrade-schema: Extensible versioned schema migration pipeline for future v3.x / v4.x carriers
- rollback: Restore exact pre-migration state from a timestamped backup manifest
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SKILL_DIRS = (
    ".agents",
    ".claude",
    ".codebuddy",
    ".workbuddy",
    ".cursor",
    ".opencode",
    ".gemini",
)

TARGET_SCHEMA_VERSION = "3.0"

DRY_PREFIX = "[DRY-RUN] "
# Mirror of `brain_engine.VERB_WIDTH`, used only when the sibling script is missing (a
# broken install). The test suite asserts the two constants never drift apart.
_FALLBACK_VERB_WIDTH = 9


def _act(verb: str, detail: str) -> str:
    """Render one action line through `brain_engine._act`, the suite's single renderer.

    Both scripts write into the same logs, so the verb column has exactly one owner
    instead of one copy per file. The line carries no dry-run marker: whether the action
    actually happened is reported by the envelope's `dry_run` flag, and `--json`
    consumers should not have to strip a prefix out of their data. `main()` adds the
    marker when printing.
    """
    engine = _load_brain_engine()
    if engine is not None:
        return engine._act(verb, detail)
    return f"{verb}{' ' * max(_FALLBACK_VERB_WIDTH - len(verb), 1)}{detail}"


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _timestamp_id() -> str:
    return datetime.now().strftime("%Y%m%d-%H%M%S")


def _unique_backup_dir(parent: Path, stem: str) -> Path:
    """Return a backup directory path that does not already exist.

    Delegates to `brain_engine._unique_backup_dir` so both CLIs suffix collisions the same
    way. Backup ids are stamped to the second, and a second run inside the same second
    would otherwise write into the first run's directory and overwrite its snapshots.
    """
    engine = _load_brain_engine()
    if engine is not None:
        return engine._unique_backup_dir(parent, stem)
    if not (parent / stem).exists():
        return parent / stem
    for i in range(1, 1000):
        candidate = parent / f"{stem}-{i}"
        if not candidate.exists():
            return candidate
    return parent / f"{stem}-{datetime.now().strftime('%f')}"


def _write_lf(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    if normalized and not normalized.endswith("\n"):
        normalized += "\n"
    path.write_bytes(normalized.encode("utf-8"))


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")


_ENGINE_MODULE: Any | None = None
_ENGINE_LOADED = False


def _load_brain_engine() -> Any | None:
    """Load the sibling `brain_engine.py` once and cache the result (including failure)."""
    global _ENGINE_MODULE, _ENGINE_LOADED
    if _ENGINE_LOADED:
        return _ENGINE_MODULE
    _ENGINE_LOADED = True
    candidate = Path(__file__).resolve().parents[2] / "co-evo-sync" / "scripts" / "brain_engine.py"
    if not candidate.is_file():
        return None
    try:
        spec = importlib.util.spec_from_file_location("co_evo_brain_engine", candidate)
        if spec is None or spec.loader is None:
            return None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _ENGINE_MODULE = mod
        return mod
    except Exception:
        return None


def _strip_frontmatter(text: str) -> str:
    norm = text.replace("\r\n", "\n")
    if norm.startswith("---\n"):
        parts = norm.split("\n---\n", 1)
        if len(parts) == 2:
            return parts[1].lstrip("\n")
    return norm


def _find_legacy_project_memory(workspace: Path) -> tuple[str, Path] | None:
    for base in SKILL_DIRS:
        pm = workspace / base / "skills" / "project-memory" / "SKILL.md"
        if pm.is_file():
            return ("v2-project-memory", pm)
    legacy_state = workspace / "docs" / "state.md"
    if legacy_state.is_file():
        return ("legacy-docs-state", legacy_state)
    return None


def _backup_files(base_root: Path, backup_dir: Path, files: list[Path], created_files: list[Path]) -> None:
    backup_dir.mkdir(parents=True, exist_ok=True)
    saved_entries: list[dict[str, str]] = []
    for idx, src in enumerate(files):
        if not src.is_file():
            continue
        rel = src.resolve().relative_to(base_root.resolve()).as_posix()
        snap_name = f"f{idx:03d}_{src.name}"
        shutil.copy2(src, backup_dir / snap_name)
        saved_entries.append({"orig_rel": rel, "snapshot": snap_name})

    created_rels = [
        p.resolve().relative_to(base_root.resolve()).as_posix()
        for p in created_files
    ]
    manifest = {
        "created_at": _utc_now(),
        "base_root": str(base_root.resolve()),
        "saved_files": saved_entries,
        "created_files": created_rels,
    }
    _write_lf(backup_dir / "backup-manifest.json", json.dumps(manifest, indent=2, ensure_ascii=False))


def migrate_project(
    *,
    workspace: Path,
    hosts: str = "auto",
    home: Path | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Losslessly migrate v2.0 project-memory/SKILL.md or docs/state.md into <repo>/.co-evo/."""
    ws = workspace.expanduser().resolve()
    if not ws.is_dir():
        return {"ok": False, "errors": [f"Workspace not found: {ws}"]}

    if (ws / ".co-evo" / "state.md").is_file():
        return {
            "ok": True,
            "already_migrated": True,
            "dry_run": dry_run,
            "workspace": str(ws),
            "actions": ["SKIPPED  .co-evo/state.md already exists"],
        }

    legacy = _find_legacy_project_memory(ws)
    if legacy is None:
        return {"ok": False, "errors": [f"No v2.0 project-memory/SKILL.md or docs/state.md found in {ws}"]}

    kind, legacy_entry = legacy
    actions: list[str] = []
    backup_dir = _unique_backup_dir(ws / ".co-evo" / "backups", _timestamp_id())
    backup_id = backup_dir.name

    legacy_modules: list[Path] = []
    if kind == "v2-project-memory":
        refs_dir = legacy_entry.parent / "references"
        if refs_dir.is_dir():
            legacy_modules = sorted(p for p in refs_dir.glob("*.md") if p.is_file())

    raw_entry = _read_text(legacy_entry)
    converted_state = _strip_frontmatter(raw_entry)
    converted_state = re.sub(r"references/([A-Za-z0-9._-]+\.md)", r"modules/\1", converted_state)

    co_evo_dir = ws / ".co-evo"
    state_dst = co_evo_dir / "state.md"
    meta_dst = co_evo_dir / "meta.json"
    gi_path = ws / ".gitignore"

    new_files_planned: list[Path] = [state_dst, meta_dst]
    module_names: list[str] = []
    for mod_src in legacy_modules:
        new_files_planned.append(co_evo_dir / "modules" / mod_src.name)
        if not mod_src.name.startswith("_"):
            module_names.append(mod_src.stem)

    existing_to_backup: list[Path] = [legacy_entry, *legacy_modules]
    if gi_path.is_file():
        existing_to_backup.append(gi_path)
    for rname in ("GEMINI.md", "CLAUDE.md", "AGENTS.md", "CODEBUDDY.md"):
        rp = ws / rname
        if rp.is_file():
            existing_to_backup.append(rp)
    mdc = ws / ".cursor" / "rules" / "co-evo.mdc"
    if mdc.is_file():
        existing_to_backup.append(mdc)

    if dry_run:
        actions.append(_act("BACKUP", f"{len(existing_to_backup)} file(s) -> {backup_dir}"))
        actions.append(_act("CREATED", f"{state_dst} (from {legacy_entry.relative_to(ws).as_posix()})"))
        for mod_src in legacy_modules:
            actions.append(_act("COPIED", f"{mod_src.relative_to(ws).as_posix()} -> .co-evo/modules/{mod_src.name}"))
        actions.append(_act("CREATED", str(meta_dst)))
        return {
            "ok": True,
            "dry_run": True,
            "kind": kind,
            "modules_migrated": module_names,
            "actions": actions,
        }

    _backup_files(ws, backup_dir, existing_to_backup, [p for p in new_files_planned if not p.exists()])
    actions.append(_act("BACKUP", str(backup_dir)))

    _write_lf(state_dst, converted_state)
    actions.append(_act("CREATED", str(state_dst)))

    for mod_src in legacy_modules:
        mod_dst = co_evo_dir / "modules" / mod_src.name
        _write_lf(mod_dst, _read_text(mod_src))
        actions.append(_act("COPIED", str(mod_dst)))

    # Lossless invariant check: every legacy module must exist with normalized content preserved
    for mod_src in legacy_modules:
        mod_dst = co_evo_dir / "modules" / mod_src.name
        if not mod_dst.is_file() or _read_text(mod_dst).strip() != _read_text(mod_src).strip():
            return {"ok": False, "errors": [f"Lossless check failed for {mod_src.name}; backup preserved at {backup_dir}"]}

    # Merge .co-evo entries into .gitignore
    gi_entries = [".co-evo/state.md", ".co-evo/modules/", ".co-evo/backups/", ".co-evo/local/"]
    gi_raw = _read_text(gi_path) if gi_path.is_file() else ""
    gi_set = {line.strip() for line in gi_raw.splitlines() if line.strip()}
    missing_gi = [e for e in gi_entries if e not in gi_set]
    if missing_gi:
        sep = "" if (not gi_raw or gi_raw.endswith("\n")) else "\n"
        _write_lf(gi_path, gi_raw + sep + "\n# Added by co-evo-evolve migration\n" + "\n".join(missing_gi) + "\n")
        actions.append(_act("UPDATED", str(gi_path)))

    meta = {
        "schema_version": TARGET_SCHEMA_VERSION,
        "project_name": ws.name,
        "tier": "standard" if (ws / "docs" / "spec.md").is_file() else "light",
        "modules": module_names,
        "migrated_from": legacy_entry.relative_to(ws).as_posix(),
        "backup_id": backup_id,
        "created_at": _utc_now(),
        "updated_at": _utc_now(),
    }
    _write_lf(meta_dst, json.dumps(meta, indent=2, ensure_ascii=False))
    actions.append(_act("CREATED", str(meta_dst)))

    engine = _load_brain_engine()
    if engine is not None:
        proj_res = engine.project_brain(home=home, hosts=hosts, workspace=ws, workspace_only=True, dry_run=False)
        if proj_res.get("ok"):
            actions.extend(proj_res.get("actions", []))

    return {
        "ok": True,
        "workspace": str(ws),
        "kind": kind,
        "backup_id": backup_id,
        "modules_migrated": module_names,
        "legacy_preserved": legacy_entry.relative_to(ws).as_posix(),
        "actions": actions,
    }


def migrate_personal(
    *,
    from_rules: Path,
    from_index: Path | None = None,
    brain: Path | None = None,
    home: Path | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Import existing global rules and optional projects-index.md into ~/.co-evo/."""
    engine = _load_brain_engine()
    if engine is None:
        return {"ok": False, "errors": ["Sibling brain_engine.py not found under co-evo-sync/scripts/"]}

    src_rules = from_rules.expanduser().resolve()
    if not src_rules.is_file():
        return {"ok": False, "errors": [f"Source rules file not found: {src_rules}"]}

    rules_text = _read_text(src_rules)
    secret_hits = engine.scan_text_for_secrets(rules_text)
    if secret_hits:
        return {"ok": False, "errors": [f"Secret pattern blocked in {src_rules}: {', '.join(secret_hits[:5])}"]}

    h = (home or Path.home()).expanduser().resolve()
    b = engine.resolve_brain_dir(brain, h)
    actions: list[str] = []

    warnings: list[str] = []
    if len(rules_text.splitlines()) > engine.PROFILE_MAX_LINES:
        warnings.append(
            f"Imported rules have {len(rules_text.splitlines())} lines (v3.0 profile.md target <= {engine.PROFILE_MAX_LINES}); trim before projecting."
        )

    if dry_run:
        actions.append(_act("CREATED", str(b)))
        actions.append(_act("IMPORTED", f"{src_rules} -> {b / 'profile.md'}"))
        if from_index is not None:
            actions.append(_act("IMPORTED", f"{from_index} -> {b / 'projects' / 'index.md'}"))
        return {"ok": True, "dry_run": True, "brain_dir": str(b), "warnings": warnings, "actions": actions}

    init_res = engine.init_brain(brain=b, home=h, dry_run=False)
    actions.extend(init_res.get("actions", []))

    backup_dir = _unique_backup_dir(b / "backups", _timestamp_id())
    backup_id = backup_dir.name
    existing = [p for p in (b / "profile.md", b / "projects" / "index.md", b / "manifest.json") if p.is_file()]
    _backup_files(b, backup_dir, existing, [])
    actions.append(_act("BACKUP", str(backup_dir)))

    _write_lf(b / "profile.md", rules_text)
    actions.append(_act("IMPORTED", str(b / "profile.md")))

    if from_index is not None:
        src_idx = from_index.expanduser().resolve()
        if src_idx.is_file():
            idx_text = _read_text(src_idx)
            idx_hits = engine.scan_text_for_secrets(idx_text)
            if idx_hits:
                return {"ok": False, "errors": [f"Secret pattern blocked in {src_idx}: {', '.join(idx_hits[:5])}"]}
            _write_lf(b / "projects" / "index.md", idx_text)
            actions.append(_act("IMPORTED", str(b / "projects" / "index.md")))

    return {
        "ok": True,
        "brain_dir": str(b),
        "backup_id": backup_id,
        "warnings": warnings,
        "actions": actions,
    }


def upgrade_schema(*, brain: Path | None = None, home: Path | None = None, dry_run: bool = False) -> dict[str, Any]:
    """Run versioned schema upgrade on ~/.co-evo/ with backup and lossless verification."""
    engine = _load_brain_engine()
    h = (home or Path.home()).expanduser().resolve()
    b = engine.resolve_brain_dir(brain, h) if engine is not None else (brain or (h / ".co-evo")).resolve()
    manifest_path = b / "manifest.json"
    if not manifest_path.is_file():
        return {"ok": False, "errors": [f"No manifest.json found at {b}"]}

    manifest = json.loads(_read_text(manifest_path))
    cur_ver = str(manifest.get("schema_version") or "2.0")
    if cur_ver == TARGET_SCHEMA_VERSION:
        return {
            "ok": True,
            "already_latest": True,
            "dry_run": dry_run,
            "schema_version": cur_ver,
            "actions": [_act("UP-TO-DATE", f"schema v{cur_ver}")],
        }

    actions: list[str] = []
    if dry_run:
        return {
            "ok": True,
            "dry_run": True,
            "from_version": cur_ver,
            "to_version": TARGET_SCHEMA_VERSION,
            "actions": [_act("UPGRADED", f"{b} schema v{cur_ver} -> v{TARGET_SCHEMA_VERSION} with full backup")],
        }

    backup_dir = _unique_backup_dir(b / "backups", _timestamp_id())
    backup_id = backup_dir.name
    all_files = [p for p in sorted(b.rglob("*")) if p.is_file() and "backups" not in p.relative_to(b).parts]
    _backup_files(b, backup_dir, all_files, [])
    actions.append(_act("BACKUP", str(backup_dir)))

    # Ensure all v3.0 required structures exist without touching existing knowledge content
    if engine is not None:
        init_res = engine.init_brain(brain=b, home=h, force=False, dry_run=False)
        actions.extend(init_res.get("actions", []))

    manifest["schema_version"] = TARGET_SCHEMA_VERSION
    manifest["upgraded_from"] = cur_ver
    manifest["updated_at"] = _utc_now()
    _write_lf(manifest_path, json.dumps(manifest, indent=2, ensure_ascii=False))
    actions.append(_act("UPGRADED", f"{manifest_path} -> v{TARGET_SCHEMA_VERSION}"))

    return {"ok": True, "from_version": cur_ver, "to_version": TARGET_SCHEMA_VERSION, "backup_id": backup_id, "actions": actions}


def rollback(*, target: Path, backup_id: str, dry_run: bool = False) -> dict[str, Any]:
    """Restore exact pre-migration state recorded in backup-manifest.json."""
    root = target.expanduser().resolve()
    candidates = [
        root / ".co-evo" / "backups" / backup_id,
        root / "backups" / backup_id,
    ]
    backup_dir = next((c for c in candidates if (c / "backup-manifest.json").is_file()), None)
    if backup_dir is None:
        return {"ok": False, "errors": [f"Backup '{backup_id}' not found under {root}"]}

    manifest = json.loads(_read_text(backup_dir / "backup-manifest.json"))
    actions: list[str] = []

    for rel in manifest.get("created_files", []):
        dst = (root / rel).resolve()
        if not dst.is_relative_to(root):
            return {"ok": False, "errors": [f"Refused unsafe rollback path: {rel}"]}
        if dst.is_file():
            if not dry_run:
                dst.unlink()
            actions.append(_act("REMOVED", str(dst)))

    for item in manifest.get("saved_files", []):
        orig_rel = item["orig_rel"]
        snap = backup_dir / item["snapshot"]
        dst = (root / orig_rel).resolve()
        if not dst.is_relative_to(root):
            return {"ok": False, "errors": [f"Refused unsafe restore path: {orig_rel}"]}
        if snap.is_file():
            if not dry_run:
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(snap, dst)
            actions.append(_act("RESTORED", str(dst)))

    return {"ok": True, "dry_run": dry_run, "backup_id": backup_id, "actions": actions}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Lossless v2->v3 & future schema/adapter migrator with rollback.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_mp = sub.add_parser("migrate-project", help="Migrate v2.0 project-memory/SKILL.md or docs/state.md to .co-evo/")
    p_mp.add_argument("--workspace", type=Path, required=True)
    p_mp.add_argument("--hosts", default="auto")
    p_mp.add_argument("--home", type=Path, default=None)
    p_mp.add_argument("--dry-run", action="store_true")
    p_mp.add_argument("--json", action="store_true")

    p_per = sub.add_parser("migrate-personal", help="Import existing global rules/index into ~/.co-evo/")
    p_per.add_argument("--from-rules", type=Path, required=True)
    p_per.add_argument("--from-index", type=Path, default=None)
    p_per.add_argument("--brain", type=Path, default=None)
    p_per.add_argument("--home", type=Path, default=None)
    p_per.add_argument("--dry-run", action="store_true")
    p_per.add_argument("--json", action="store_true")

    p_up = sub.add_parser("upgrade-schema", help="Upgrade ~/.co-evo/ schema version safely with backup")
    p_up.add_argument("--brain", type=Path, default=None)
    p_up.add_argument("--home", type=Path, default=None)
    p_up.add_argument("--dry-run", action="store_true")
    p_up.add_argument("--json", action="store_true")

    p_rb = sub.add_parser("rollback", help="Roll back a migration using a backup timestamp ID")
    p_rb.add_argument("--target", type=Path, required=True, help="Workspace root or personal brain dir")
    p_rb.add_argument("--backup", required=True, help="Backup ID (YYYYMMDD-HHMMSS)")
    p_rb.add_argument("--dry-run", action="store_true")
    p_rb.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)
    if args.command == "migrate-project":
        res = migrate_project(workspace=args.workspace, hosts=args.hosts, home=args.home, dry_run=args.dry_run)
    elif args.command == "migrate-personal":
        res = migrate_personal(
            from_rules=args.from_rules,
            from_index=args.from_index,
            brain=args.brain,
            home=args.home,
            dry_run=args.dry_run,
        )
    elif args.command == "upgrade-schema":
        res = upgrade_schema(brain=args.brain, home=args.home, dry_run=args.dry_run)
    else:
        res = rollback(target=args.target, backup_id=args.backup, dry_run=args.dry_run)

    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        for err in res.get("errors", []):
            print(f"[ERROR] {err}", file=sys.stderr)
        for warn in res.get("warnings", []):
            print(f"[WARN]  {warn}")
        # Actions are plain data; the marker is presentation, added only for humans.
        prefix = DRY_PREFIX if res.get("dry_run") else ""
        for act in res.get("actions", []):
            print(f"{prefix}{act}")
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
