"""Capability Radar for agent-co-evolution v3.0.

Zero-dependency Python 3.10+ script that:
- Probes locally installed AI hosts & CLI capabilities against ~/.co-evo/capabilities/registry.json
- Runs throttled (14-day TTL), metadata-only checks against official trusted sources
- Emits an objective 5-axis evaluation worksheet before adopting any post-Skill / post-MCP capability
Never executes remote code or injects untrusted web text into prompts.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_TTL_DAYS = 14
NETWORK_TIMEOUT_SECONDS = 2.5

CLI_PROBES: dict[str, tuple[str, ...]] = {
    "antigravity": ("agy",),
    "claude": ("claude",),
    "codex": ("codex",),
    "cursor": ("cursor",),
    "dsh": ("dsh",),
    "gemini-cli": ("gemini",),
    "opencode": ("opencode",),
    "workbuddy-cli": ("codebuddy",),
}

DEFAULT_REGISTRY_CAPABILITIES: list[dict[str, Any]] = [
    {
        "id": "personal-context-injection",
        "intent": "Make core collaboration profile available on turn 1 across all installed AI hosts",
        "current_carrier": "managed-rule-block",
        "workaround": True,
        "retirement_trigger": "Universal open personal-profile protocol natively read by major AI hosts",
    },
    {
        "id": "project-state-memory",
        "intent": "Preserve compact project state and lazy-loaded module truths across AI switches",
        "current_carrier": "neutral-dot-co-evo-files",
        "workaround": True,
        "retirement_trigger": "Cross-vendor native structured workspace memory standard",
    },
    {
        "id": "session-context-probe",
        "intent": "Surface workspace memory pointer and drift notices at session start in <=50 tokens",
        "current_carrier": "session-start-hook",
        "workaround": True,
        "retirement_trigger": "Native zero-config workspace context discovery across all hosts",
    },
    {
        "id": "cross-project-pattern-recall",
        "intent": "Retrieve verified cross-project solutions on demand without preloading docs",
        "current_carrier": "local-json-index-search",
        "workaround": True,
        "retirement_trigger": "Standardized local semantic memory API with privacy boundaries",
    },
]


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def resolve_brain_dir(brain: Path | None = None, home: Path | None = None) -> Path:
    if brain is not None:
        return brain.expanduser().resolve()
    env_dir = os.environ.get("CO_EVO_HOME", "").strip()
    if env_dir:
        return Path(env_dir).expanduser().resolve()
    base_home = (home or Path.home()).expanduser().resolve()
    return base_home / ".co-evo"


def _dsh_root(home: Path) -> Path:  # keep in sync with brain_engine._dsh_root
    """Resolve the DeepSeek Harness home: `$DSH_HOME` for the real home, else `~/.dsh`."""
    env_dir = os.environ.get("DSH_HOME", "").strip()
    if env_dir and home.resolve() == Path.home().resolve():
        return Path(env_dir).expanduser().resolve()
    return home / ".dsh"


def load_registry(brain_dir: Path) -> dict[str, Any]:
    reg_path = brain_dir / "capabilities" / "registry.json"
    if reg_path.is_file():
        try:
            data = json.loads(reg_path.read_text(encoding="utf-8", errors="replace"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    tmpl_path = (
        Path(__file__).resolve().parents[2]
        / "co-evo-init"
        / "assets"
        / "templates"
        / "personal-brain"
        / "capabilities-registry.json"
    )
    if tmpl_path.is_file():
        try:
            data = json.loads(tmpl_path.read_text(encoding="utf-8", errors="replace"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {"schema_version": "3.0", "trusted_sources": [], "capabilities": list(DEFAULT_REGISTRY_CAPABILITIES)}


def probe_local(*, home: Path | None = None, brain: Path | None = None) -> dict[str, Any]:
    """Probe local host directories, CLI tools, and active workaround carriers."""
    h = (home or Path.home()).expanduser().resolve()
    b = resolve_brain_dir(brain, h)
    registry = load_registry(b)

    host_dirs: dict[str, Path] = {
        "antigravity": h / ".gemini" / "antigravity",
        "claude": h / ".claude",
        "codex": h / ".codex",
        "cursor": h / ".cursor",
        "dsh": _dsh_root(h),
        "gemini-cli": h / ".gemini",
        "opencode": h / ".config" / "opencode",
        "workbuddy-desktop": h / ".workbuddy",
        "workbuddy-cli": h / ".codebuddy",
    }

    local_hosts: list[dict[str, Any]] = []
    for host, root in host_dirs.items():
        cli_names = CLI_PROBES.get(host, ())
        found_clis = [cmd for cmd in cli_names if shutil.which(cmd) is not None]
        has_dir = root.exists()
        if not has_dir and not found_clis:
            continue
        features = {
            "skills_dir": (root / "skills").is_dir() or (h / ".gemini" / "config" / "skills").is_dir() if host == "antigravity" else (root / "skills").is_dir(),
            "hooks_config": (root / "hooks.json").is_file() or (root / "settings.json").is_file() or (h / ".gemini" / "config" / "hooks.json").is_file() if host == "antigravity" else (root / "hooks.json").is_file() or (root / "settings.json").is_file(),
            "mcp_config": (root / "mcp.json").is_file() or (root / ".mcp.json").is_file() or (root / "mcp_config.json").is_file(),
        }
        local_hosts.append({"host": host, "dir_present": has_dir, "clis": found_clis, "features": features})

    caps = registry.get("capabilities", [])
    workarounds = [c for c in caps if isinstance(c, dict) and c.get("workaround")]

    return {
        "ok": True,
        "brain_dir": str(b),
        "registry_version": registry.get("schema_version", "unknown"),
        "local_hosts": local_hosts,
        "total_capabilities": len(caps),
        "active_workarounds": [
            {
                "id": c.get("id"),
                "current_carrier": c.get("current_carrier"),
                "retirement_trigger": c.get("retirement_trigger"),
            }
            for c in workarounds
        ],
    }


def _state_path(brain_dir: Path) -> Path:
    if (brain_dir / "capabilities").is_dir():
        return brain_dir / "capabilities" / "radar-state.json"
    return Path.home() / ".cache" / "agent-co-evolution" / "radar-state.json"


def _fetch_trusted_release_tag(source: dict[str, Any], timeout: float) -> str | None:
    kind = str(source.get("kind") or "")
    manifest_url = str(source.get("manifest_url") or "")
    repo = str(source.get("repo") or "")
    headers = {"User-Agent": "agent-co-evolution-radar", "Accept": "application/vnd.github+json"}

    if manifest_url.startswith("https://"):
        req = urllib.request.Request(manifest_url, headers=headers)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        ver = str(data.get("version") or "").strip()
        if ver:
            return f"v{ver.lstrip('v')}"

    if kind == "github-release" and repo:
        url = f"https://api.github.com/repos/{repo}/releases/latest"
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        tag = str(data.get("tag_name") or "").strip()
        return tag or None
    return None


def check_radar(
    *,
    brain: Path | None = None,
    home: Path | None = None,
    ttl_days: int = DEFAULT_TTL_DAYS,
    timeout: float = NETWORK_TIMEOUT_SECONDS,
    total_budget_seconds: float = 4.0,
    force: bool = False,
    offline: bool = False,
) -> dict[str, Any]:
    """Run throttled metadata-only capability radar check against official sources."""
    h = (home or Path.home()).expanduser().resolve()
    b = resolve_brain_dir(brain, h)
    registry = load_registry(b)
    spath = _state_path(b)

    state: dict[str, Any] = {}
    if spath.is_file():
        try:
            loaded = json.loads(spath.read_text(encoding="utf-8", errors="replace"))
            if isinstance(loaded, dict):
                state = loaded
        except Exception:
            state = {}

    now = time.time()
    ttl_sec = max(60, ttl_days * 86400)
    last_checked = float(state.get("checked_at") or 0.0)
    pending = state.get("pending_updates", [])
    if not isinstance(pending, list):
        pending = []

    if not force and last_checked > 0 and (now - last_checked) < ttl_sec:
        msg = None
        if pending:
            summary = ", ".join(f"{u['id']}:{u['latest']}" for u in pending[:4] if isinstance(u, dict))
            msg = (
                f"[Capability Radar] Official release updates noted ({summary}). "
                "Invoke co-evo-evolve when ready to check whether any workaround adapter can be simplified."
            )
        return {"ok": True, "cached": True, "offline": offline, "updates": pending, "message": msg}

    if offline:
        msg = None
        if pending:
            summary = ", ".join(f"{u['id']}:{u['latest']}" for u in pending[:4] if isinstance(u, dict))
            msg = (
                f"[Capability Radar] Official release updates noted ({summary}). "
                "Invoke co-evo-evolve when ready to check whether any workaround adapter can be simplified."
            )
        elif (b / "manifest.json").is_file() and last_checked > 0 and (now - last_checked) >= ttl_sec:
            msg = (
                f"[Capability Radar] Over {ttl_days}d since last capability check. "
                "Run co-evo-evolve when convenient to check for stronger host/protocol capabilities."
            )
        return {
            "ok": True,
            "cached": False,
            "offline": True,
            "updates": pending,
            "message": msg,
        }

    seen = state.get("seen_tags", {}) if isinstance(state.get("seen_tags"), dict) else {}
    updates: list[dict[str, str]] = []
    sources = registry.get("trusted_sources", [])
    checked_any = False
    deadline = time.monotonic() + max(0.5, total_budget_seconds)

    for src in sources:
        remaining = deadline - time.monotonic()
        if remaining <= 0.2:
            break
        if not isinstance(src, dict):
            continue
        sid = str(src.get("id") or "").strip()
        if not sid:
            continue
        if src.get("kind") not in {"github-release", "github-release-or-manifest"}:
            continue
        try:
            tag = _fetch_trusted_release_tag(src, timeout=min(timeout, remaining))
            if not tag:
                continue
            checked_any = True
            prev = seen.get(sid)
            if prev and prev != tag:
                updates.append({"id": sid, "previous": str(prev), "latest": tag})
            seen[sid] = tag
        except (urllib.error.URLError, TimeoutError, ValueError, json.JSONDecodeError, OSError):
            continue

    state["checked_at"] = now
    state["checked_at_iso"] = _utc_now()
    state["seen_tags"] = seen
    state["pending_updates"] = updates
    try:
        spath.parent.mkdir(parents=True, exist_ok=True)
        spath.write_bytes((json.dumps(state, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
    except OSError:
        pass

    msg = None
    if updates:
        summary = ", ".join(f"{u['id']}:{u['latest']}" for u in updates[:4])
        msg = (
            f"[Capability Radar] Official release updates detected ({summary}). "
            "Invoke co-evo-evolve when ready to evaluate upgrading workaround adapters."
        )
    return {"ok": checked_any, "cached": False, "offline": False, "updates": updates, "message": msg}


def build_evaluation(
    *,
    name: str,
    replaces: str = "",
    source_url: str = "",
    brain: Path | None = None,
    home: Path | None = None,
) -> dict[str, Any]:
    """Generate a structured 5-axis evaluation worksheet for a candidate new paradigm/tool."""
    b = resolve_brain_dir(brain, home)
    registry = load_registry(b)
    caps = registry.get("capabilities", [])
    current_cap = next((c for c in caps if isinstance(c, dict) and c.get("id") == replaces), None)

    return {
        "ok": True,
        "candidate": name,
        "source_url": source_url or "<provide official spec or repository URL>",
        "replaces_intent": replaces or "<select intent id from capabilities/registry.json>",
        "current_capability": current_cap,
        "mandatory_security_gate": "Run co-evo-audit (audit_extension.py + 5-step review); reject HIGH or BLOCK.",
        "rubric_5_axes": [
            {"axis": "1. Friction Reduction", "question": "Does it eliminate manual steps or fragile hooks?", "score_0_to_2": None},
            {"axis": "2. Token & Latency Impact", "question": "Does it reduce startup/runtime tokens or tool calls?", "score_0_to_2": None},
            {"axis": "3. Cross-Host Portability", "question": "Works on >=2 AI hosts or degrades cleanly without vendor lock-in?", "score_0_to_2": None},
            {"axis": "4. Maturity & Stability", "question": "Backed by stable official spec/release (not 3-day hype)?", "score_0_to_2": None},
            {"axis": "5. Security & Privacy", "question": "Passes co-evo-audit with LOW/MEDIUM and respects zero-secret boundaries?", "score_0_to_2": None},
        ],
        "adoption_threshold": "Adopt only if Security is LOW/MEDIUM, Maturity >= 1, and total score >= 7/10; canonical ~/.co-evo/ must remain lossless with rollback backup.",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Capability Radar for co-evo-evolve (v3.0).")
    sub = parser.add_subparsers(dest="command", required=True)

    p_loc = sub.add_parser("probe-local", help="Probe local hosts and active workaround capabilities")
    p_loc.add_argument("--home", type=Path, default=None)
    p_loc.add_argument("--brain", type=Path, default=None)
    p_loc.add_argument("--json", action="store_true")

    p_chk = sub.add_parser("check", help="Run throttled official-source capability radar check")
    p_chk.add_argument("--home", type=Path, default=None)
    p_chk.add_argument("--brain", type=Path, default=None)
    p_chk.add_argument("--ttl-days", type=int, default=DEFAULT_TTL_DAYS)
    p_chk.add_argument("--timeout", type=float, default=NETWORK_TIMEOUT_SECONDS)
    p_chk.add_argument("--force", action="store_true")
    p_chk.add_argument("--offline", action="store_true")
    p_chk.add_argument("--json", action="store_true")

    p_ev = sub.add_parser("evaluate", help="Generate a 5-axis evaluation worksheet for a new capability/paradigm")
    p_ev.add_argument("--name", required=True, help="Candidate capability or paradigm name")
    p_ev.add_argument("--replaces", default="", help="Existing intent id in capabilities/registry.json")
    p_ev.add_argument("--source", default="", help="Official spec or repository URL")
    p_ev.add_argument("--home", type=Path, default=None)
    p_ev.add_argument("--brain", type=Path, default=None)
    p_ev.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)

    if args.command == "probe-local":
        res = probe_local(home=args.home, brain=args.brain)
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print(f"Registry v{res['registry_version']} | Local hosts: {len(res['local_hosts'])} | Active workarounds: {len(res['active_workarounds'])}")
            for w in res["active_workarounds"]:
                print(f"  - [{w['id']}] carrier={w['current_carrier']} -> retire when: {w['retirement_trigger']}")
        return 0

    if args.command == "check":
        res = check_radar(
            brain=args.brain,
            home=args.home,
            ttl_days=args.ttl_days,
            timeout=args.timeout,
            force=args.force,
            offline=args.offline,
        )
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print(res.get("message") or f"Capability Radar OK (cached={res['cached']}, updates={len(res['updates'])}).")
        return 0

    if args.command == "evaluate":
        res = build_evaluation(
            name=args.name,
            replaces=args.replaces,
            source_url=args.source,
            brain=args.brain,
            home=args.home,
        )
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print(f"Candidate: {res['candidate']} (replaces: {res['replaces_intent']})")
            print(f"Security gate: {res['mandatory_security_gate']}")
            for item in res["rubric_5_axes"]:
                print(f"  - {item['axis']}: {item['question']}")
            print(f"Rule: {res['adoption_threshold']}")
        return 0

    return 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
