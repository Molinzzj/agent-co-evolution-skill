"""Unified SessionStart hook for agent-co-evolution-skill (v3.0).

Combines:
1. Workspace & personal brain drift probe (skills/co-evo-memory/scripts/session_probe.py)
2. Throttled 6h GitHub update check (skills/co-evo-sync/scripts/check_update.py)
3. Throttled 14-day Capability Radar check (skills/co-evo-evolve/scripts/capability_radar.py)

Zero-dependency Python 3.10+. Never throws uncaught exceptions in hook mode.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
from pathlib import Path
from typing import Any


def resolve_plugin_root() -> Path:
    env_root = (
        os.environ.get("CLAUDE_PLUGIN_ROOT", "").strip()
        or os.environ.get("CODEBUDDY_PLUGIN_ROOT", "").strip()
        or os.environ.get("PLUGIN_ROOT", "").strip()
    )
    if env_root:
        candidate = Path(env_root).resolve()
        if candidate.exists():
            return candidate
    return Path(__file__).resolve().parent.parent


def _load_module(name: str, path: Path) -> Any | None:
    if not path.is_file():
        return None
    try:
        spec = importlib.util.spec_from_file_location(name, path)
        if spec is None or spec.loader is None:
            return None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    except Exception:
        return None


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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="SessionStart workspace probe, update checker, and capability radar.")
    parser.add_argument("--workspace", type=Path, default=None, help="Explicit workspace path")
    parser.add_argument("--brain", type=Path, default=None, help="Optional personal brain dir (~/.co-evo)")
    parser.add_argument("--format", choices=("auto", "agy", "claude", "text"), default="auto", help="Output format")
    parser.add_argument("--no-update", action="store_true", help="Skip GitHub update check")
    parser.add_argument("--no-radar", action="store_true", help="Skip 14-day throttled Capability Radar check")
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

    plugin_root = resolve_plugin_root()
    out_fmt = _detect_format(args.format, stdin_payload)
    messages: list[str] = []

    probe_mod = _load_module(
        "co_evo_session_probe",
        plugin_root / "skills" / "co-evo-memory" / "scripts" / "session_probe.py",
    )
    if probe_mod is not None:
        workspace = args.workspace or probe_mod.extract_workspace_from_payload(stdin_payload) or Path.cwd()
        try:
            probe_res = probe_mod.probe_workspace(workspace, brain_dir=args.brain)
            p_msg = probe_res.get("message") if isinstance(probe_res, dict) else None
            if isinstance(p_msg, str) and p_msg.strip():
                messages.append(p_msg.strip())
        except Exception:
            pass

    if not args.no_update:
        upd_mod = _load_module(
            "co_evo_check_update",
            plugin_root / "skills" / "co-evo-sync" / "scripts" / "check_update.py",
        )
        if upd_mod is not None:
            try:
                upd_res = upd_mod.check_for_updates(plugin_root)
                u_msg = upd_res.get("message") if isinstance(upd_res, dict) else None
                if isinstance(u_msg, str) and u_msg.strip():
                    messages.append(u_msg.strip())
            except Exception:
                pass

    if not args.no_radar:
        radar_mod = _load_module(
            "co_evo_capability_radar",
            plugin_root / "skills" / "co-evo-evolve" / "scripts" / "capability_radar.py",
        )
        if radar_mod is not None:
            try:
                # Non-blocking offline cache/TTL read so SessionStart never stalls on network I/O
                radar_res = radar_mod.check_radar(brain=args.brain, offline=True)
                r_msg = radar_res.get("message") if isinstance(radar_res, dict) else None
                if isinstance(r_msg, str) and r_msg.strip():
                    messages.append(r_msg.strip())
            except Exception:
                pass

    if out_fmt == "agy":
        if messages:
            print(json.dumps({"injectSteps": [{"systemMessage": {"systemMessage": m}} for m in messages]}, ensure_ascii=False))
        else:
            print("{}")
        return 0

    if out_fmt == "claude":
        if messages:
            print(
                json.dumps(
                    {
                        "hookSpecificOutput": {
                            "hookEventName": "SessionStart",
                            "additionalContext": "\n".join(messages),
                        }
                    },
                    ensure_ascii=False,
                )
            )
        else:
            print("{}")
        return 0

    if messages:
        for m in messages:
            print(m)
    else:
        print("OK (no startup notices)")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        raise SystemExit(main())
    except Exception:
        print("{}")
        raise SystemExit(0)
