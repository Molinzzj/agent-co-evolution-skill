"""Cross-agent sanitized mirror sync, secret scan, and machine restore tool (zero dependencies).

Defaults to syncing the carrier-agnostic canonical personal brain (~/.co-evo/)
while remaining 100% compatible with custom file/directory whitelists.
"""

from __future__ import annotations

import argparse
import filecmp
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

SKIP_DIRS = {".git", "__pycache__", "node_modules"}
BINARY_EXTS = {
    ".png", ".jpg", ".jpeg", ".webp", ".gif", ".ico",
    ".pyc", ".pyo", ".exe", ".dll", ".so", ".zip", ".tar", ".gz",
}

# Action-line rendering, deliberately duplicated per script rather than imported: every
# script here must run standalone with no shared module on sys.path. Same marker and same
# verb field width as `brain_engine.py` and `migrate_brain.py`.
DRY_PREFIX = "[DRY-RUN] "
ACTION_WIDTH = 9


def _line(verb: str, detail: str) -> str:
    """Render one action line; the caller decides whether to prepend `DRY_PREFIX`."""
    return f"{verb}{' ' * max(ACTION_WIDTH - len(verb), 1)}{detail}"


SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("github-token", re.compile(r"\b(?:gho|ghp|ghu|ghs|ghr)_[A-Za-z0-9]{10,}\b")),
    ("github-pat", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{10,}\b")),
    ("api-key-sk", re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b")),
    ("google-api-key", re.compile(r"\bAIza[0-9A-Za-z_-]{20,}\b")),
    ("aws-access-key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("private-key-header", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("private-ipv4-192", re.compile(r"\b192\.168\.\d{1,3}\.\d{1,3}\b")),
    ("private-ipv4-10", re.compile(r"\b10\.\d{1,3}\.\d{1,3}\.\d{1,3}\b")),
    ("private-ipv4-172", re.compile(r"\b172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3}\b")),
    ("tailscale-cgnat-ip", re.compile(r"\b100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3}\b")),
    ("private-ipv6-local", re.compile(r"(?i)\b(?:f[cd][0-9a-f]{2}|fe80):[0-9a-f:]{2,}\b")),
]

PASSWORD_QUOTED_RE = re.compile(
    r"""(?i)["']?\b(?:password|passwd|api_key|apikey|secret_key|access_token|client_secret)\b["']?\s*[:=]\s*["']([^"'\r\n<>{}$]{6,})["']"""
)
PASSWORD_UNQUOTED_RE = re.compile(
    r"""(?i)["']?\b(?:password|passwd|api_key|apikey|secret_key|access_token|client_secret)\b["']?\s*[:=]\s*([A-Za-z0-9._+@!#%^&*-]{6,})(?:\s|$)"""
)
SAFE_PLACEHOLDERS = {
    "<redacted>", "redacted", "example", "placeholder", "changeme",
    "your_password", "******", "undefined", "nullable", "optional",
}

SAMPLE_CONFIG: dict[str, Any] = {
    "mirror_dir": "brain",
    "denylist_file": ".sync-denylist.local",
    "files": [
        {"source": "~/.co-evo/manifest.json", "mirror": "manifest.json"},
        {"source": "~/.co-evo/profile.md", "mirror": "profile.md"},
    ],
    "dirs": [
        {
            "source": "~/.co-evo/patterns",
            "mirror": "patterns",
        },
        {
            "source": "~/.co-evo/growth",
            "mirror": "growth",
        },
        {
            "source": "~/.co-evo/projects",
            "mirror": "projects",
        },
        {
            "source": "~/.co-evo/capabilities",
            "mirror": "capabilities",
            "exclude": ["radar-state.json"],
        },
    ],
}

SAMPLE_DENYLIST = """# Local sensitive denylist (MUST stay in .gitignore; NEVER commit to Git)
# One case-insensitive keyword per line. Any match blocks sync and commit:
# your-personal-domain.example
# confidential-project-codename
"""


def expand_path(raw: str, base: Path | None = None) -> Path:
    """Expand ~ and env vars; resolve relative paths against base."""
    expanded = os.path.expandvars(os.path.expanduser(raw.strip()))
    p = Path(expanded)
    if not p.is_absolute() and base is not None:
        return (base / p).resolve()
    return p.resolve()


def resolve_within(base_dir: Path, raw_rel: str) -> Path:
    """Resolve raw_rel strictly inside base_dir, rejecting path traversal."""
    target = (base_dir / raw_rel).resolve()
    if not target.is_relative_to(base_dir.resolve()):
        raise ValueError(f"Path traversal outside {base_dir}: {raw_rel}")
    return target


def read_text_with_fallback(fpath: Path) -> tuple[str | None, str | None]:
    """Read UTF-8 (with optional BOM) or UTF-16 BOM text files."""
    try:
        raw = fpath.read_bytes()
    except OSError as exc:
        return None, f"read failed ({exc.strerror or exc})"

    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        try:
            return raw.decode("utf-16"), None
        except UnicodeDecodeError:
            return None, "UTF-16 decode failed"
    try:
        return raw.decode("utf-8-sig"), None
    except UnicodeDecodeError:
        return None, "non-UTF-8 encoding"


def load_config(config_path: Path) -> tuple[Path, dict[str, Any]]:
    """Load whitelist sync config JSON and return (repo_root, config_dict)."""
    cfg = json.loads(config_path.read_text(encoding="utf-8-sig"))
    repo_root = (
        expand_path(cfg["repo_root"], config_path.parent)
        if cfg.get("repo_root")
        else config_path.parent.resolve()
    )
    return repo_root, cfg


def load_local_denylist(denylist_path: Path) -> list[tuple[int, str]]:
    """Load gitignored local denylist entries as (line_number, lowercase_term)."""
    if not denylist_path.exists():
        return []
    text, err = read_text_with_fallback(denylist_path)
    if text is None:
        raise ValueError(f"Unable to read local denylist {denylist_path}: {err}")
    entries: list[tuple[int, str]] = []
    for idx, raw in enumerate(text.splitlines(), start=1):
        term = raw.strip()
        if not term or term.startswith("#"):
            continue
        entries.append((idx, term.lower()))
    return entries


def copy_file_if_changed(
    src: Path, dst: Path, backup_existing: bool = False, dry_run: bool = False
) -> str:
    """Copy a single file only when content differs; optionally save .bak backup.

    Returns the action verb. It is the same in both modes on purpose: `dry_run` decides
    whether the copy happens, not what the action is called, so a preview and the run that
    follows it read identically.
    """
    existed = dst.exists()
    if existed and filecmp.cmp(src, dst, shallow=False):
        return "UNCHANGED"
    verb = "UPDATED" if existed else "CREATED"
    if dry_run:
        return verb
    dst.parent.mkdir(parents=True, exist_ok=True)
    if backup_existing and existed:
        shutil.copy2(dst, dst.with_name(dst.name + ".bak"))
    shutil.copy2(src, dst)
    return verb


def _is_excluded(rel: Path, excludes: set[str]) -> bool:
    if not excludes:
        return False
    posix = rel.as_posix()
    return any(
        posix == ex or posix.startswith(ex.rstrip("/") + "/") or rel.name == ex
        for ex in excludes
    )


def sync_tree(
    src_dir: Path,
    dst_dir: Path,
    clean: bool = False,
    backup_existing: bool = False,
    dry_run: bool = False,
    exclude: list[str] | None = None,
) -> tuple[int, int]:
    """Recursively mirror a directory while skipping build/cache dirs and explicit excludes."""
    changed = 0
    cleaned = 0
    if not src_dir.exists():
        print(f"[SKIP] Missing whitelisted directory: {src_dir}")
        return changed, cleaned

    exclude_set = {item.strip() for item in (exclude or []) if item.strip()}
    expected_rel: set[Path] = set()
    for src_file in src_dir.rglob("*"):
        if not src_file.is_file():
            continue
        rel = src_file.relative_to(src_dir)
        if any(part in SKIP_DIRS for part in rel.parts) or _is_excluded(rel, exclude_set):
            continue
        expected_rel.add(rel)
        res = copy_file_if_changed(
            src_file, dst_dir / rel, backup_existing=backup_existing, dry_run=dry_run
        )
        if res != "UNCHANGED":
            changed += 1
            if dry_run:
                print(f"{DRY_PREFIX}{_line(res, str(dst_dir / rel))}")

    if clean and dst_dir.exists():
        for dst_file in list(dst_dir.rglob("*")):
            if dst_file.is_file() and dst_file.relative_to(dst_dir) not in expected_rel:
                cleaned += 1
                if dry_run:
                    print(f"{DRY_PREFIX}{_line('REMOVED', str(dst_file))}")
                else:
                    dst_file.unlink()
    return changed, cleaned


def ensure_gitignore_entries(target_dir: Path, entries: tuple[str, ...]) -> None:
    """Ensure target_dir/.gitignore includes the required sensitive file patterns."""
    gi_file = target_dir / ".gitignore"
    existing_lines = (
        gi_file.read_text(encoding="utf-8-sig").splitlines() if gi_file.exists() else []
    )
    existing_set = {line.strip() for line in existing_lines}
    missing = [item for item in entries if item not in existing_set]
    if not missing:
        return
    new_lines = list(existing_lines)
    if new_lines and new_lines[-1].strip():
        new_lines.append("")
    if "# Local sensitive denylist (NEVER commit to Git)" not in existing_set:
        new_lines.append("# Local sensitive denylist (NEVER commit to Git)")
    new_lines.extend(missing)
    gi_file.write_bytes(("\n".join(new_lines) + "\n").encode("utf-8"))
    print(f"[INIT] Updated {gi_file} (added {', '.join(missing)})")


def cmd_init_config(target_dir: Path, force: bool = False) -> int:
    """Create starter sync_config.json and .sync-denylist.local inside target_dir."""
    target_dir.mkdir(parents=True, exist_ok=True)
    cfg_file = target_dir / "sync_config.json"
    deny_file = target_dir / ".sync-denylist.local"

    if cfg_file.exists() and not force:
        print(f"[SKIP] Config already exists: {cfg_file} (pass --force to overwrite)")
    else:
        cfg_file.write_bytes(
            (json.dumps(SAMPLE_CONFIG, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        )
        print(f"[INIT] Created whitelist config: {cfg_file}")

    if not deny_file.exists() or force:
        deny_file.write_bytes(SAMPLE_DENYLIST.encode("utf-8"))
        print(f"[INIT] Created local denylist template: {deny_file} (never commit to Git)")

    ensure_gitignore_entries(target_dir, (".sync-denylist.local", "sync_config.local.json"))
    return 0


def cmd_scan(
    repo_root: Path, denylist_name: str = ".sync-denylist.local", strict: bool = False
) -> int:
    """Scan all text files under repo_root for secrets, private IPs, and denylist terms."""
    if not repo_root.exists() or not repo_root.is_dir():
        print(f"[SCAN] FAILED: directory not found: {repo_root}", file=sys.stderr)
        return 1

    denylist_path = expand_path(denylist_name, repo_root)
    denylist_missing = not denylist_path.exists()
    if denylist_missing:
        print(
            f"[SCAN] WARN: local denylist not found at {denylist_path}; running built-in rules only.",
            file=sys.stderr,
        )
        denylist: list[tuple[int, str]] = []
    else:
        try:
            denylist = load_local_denylist(denylist_path)
        except ValueError as exc:
            print(f"[SCAN] FAILED: {exc}", file=sys.stderr)
            return 1

    skip_names = {denylist_path.name, "sync_config.local.json"}

    findings: list[str] = []
    warnings: list[str] = []
    scanned_files = 0

    for root, dirs, files in os.walk(repo_root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for fname in files:
            if fname in skip_names:
                continue
            fpath = Path(root) / fname
            if fpath.suffix.lower() in BINARY_EXTS:
                continue
            rel = fpath.relative_to(repo_root)
            content, read_err = read_text_with_fallback(fpath)
            if content is None:
                warnings.append(f"{rel}: {read_err}")
                continue

            scanned_files += 1
            for lineno, line in enumerate(content.splitlines(), start=1):
                for rule_name, pattern in SECRET_PATTERNS:
                    if pattern.search(line):
                        findings.append(f"{rel}:{lineno}: [rule:{rule_name}]")

                for pw_re in (PASSWORD_QUOTED_RE, PASSWORD_UNQUOTED_RE):
                    pw_match = pw_re.search(line)
                    if pw_match:
                        val_lower = pw_match.group(1).lower()
                        if val_lower not in SAFE_PLACEHOLDERS and not val_lower.startswith("<"):
                            findings.append(f"{rel}:{lineno}: [rule:password-assignment]")
                            break

                line_lower = line.lower()
                for deny_idx, term_lower in denylist:
                    if term_lower in line_lower:
                        findings.append(f"{rel}:{lineno}: [local-denylist-line-{deny_idx}]")

    if warnings:
        print(f"[SCAN] WARN: skipped {len(warnings)} undecodable file(s):", file=sys.stderr)
        for item in warnings:
            print(f"  - {item}", file=sys.stderr)

    if scanned_files == 0:
        print(f"[SCAN] FAILED: no scannable text files under {repo_root}.", file=sys.stderr)
        return 1

    if findings:
        print(
            f"[SCAN] FAILED: scanned {scanned_files} file(s), found {len(findings)} potential leak(s):",
            file=sys.stderr,
        )
        for item in findings:
            print(f"  - {item}", file=sys.stderr)
        return 1

    if strict and (denylist_missing or warnings):
        print("[SCAN] FAILED: --strict rejects missing denylist or skipped files.", file=sys.stderr)
        return 1

    print(
        f"[SCAN] PASSED: scanned {scanned_files} file(s), 0 leaks found ({len(denylist)} local denylist rule(s))."
    )
    return 0


def cmd_sync(
    config_path: Path, clean: bool = False, dry_run: bool = False, strict: bool = False
) -> int:
    """Sync whitelisted files/directories into mirror repo and automatically run secret scan."""
    config_base = config_path.parent.resolve()
    repo_root, cfg = load_config(config_path)
    mirror_root = expand_path(cfg.get("mirror_dir", "brain"), repo_root)
    total_changed = 0
    total_cleaned = 0

    for entry in cfg.get("files", []):
        src = expand_path(entry["source"], config_base)
        dst = resolve_within(mirror_root, entry["mirror"])
        if not src.exists():
            print(f"[SKIP] Missing whitelisted file: {src}")
            continue
        res = copy_file_if_changed(src, dst, dry_run=dry_run)
        if res != "UNCHANGED":
            total_changed += 1
            if dry_run:
                print(f"{DRY_PREFIX}{_line(res, str(dst))}")

    for entry in cfg.get("dirs", []):
        src_dir = expand_path(entry["source"], config_base)
        dst_dir = resolve_within(mirror_root, entry["mirror"])
        c, cl = sync_tree(
            src_dir,
            dst_dir,
            clean=clean,
            dry_run=dry_run,
            exclude=entry.get("exclude"),
        )
        total_changed += c
        total_cleaned += cl

    mode_label = "DRY-RUN preview" if dry_run else "Whitelist sync complete"
    print(f"[SYNC] {mode_label}: {total_changed} updated/created, {total_cleaned} cleaned.")
    if dry_run:
        return 0

    denylist_name = cfg.get("denylist_file", ".sync-denylist.local")
    scan_code = cmd_scan(repo_root, denylist_name, strict=strict)
    if scan_code == 0 and mirror_root.exists() and not mirror_root.is_relative_to(repo_root):
        scan_code = cmd_scan(mirror_root, str(expand_path(denylist_name, repo_root)), strict=strict)
    if scan_code != 0:
        print("[SYNC] Security scan failed. Sanitize findings before committing or pushing!", file=sys.stderr)
        return scan_code

    if (repo_root / ".git").exists():
        print("\n=== git status --short ===")
        subprocess.run(["git", "-C", str(repo_root), "status", "--short"], check=False)
        print("\n=== git diff --stat ===")
        subprocess.run(["git", "-C", str(repo_root), "diff", "--stat"], check=False)
    return 0


def cmd_restore(config_path: Path, dry_run: bool = False) -> int:
    """Restore mirrored brain/configs onto a new machine, preserving .bak backups."""
    config_base = config_path.parent.resolve()
    repo_root, cfg = load_config(config_path)
    mirror_root = expand_path(cfg.get("mirror_dir", "brain"), repo_root)
    if not mirror_root.exists():
        print(f"[RESTORE] Mirror directory not found: {mirror_root}", file=sys.stderr)
        return 1

    changed = 0
    for entry in cfg.get("files", []):
        src = resolve_within(mirror_root, entry["mirror"])
        dst = expand_path(entry["source"], config_base)
        if not src.exists():
            print(f"[SKIP] Missing mirrored file: {src}")
            continue
        res = copy_file_if_changed(src, dst, backup_existing=True, dry_run=dry_run)
        if res != "UNCHANGED":
            changed += 1
            if dry_run:
                print(f"{DRY_PREFIX}{_line(res, str(dst))}")

    for entry in cfg.get("dirs", []):
        src_dir = resolve_within(mirror_root, entry["mirror"])
        dst_dir = expand_path(entry["source"], config_base)
        c, _ = sync_tree(src_dir, dst_dir, backup_existing=True, dry_run=dry_run)
        changed += c

    label = "DRY-RUN preview" if dry_run else "Restore complete"
    print(f"[RESTORE] {label}: {changed} file(s) affected.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Sanitized whitelist sync & restore for ~/.co-evo/ brain.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init-config", help="Generate sync_config.json and local denylist template")
    p_init.add_argument("--dir", default=".", help="Target mirror repository directory")
    p_init.add_argument("--force", action="store_true", help="Overwrite existing config files")

    p_sync = sub.add_parser("sync", help="Sync whitelisted items into mirror repo and run secret scan")
    p_sync.add_argument("--config", default="sync_config.json", help="Path to sync_config.json")
    p_sync.add_argument("--clean", action="store_true", help="Remove stale files from mirrored directories")
    p_sync.add_argument("--dry-run", action="store_true", help="Preview changes without writing")
    p_sync.add_argument("--strict", action="store_true", help="Fail if denylist is missing or files are skipped")

    p_scan = sub.add_parser("scan", help="Scan a repository for secrets, private IPs, and denylist terms")
    p_scan.add_argument("--root", default=".", help="Directory to scan")
    p_scan.add_argument("--denylist", default=".sync-denylist.local", help="Local denylist file path")
    p_scan.add_argument("--strict", action="store_true", help="Fail if denylist is missing or files are skipped")

    p_restore = sub.add_parser("restore", help="Restore mirrored files to the current machine (with .bak backup)")
    p_restore.add_argument("--config", default="sync_config.json", help="Path to sync_config.json")
    p_restore.add_argument("--dry-run", action="store_true", help="Preview restore actions without writing")

    args = parser.parse_args()
    if args.command == "init-config":
        return cmd_init_config(Path(args.dir).resolve(), force=args.force)
    if args.command == "sync":
        return cmd_sync(
            Path(args.config).resolve(),
            clean=args.clean,
            dry_run=args.dry_run,
            strict=args.strict,
        )
    if args.command == "scan":
        return cmd_scan(
            Path(args.root).resolve(), denylist_name=args.denylist, strict=args.strict
        )
    if args.command == "restore":
        return cmd_restore(Path(args.config).resolve(), dry_run=args.dry_run)
    return 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
