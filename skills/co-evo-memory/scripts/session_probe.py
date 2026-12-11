"""Workspace & canonical brain probe for co-evo-memory and SessionStart hooks (v3.0).

Zero-dependency Python 3.10+ script that checks:
- Whether a workspace is empty/new (ready for co-evo-init), or
- Has canonical <repo>/.co-evo/state.md, legacy v2 project-memory/SKILL.md, host memory, or docs/state.md
- Whether personal ~/.co-evo/profile.md drifted from its last host projection
Only reads metadata/hashes; never injects memory file bodies.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

INIT_OR_OPTOUT_MARKERS = {
    ".co-evo",
    "gemini.md",
    "claude.md",
    "agents.md",
    "agent.md",
    "codebuddy.md",
    "agent_rules.md",
    ".agents",
    ".claude",
    ".cursor",
    ".codebuddy",
    ".dsh",
    ".workbuddy",
    ".opencode",
    ".agent-no-init",
    ".agy-no-init",
}

BENIGN_METADATA_NAMES = {
    ".git",
    ".gitignore",
    ".gitattributes",
    "readme.md",
    "license",
    "license.md",
    ".vscode",
    ".idea",
    ".ds_store",
    "thumbs.db",
    "desktop.ini",
}

SKILL_DIRS = (
    ".agents",
    ".claude",
    ".codebuddy",
    ".dsh",
    ".workbuddy",
    ".cursor",
    ".opencode",
    ".gemini",
)


def normalize_workspace_path(raw_path: str | None) -> Path | None:
    """Normalize a file:/// URI or local filesystem path into a resolved Path."""
    if not raw_path or not isinstance(raw_path, str):
        return None
    text = raw_path.strip()
    if not text:
        return None
    if text.lower().startswith("file://"):
        parsed = urlparse(text)
        decoded = unquote(parsed.path)
        if len(decoded) >= 3 and decoded[0] == "/" and decoded[2] == ":":
            decoded = decoded[1:]
        text = decoded
    try:
        return Path(text).resolve()
    except Exception:
        return None


def get_excluded_roots() -> set[Path]:
    """Return home and agent config roots that should never trigger onboarding."""
    home = Path.home()
    candidates = [
        home,
        home / ".co-evo",
        home / ".gemini",
        home / ".gemini" / "antigravity" / "scratch",
        home / ".claude",
        home / ".codex",
        home / ".cursor",
        home / ".config" / "opencode",
        home / ".dsh",
        home / ".workbuddy",
        home / ".codebuddy",
    ]
    roots: set[Path] = set()
    for item in candidates:
        try:
            roots.add(item.resolve())
        except Exception:
            continue
    return roots


def is_brand_new_workspace(workspace: Path) -> bool:
    """Return True only if workspace is empty or has benign metadata and no init markers."""
    if not workspace.is_dir():
        return False
    if workspace == workspace.parent or workspace in get_excluded_roots():
        return False
    try:
        entries = list(workspace.iterdir())
    except OSError:
        return False
    lower_names = {entry.name.lower() for entry in entries}
    if lower_names & INIT_OR_OPTOUT_MARKERS:
        return False
    return all(name in BENIGN_METADATA_NAMES for name in lower_names)


def _count_md_files(directory: Path) -> int:
    if not directory.is_dir():
        return 0
    try:
        return sum(1 for p in directory.glob("*.md") if p.is_file() and not p.name.startswith("_"))
    except OSError:
        return 0


def find_project_memory(workspace: Path) -> tuple[str, Path, int] | None:
    """Locate project memory entry by priority without reading file content."""
    v3_state = workspace / ".co-evo" / "state.md"
    if v3_state.is_file():
        return ("co-evo-v3", v3_state, _count_md_files(workspace / ".co-evo" / "modules"))

    for base in SKILL_DIRS:
        pm = workspace / base / "skills" / "project-memory" / "SKILL.md"
        if pm.is_file():
            return ("project-memory", pm, _count_md_files(pm.parent / "references"))

    for base in SKILL_DIRS:
        skills_root = workspace / base / "skills"
        if not skills_root.is_dir():
            continue
        try:
            for sub in sorted(skills_root.iterdir(), key=lambda p: p.name.lower()):
                if not sub.is_dir():
                    continue
                smd = sub / "SKILL.md"
                refs_dir = sub / "references"
                if smd.is_file() and refs_dir.is_dir() and any(refs_dir.glob("*.md")):
                    return ("project-skill", smd, _count_md_files(refs_dir))
        except OSError:
            continue

    wb_mem = workspace / ".workbuddy" / "memory" / "MEMORY.md"
    if wb_mem.is_file():
        return ("workbuddy-memory", wb_mem, 0)

    legacy_state = workspace / "docs" / "state.md"
    if legacy_state.is_file():
        return ("legacy-state", legacy_state, 0)

    return None


def _resolve_brain(brain_dir: Path | None) -> Path:
    if brain_dir is None:
        env_dir = os.environ.get("CO_EVO_HOME", "").strip()
        return Path(env_dir).expanduser().resolve() if env_dir else (Path.home() / ".co-evo").resolve()
    return brain_dir.expanduser().resolve()


def brain_reference_notice(brain_dir: Path | None = None, home: Path | None = None) -> str | None:
    """Name the canonical profile for hosts that own their memory file.

    WorkBuddy Desktop rewrites its own memory files, so the projector never writes a
    managed block there (`REFERENCE_ONLY_HOSTS` in `brain_engine.py`). This line is what
    keeps the profile reachable anyway: it points at the file instead of copying it into
    host memory. Emitted only when WorkBuddy Desktop is actually installed, so other hosts
    pay no token cost for a pointer they do not need.
    """
    h = (home or Path.home()).expanduser().resolve()
    if not (h / ".workbuddy").is_dir():
        return None
    b = _resolve_brain(brain_dir)
    if not (b / "profile.md").is_file():
        return None
    display = "~/.co-evo/profile.md" if b == (h / ".co-evo").resolve() else (b / "profile.md").as_posix()
    return f"[Personal Brain] Canonical profile: {display} (read on demand; host memory files are never written)."


def check_personal_brain_drift(brain_dir: Path | None = None) -> str | None:
    """Compare ~/.co-evo/profile.md hash against manifest.json without injecting file contents."""
    b = _resolve_brain(brain_dir)

    manifest_path = b / "manifest.json"
    profile_path = b / "profile.md"
    if not manifest_path.is_file() or not profile_path.is_file():
        return None
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8", errors="replace"))
        recorded_sha = str(manifest.get("profile_sha256") or "")
        current_text = profile_path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
        current_sha = hashlib.sha256(current_text.encode("utf-8")).hexdigest()
        if recorded_sha and current_sha != recorded_sha:
            return (
                "[Personal Brain] ~/.co-evo/profile.md changed since last host projection. "
                "Run brain_engine.py project --hosts auto to refresh all AI hosts."
            )
    except Exception:
        return None
    return None


def get_git_summary(workspace: Path) -> str | None:
    """Return '<branch>, clean|N uncommitted' or None if not a git repo / timed out."""
    if not (workspace / ".git").exists():
        return None
    env = os.environ.copy()
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GCM_INTERACTIVE"] = "never"
    try:
        br = subprocess.run(
            ["git", "-C", str(workspace), "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
            timeout=1.5,
            env=env,
        )
        if br.returncode != 0:
            sym = subprocess.run(
                ["git", "-C", str(workspace), "symbolic-ref", "--short", "HEAD"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="ignore",
                timeout=1.5,
                env=env,
            )
            branch = sym.stdout.strip() if sym.returncode == 0 else ""
            if not branch:
                return None
        else:
            branch = br.stdout.strip() or "HEAD"

        st = subprocess.run(
            ["git", "-C", str(workspace), "status", "--porcelain"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
            timeout=1.5,
            env=env,
        )
        if st.returncode != 0:
            return branch
        dirty = sum(1 for line in st.stdout.splitlines() if line.strip())
        return f"{branch}, {'clean' if dirty == 0 else f'{dirty} uncommitted'}"
    except Exception:
        return None


def probe_workspace(
    workspace: Path,
    *,
    include_git: bool = True,
    brain_dir: Path | None = None,
    check_brain: bool = True,
) -> dict[str, Any]:
    """Probe workspace status and return structured result with concise prompt message."""
    drift_notice = check_personal_brain_drift(brain_dir) if check_brain else None
    ref_notice = brain_reference_notice(brain_dir) if check_brain else None
    notices = "\n".join(n for n in (drift_notice, ref_notice) if n) or None

    try:
        resolved = workspace.resolve()
    except Exception:
        return {"status": "excluded", "workspace": str(workspace), "message": notices, "details": {}}

    if not resolved.is_dir() or resolved == resolved.parent or resolved in get_excluded_roots():
        return {"status": "excluded", "workspace": str(resolved), "message": notices, "details": {}}

    if is_brand_new_workspace(resolved):
        parts = [
            f"[co-evo-init] Empty/new workspace ({resolved.name}). "
            "Offer a concise 1-turn default setup proposal (skip immediately if user wants a quick test and mention `.agent-no-init`)."
        ]
        if notices:
            parts.append(notices)
        return {
            "status": "new_workspace",
            "workspace": str(resolved),
            "message": "\n".join(parts),
            "details": {"brain_drift": bool(drift_notice), "brain_reference": bool(ref_notice)},
        }

    found = find_project_memory(resolved)
    if found is None:
        return {
            "status": "none",
            "workspace": str(resolved),
            "message": notices,
            "details": {"brain_drift": bool(drift_notice), "brain_reference": bool(ref_notice)},
        }

    kind, entry_path, mod_count = found
    try:
        rel_path = entry_path.relative_to(resolved).as_posix()
        mtime = datetime.fromtimestamp(entry_path.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
    except OSError:
        return {"status": "none", "workspace": str(resolved), "message": notices, "details": {}}

    git_summary = get_git_summary(resolved) if include_git else None
    git_part = f" | Git: {git_summary}" if git_summary else ""

    if kind == "co-evo-v3":
        msg = (
            f"[Project Memory] Entry: {rel_path} (updated {mtime}, {mod_count} module(s)){git_part}. "
            "Read entry and ONLY the single matched .co-evo/modules/<module>.md on demand."
        )
    elif kind in ("project-memory", "project-skill"):
        hint = " (run co-evo-evolve to migrate to cross-AI .co-evo/)" if kind == "project-memory" else ""
        msg = (
            f"[Project Memory] Entry: {rel_path} (updated {mtime}, {mod_count} module(s)){git_part}. "
            f"Read entry and ONLY the single matched references/<module>.md on demand{hint}."
        )
    elif kind == "workbuddy-memory":
        msg = (
            f"[Project Memory] Entry: {rel_path} (updated {mtime}){git_part}. "
            "Read this host-native workspace memory on demand."
        )
    else:
        msg = (
            f"[Project Memory] Legacy entry: {rel_path} (updated {mtime}){git_part}. "
            "Read on demand (run co-evo-evolve to upgrade to modular .co-evo/)."
        )

    if notices:
        msg = f"{msg}\n{notices}"

    return {
        "status": "project_memory",
        "workspace": str(resolved),
        "message": msg,
        "details": {
            "kind": kind,
            "entry": rel_path,
            "mtime": mtime,
            "module_count": mod_count,
            "ref_count": mod_count,
            "git": git_summary,
            "brain_drift": bool(drift_notice),
            "brain_reference": bool(ref_notice),
        },
    }


def _detect_format(fmt: str, stdin_payload: dict[str, Any] | None) -> str:
    if fmt != "auto":
        return fmt
    if stdin_payload:
        if "workspacePaths" in stdin_payload or "hookEventName" in stdin_payload:
            return "agy"
        if "session_id" in stdin_payload or "hook_event_name" in stdin_payload or "cwd" in stdin_payload:
            return "claude"
    if os.environ.get("CLAUDE_PLUGIN_ROOT") or os.environ.get("CODEBUDDY_PLUGIN_ROOT"):
        return "claude"
    if os.environ.get("PLUGIN_ROOT"):
        return "agy"
    return "text"


def extract_workspace_from_payload(payload: dict[str, Any] | None) -> Path | None:
    if not payload:
        return None
    wpaths = payload.get("workspacePaths")
    if isinstance(wpaths, list) and wpaths:
        p = normalize_workspace_path(str(wpaths[0]))
        if p is not None:
            return p
    for key in ("cwd", "workspace", "project_dir"):
        val = payload.get(key)
        if isinstance(val, str) and val.strip():
            p = normalize_workspace_path(val)
            if p is not None:
                return p
    return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Probe workspace for onboarding, .co-evo/ pointers, or personal brain drift.")
    parser.add_argument("--workspace", type=Path, default=None, help="Workspace directory to probe")
    parser.add_argument("--brain", type=Path, default=None, help="Optional personal brain dir (~/.co-evo)")
    parser.add_argument(
        "--format",
        choices=("auto", "agy", "claude", "text", "json"),
        default="auto",
        help="Output format",
    )
    parser.add_argument("--no-git", action="store_true", help="Skip git branch/dirty check")
    parser.add_argument("--no-brain-check", action="store_true", help="Skip personal brain drift check")
    args = parser.parse_args(argv)

    stdin_payload: dict[str, Any] | None = None
    if (args.workspace is None or args.format == "auto") and not sys.stdin.isatty():
        try:
            raw = sys.stdin.read().strip()
            if raw:
                parsed = json.loads(raw)
                if isinstance(parsed, dict):
                    stdin_payload = parsed
        except Exception:
            stdin_payload = None

    target = args.workspace or extract_workspace_from_payload(stdin_payload) or Path.cwd()
    out_fmt = _detect_format(args.format, stdin_payload)
    result = probe_workspace(
        target,
        include_git=not args.no_git,
        brain_dir=args.brain,
        check_brain=not args.no_brain_check,
    )
    msg = result.get("message")

    if out_fmt == "json":
        print(json.dumps(result, ensure_ascii=False))
        return 0
    if out_fmt == "agy":
        if msg:
            print(json.dumps({"injectSteps": [{"systemMessage": {"systemMessage": msg}}]}, ensure_ascii=False))
        else:
            print("{}")
        return 0
    if out_fmt == "claude":
        if msg:
            print(
                json.dumps(
                    {
                        "hookSpecificOutput": {
                            "hookEventName": "SessionStart",
                            "additionalContext": msg,
                        }
                    },
                    ensure_ascii=False,
                )
            )
        else:
            print("{}")
        return 0

    if msg:
        print(msg)
    else:
        print(f"No project-memory or onboarding notice ({result.get('status')}).")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        raise SystemExit(main())
    except Exception:
        print("{}")
        raise SystemExit(0)
