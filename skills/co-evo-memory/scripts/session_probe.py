"""Workspace & project-memory probe for co-evo-memory and SessionStart hooks.

Zero-dependency Python 3.10+ script that checks whether a workspace is:
- a brand-new/empty project ready for co-evo-init, or
- an existing project with project-memory / ops-guide / host memory / docs/state.md.
Only reads directory metadata and entry mtimes; never reads memory file bodies.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

INIT_OR_OPTOUT_MARKERS = {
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
        home / ".gemini",
        home / ".gemini" / "antigravity" / "scratch",
        home / ".claude",
        home / ".codex",
        home / ".cursor",
        home / ".config" / "opencode",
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


def _count_ref_files(skill_dir: Path) -> int:
    refs_dir = skill_dir / "references"
    if not refs_dir.is_dir():
        return 0
    try:
        return sum(1 for p in refs_dir.glob("*.md") if p.is_file() and not p.name.startswith("_"))
    except OSError:
        return 0


def find_project_memory(workspace: Path) -> tuple[str, Path, int] | None:
    """Locate project memory entry by priority without reading file content."""
    for base in SKILL_DIRS:
        pm = workspace / base / "skills" / "project-memory" / "SKILL.md"
        if pm.is_file():
            return ("project-memory", pm, _count_ref_files(pm.parent))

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
                    return ("project-skill", smd, _count_ref_files(sub))
        except OSError:
            continue

    wb_mem = workspace / ".workbuddy" / "memory" / "MEMORY.md"
    if wb_mem.is_file():
        return ("workbuddy-memory", wb_mem, 0)

    legacy_state = workspace / "docs" / "state.md"
    if legacy_state.is_file():
        return ("legacy-state", legacy_state, 0)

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


def probe_workspace(workspace: Path, *, include_git: bool = True) -> dict[str, Any]:
    """Probe workspace status and return structured result with concise prompt message."""
    try:
        resolved = workspace.resolve()
    except Exception:
        return {"status": "excluded", "workspace": str(workspace), "message": None, "details": {}}

    if not resolved.is_dir() or resolved == resolved.parent or resolved in get_excluded_roots():
        return {"status": "excluded", "workspace": str(resolved), "message": None, "details": {}}

    if is_brand_new_workspace(resolved):
        msg = (
            f"[co-evo-init] Detected empty/new workspace ({resolved.name}). "
            "Offer a concise default project setup proposal (skip immediately if user wants a quick/minimal test "
            "and mention `.agent-no-init`)."
        )
        return {
            "status": "new_workspace",
            "workspace": str(resolved),
            "message": msg,
            "details": {},
        }

    found = find_project_memory(resolved)
    if found is None:
        return {"status": "none", "workspace": str(resolved), "message": None, "details": {}}

    kind, entry_path, ref_count = found
    try:
        rel_path = entry_path.relative_to(resolved).as_posix()
        mtime = datetime.fromtimestamp(entry_path.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
    except OSError:
        return {"status": "none", "workspace": str(resolved), "message": None, "details": {}}

    git_summary = get_git_summary(resolved) if include_git else None
    git_part = f" | Git: {git_summary}" if git_summary else ""

    if kind in ("project-memory", "project-skill"):
        msg = (
            f"[Project Memory] 入口: {rel_path} (更新于 {mtime}, 模块档案 {ref_count} 篇){git_part}. "
            "涉及本项目任务时按需读取入口与命中的单个 references/<module>.md，严禁全量读取 references/。"
        )
    elif kind == "workbuddy-memory":
        msg = (
            f"[Project Memory] 入口: {rel_path} (更新于 {mtime}){git_part}. "
            "涉及本项目任务时按需读取该原生工作区记忆。"
        )
    else:
        msg = (
            f"[Project Memory] 入口: {rel_path} (更新于 {mtime}){git_part}. "
            "涉及本项目任务时按需读取（需要模块化管理时可用 co-evo-memory 升级为 project-memory/）。"
        )

    return {
        "status": "project_memory",
        "workspace": str(resolved),
        "message": msg,
        "details": {
            "kind": kind,
            "entry": rel_path,
            "mtime": mtime,
            "ref_count": ref_count,
            "git": git_summary,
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
    parser = argparse.ArgumentParser(description="Probe workspace for onboarding or project-memory pointers.")
    parser.add_argument("--workspace", type=Path, default=None, help="Workspace directory to probe")
    parser.add_argument(
        "--format",
        choices=("auto", "agy", "claude", "text", "json"),
        default="auto",
        help="Output format",
    )
    parser.add_argument("--no-git", action="store_true", help="Skip git branch/dirty check")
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
    result = probe_workspace(target, include_git=not args.no_git)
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
