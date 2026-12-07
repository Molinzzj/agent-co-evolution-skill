"""SessionStart GitHub update checker for agent-co-evolution-skill.

Zero-dependency Python 3.10+ script that checks whether Molinzzj/agent-co-evolution-skill
has newer commits (Git mode) or a newer release version (non-Git install mode) on GitHub,
throttled by a local timestamp cache so network checks run at most once per TTL window.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

DEFAULT_REPO_SLUG = "Molinzzj/agent-co-evolution-skill"
DEFAULT_REMOTE_JSON_URL = (
    "https://raw.githubusercontent.com/Molinzzj/agent-co-evolution-skill/main/.claude-plugin/plugin.json"
)
DEFAULT_TTL_SECONDS = 6 * 3600
ERROR_RETRY_SECONDS = 30 * 60
NETWORK_TIMEOUT_SECONDS = 2.0

VERSION_LINE_RE = re.compile(r'^\s*version\s*:\s*["\']?([0-9]+\.[0-9]+\.[0-9]+[^"\'\s]*)["\']?', re.M)


def default_cache_path() -> Path:
    """Return a cache file path outside any Git repository working tree."""
    plugin_data = os.environ.get("PLUGIN_DATA", "").strip()
    if plugin_data:
        return Path(plugin_data) / "update_check.json"
    return Path.home() / ".cache" / "agent-co-evolution" / "update_check.json"


def resolve_target_root(explicit_target: Path | None = None) -> Path:
    """Resolve the plugin/repo root or skill directory containing this script."""
    if explicit_target is not None:
        return explicit_target.resolve()

    env_root = (
        os.environ.get("CLAUDE_PLUGIN_ROOT", "").strip()
        or os.environ.get("CODEBUDDY_PLUGIN_ROOT", "").strip()
        or os.environ.get("PLUGIN_ROOT", "").strip()
    )
    if env_root:
        candidate = Path(env_root).resolve()
        if candidate.exists():
            return candidate

    skill_dir = Path(__file__).resolve().parent.parent
    repo_root = skill_dir.parent.parent
    if (repo_root / ".git").exists() or (repo_root / ".claude-plugin" / "plugin.json").is_file():
        return repo_root
    return skill_dir


def _git_env() -> dict[str, str]:
    """Build subprocess env that prevents interactive Git credential prompts."""
    env = os.environ.copy()
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GCM_INTERACTIVE"] = "never"
    return env


def _run_git(repo: Path, args: list[str], timeout: float = NETWORK_TIMEOUT_SECONDS) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
        timeout=timeout,
        env=_git_env(),
    )


def _get_local_git_state(repo: Path) -> tuple[str, str, str, int] | None:
    """Return (local_sha, branch, remote_ref, dirty_count) or None if unreadable."""
    try:
        head_res = _run_git(repo, ["rev-parse", "HEAD"], timeout=1.5)
        if head_res.returncode != 0:
            return None
        local_sha = head_res.stdout.strip()

        br_res = _run_git(repo, ["rev-parse", "--abbrev-ref", "HEAD"], timeout=1.5)
        branch = br_res.stdout.strip() if br_res.returncode == 0 and br_res.stdout.strip() else "HEAD"

        remote_ref = "HEAD"
        up_res = _run_git(repo, ["rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}"], timeout=1.5)
        if up_res.returncode == 0:
            upstream = up_res.stdout.strip()
            if "/" in upstream:
                remote_branch = upstream.split("/", 1)[1]
                remote_ref = f"refs/heads/{remote_branch}"
        elif branch != "HEAD":
            remote_ref = f"refs/heads/{branch}"

        st_res = _run_git(repo, ["status", "--porcelain"], timeout=1.5)
        dirty_count = sum(1 for line in st_res.stdout.splitlines() if line.strip()) if st_res.returncode == 0 else 0
        return (local_sha, branch, remote_ref, dirty_count)
    except Exception:
        return None


def _is_ancestor(repo: Path, ancestor_sha: str, desc_sha: str) -> bool:
    """Return True only when ancestor_sha is confirmed in local history of desc_sha."""
    try:
        res = _run_git(repo, ["merge-base", "--is-ancestor", ancestor_sha, desc_sha], timeout=1.5)
        return res.returncode == 0
    except Exception:
        return False


def _read_local_version(target: Path) -> str | None:
    """Read local semantic version from plugin.json or SKILL.md."""
    for rel in (".claude-plugin/plugin.json", "plugin.json"):
        pj = target / rel
        if pj.is_file():
            try:
                data = json.loads(pj.read_text(encoding="utf-8"))
                ver = data.get("version")
                if isinstance(ver, str) and ver.strip():
                    return ver.strip()
            except Exception:
                pass

    candidates: list[Path] = [target / "skills" / "co-evo-sync" / "SKILL.md"]
    skills_dir = target / "skills"
    if skills_dir.is_dir():
        candidates.extend(sorted(skills_dir.glob("*/SKILL.md")))
    candidates.append(target / "SKILL.md")

    for smd in candidates:
        if smd.is_file():
            try:
                text = smd.read_text(encoding="utf-8")
                m = VERSION_LINE_RE.search(text)
                if m:
                    return m.group(1).strip()
            except Exception:
                pass
    return None


def _parse_semver(ver: str) -> tuple[int, ...]:
    core = ver.lstrip("vV").split("-", 1)[0].split("+", 1)[0]
    parts: list[int] = []
    for seg in core.split("."):
        digits = re.match(r"(\d+)", seg)
        parts.append(int(digits.group(1)) if digits else 0)
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts)


def _load_cache(cache_path: Path) -> dict[str, Any]:
    try:
        if cache_path.is_file():
            data = json.loads(cache_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
    except Exception:
        pass
    return {}


def _save_cache(cache_path: Path, data: dict[str, Any]) -> None:
    try:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


def _format_notice(
    mode: str,
    target: Path,
    local_ref: str,
    remote_ref: str,
    dirty_count: int = 0,
    repo_slug: str = DEFAULT_REPO_SLUG,
) -> str:
    if mode == "git":
        dirty_text = "clean" if dirty_count == 0 else f"{dirty_count} uncommitted"
        return (
            f"[Skill Update] {repo_slug} has newer commits on GitHub "
            f"(local {local_ref[:7]} -> remote {remote_ref[:7]}, {dirty_text}). "
            f'Briefly ask the user whether to pull (git -C "{target}" pull).'
        )
    return (
        f"[Skill Update] {repo_slug} has a newer release on GitHub "
        f"(local v{local_ref} -> latest v{remote_ref}). "
        f"Briefly ask the user whether to update (e.g. npx skills add {repo_slug} or /plugin update)."
    )


def check_for_updates(
    target: Path | None = None,
    *,
    cache_path: Path | None = None,
    ttl_seconds: int = DEFAULT_TTL_SECONDS,
    timeout: float = NETWORK_TIMEOUT_SECONDS,
    force: bool = False,
    remote_json_url: str = DEFAULT_REMOTE_JSON_URL,
) -> dict[str, Any]:
    """Check GitHub for updates with local timestamp throttling.

    Returns a dict with keys:
      ok (bool), has_update (bool), cached (bool), mode ("git"|"version"|"none"),
      message (str|None), local_ref (str|None), remote_ref (str|None).
    """
    resolved = resolve_target_root(target)
    if not resolved.exists():
        return {"ok": False, "has_update": False, "cached": False, "mode": "none", "message": None}

    cpath = cache_path or default_cache_path()
    cache_all = _load_cache(cpath)
    key = str(resolved)
    entry = cache_all.get(key) if isinstance(cache_all.get(key), dict) else None
    now = time.time()

    is_git = (resolved / ".git").exists()
    git_state = _get_local_git_state(resolved) if is_git else None
    local_ver = None if is_git else _read_local_version(resolved)

    if not force and entry is not None:
        checked_at = float(entry.get("checked_at") or 0.0)
        entry_ok = bool(entry.get("ok"))
        effective_ttl = ttl_seconds if entry_ok else min(ttl_seconds, ERROR_RETRY_SECONDS)
        if (now - checked_at) < effective_ttl:
            if not entry_ok:
                return {"ok": False, "has_update": False, "cached": True, "mode": entry.get("mode", "none"), "message": None}

            if entry.get("has_update"):
                cached_remote = str(entry.get("remote_ref") or "")
                if is_git and git_state is not None:
                    local_sha, _, _, dirty_count = git_state
                    if local_sha == cached_remote or _is_ancestor(resolved, cached_remote, local_sha):
                        entry["has_update"] = False
                        entry["local_ref"] = local_sha
                        cache_all[key] = entry
                        _save_cache(cpath, cache_all)
                        return {"ok": True, "has_update": False, "cached": True, "mode": "git", "message": None}
                    return {
                        "ok": True,
                        "has_update": True,
                        "cached": True,
                        "mode": "git",
                        "local_ref": local_sha,
                        "remote_ref": cached_remote,
                        "message": _format_notice("git", resolved, local_sha, cached_remote, dirty_count),
                    }
                if not is_git and local_ver is not None:
                    if _parse_semver(local_ver) >= _parse_semver(cached_remote):
                        entry["has_update"] = False
                        entry["local_ref"] = local_ver
                        cache_all[key] = entry
                        _save_cache(cpath, cache_all)
                        return {"ok": True, "has_update": False, "cached": True, "mode": "version", "message": None}
                    return {
                        "ok": True,
                        "has_update": True,
                        "cached": True,
                        "mode": "version",
                        "local_ref": local_ver,
                        "remote_ref": cached_remote,
                        "message": _format_notice("version", resolved, local_ver, cached_remote),
                    }

            return {"ok": True, "has_update": False, "cached": True, "mode": entry.get("mode", "none"), "message": None}

    if is_git:
        if git_state is None:
            return {"ok": False, "has_update": False, "cached": False, "mode": "git", "message": None}
        local_sha, branch, remote_ref, dirty_count = git_state
        try:
            origin_res = _run_git(resolved, ["remote", "get-url", "origin"], timeout=1.0)
            if origin_res.returncode != 0 or not origin_res.stdout.strip():
                return {"ok": False, "has_update": False, "cached": False, "mode": "git", "message": None}

            ls_res = _run_git(resolved, ["ls-remote", "origin", remote_ref], timeout=timeout)
            if ls_res.returncode != 0 or not ls_res.stdout.strip():
                if remote_ref != "HEAD":
                    ls_res = _run_git(resolved, ["ls-remote", "origin", "HEAD"], timeout=timeout)
                if ls_res.returncode != 0 or not ls_res.stdout.strip():
                    cache_all[key] = {"checked_at": now, "ok": False, "mode": "git", "has_update": False}
                    _save_cache(cpath, cache_all)
                    return {"ok": False, "has_update": False, "cached": False, "mode": "git", "message": None}

            remote_sha = ls_res.stdout.strip().splitlines()[0].split()[0]
            has_update = (remote_sha != local_sha) and (not _is_ancestor(resolved, remote_sha, local_sha))
            cache_all[key] = {
                "checked_at": now,
                "ok": True,
                "mode": "git",
                "branch": branch,
                "local_ref": local_sha,
                "remote_ref": remote_sha,
                "has_update": has_update,
            }
            _save_cache(cpath, cache_all)
            msg = _format_notice("git", resolved, local_sha, remote_sha, dirty_count) if has_update else None
            return {
                "ok": True,
                "has_update": has_update,
                "cached": False,
                "mode": "git",
                "local_ref": local_sha,
                "remote_ref": remote_sha,
                "message": msg,
            }
        except Exception:
            cache_all[key] = {"checked_at": now, "ok": False, "mode": "git", "has_update": False}
            _save_cache(cpath, cache_all)
            return {"ok": False, "has_update": False, "cached": False, "mode": "git", "message": None}

    if local_ver is None:
        return {"ok": False, "has_update": False, "cached": False, "mode": "version", "message": None}

    try:
        req = urllib.request.Request(remote_json_url, headers={"User-Agent": "agent-co-evolution-update-check"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        remote_ver = str(payload.get("version") or "").strip()
        if not remote_ver:
            raise ValueError("missing version")
        has_update = _parse_semver(remote_ver) > _parse_semver(local_ver)
        cache_all[key] = {
            "checked_at": now,
            "ok": True,
            "mode": "version",
            "local_ref": local_ver,
            "remote_ref": remote_ver,
            "has_update": has_update,
        }
        _save_cache(cpath, cache_all)
        msg = _format_notice("version", resolved, local_ver, remote_ver) if has_update else None
        return {
            "ok": True,
            "has_update": has_update,
            "cached": False,
            "mode": "version",
            "local_ref": local_ver,
            "remote_ref": remote_ver,
            "message": msg,
        }
    except (urllib.error.URLError, TimeoutError, ValueError, json.JSONDecodeError, OSError):
        cache_all[key] = {"checked_at": now, "ok": False, "mode": "version", "has_update": False}
        _save_cache(cpath, cache_all)
        return {"ok": False, "has_update": False, "cached": False, "mode": "version", "message": None}


def _detect_format(fmt: str, stdin_payload: dict[str, Any] | None) -> str:
    if fmt != "auto":
        return fmt
    if stdin_payload:
        if "workspacePaths" in stdin_payload or "hookEventName" in stdin_payload:
            return "agy"
        if "session_id" in stdin_payload or "hook_event_name" in stdin_payload:
            return "claude"
    if os.environ.get("CLAUDE_PLUGIN_ROOT") or os.environ.get("CODEBUDDY_PLUGIN_ROOT"):
        return "claude"
    if os.environ.get("PLUGIN_ROOT"):
        return "agy"
    return "text"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check GitHub for agent-co-evolution-skill updates.")
    parser.add_argument("--target", type=Path, default=None, help="Target repo or skill directory path")
    parser.add_argument("--ttl", type=int, default=DEFAULT_TTL_SECONDS, help="Cache TTL in seconds (default: 21600)")
    parser.add_argument("--timeout", type=float, default=NETWORK_TIMEOUT_SECONDS, help="Network timeout in seconds")
    parser.add_argument("--force", action="store_true", help="Ignore cache TTL and query GitHub immediately")
    parser.add_argument("--format", choices=("auto", "agy", "claude", "text"), default="auto", help="Output format")
    args = parser.parse_args(argv)

    stdin_payload: dict[str, Any] | None = None
    if args.format == "auto" and not sys.stdin.isatty():
        try:
            raw = sys.stdin.read().strip()
            if raw:
                parsed = json.loads(raw)
                if isinstance(parsed, dict):
                    stdin_payload = parsed
        except Exception:
            stdin_payload = None

    out_fmt = _detect_format(args.format, stdin_payload)
    result = check_for_updates(
        args.target,
        ttl_seconds=args.ttl,
        timeout=args.timeout,
        force=args.force,
    )
    msg = result.get("message")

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
    elif result.get("ok"):
        print(f"Up to date ({result.get('mode')}: {result.get('local_ref')})")
    else:
        print("Update check skipped (offline or unavailable).")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        raise SystemExit(main())
    except Exception:
        print("{}")
        raise SystemExit(0)
