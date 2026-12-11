"""Carrier-agnostic personal & project brain engine for agent-co-evolution v3.0.

Zero-dependency Python 3.10+ script that manages:
- ~/.co-evo/ (canonical personal brain: profile, patterns, growth, projects, capabilities)
- Automatic host detection across 8 AI coding assistants
- Non-destructive, idempotent managed-block projection to all detected hosts
- Atomic knowledge capture (remember) with secret checks and instant re-projection
- Fast local pattern recall without preloading pattern file bodies
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "3.0"
DRY_PREFIX = "[DRY-RUN] "
# Action lines are `verb` + padding to this column + detail. Every script in the suite
# renders through the same width so a mixed log lines up instead of drifting per file.
VERB_WIDTH = 9
PROFILE_MAX_LINES = 50
GROWTH_COMPASS_MAX_LINES = 50
PROJECT_STATE_MAX_LINES = 40

MANAGED_START = "<!-- co-evo:managed:start v3.0 -->"
MANAGED_END = "<!-- co-evo:managed:end -->"
MANAGED_START_RE = re.compile(r"<!--\s*co-evo:managed:start(?:\s+v[0-9.]+)?\s*-->")

PROJECT_START = "<!-- co-evo:project:start v3.0 -->"
PROJECT_END = "<!-- co-evo:project:end -->"
PROJECT_START_RE = re.compile(r"<!--\s*co-evo:project:start(?:\s+v[0-9.]+)?\s*-->")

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

TOKEN_RE = re.compile(r"[a-z0-9]{2,}|[\u4e00-\u9fff]{2,}")

ALL_HOSTS = (
    "antigravity",
    "claude",
    "codex",
    "cursor",
    "dsh",
    "gemini-cli",
    "opencode",
    "workbuddy-desktop",
    "workbuddy-cli",
)

# Hosts whose "rule file" is really a memory file the host itself owns and rewrites. A
# managed block written there can be reflowed, summarised, or dropped without notice, and
# a half-eaten block fails silently — the profile just stops arriving. For these hosts the
# projection is a read-only pointer at `~/.co-evo/profile.md` (surfaced by the
# `SessionStart` hook) and the host's own memory file is never touched.
REFERENCE_ONLY_HOSTS = frozenset({"workbuddy-desktop"})

DEFAULT_PROFILE_MD = """# Personal Collaboration Profile

> Canonical source: `~/.co-evo/profile.md` (keep `<= 50` lines; projected across all detected AI hosts).

## 1. Language & Environment
- **Language**: Always converse and generate user-facing notes in the user's active language.
- **Environment**: `<OS / Shell / primary tools or domains>`
- **Core Priorities**: Save tokens, protect secrets, and keep experience portable across AIs.

## 2. Collaboration Habits
- **Direct & Plain**: Give clear conclusions first in plain language; point out flaws or risks directly.
- **Explain Simply**: When introducing a new pattern or tool mechanism, briefly explain why it helps.
- **Confirm Before Broad Changes**: Show concise options (`<= 3`, mark recommended) on technical forks; show a diff or summary before editing global rules.
- **Verify Facts**: Never guess APIs, paths, or test results; mark unverified items `[unverified]`.

## 3. Security Floor
- Never write plaintext passwords, API keys, tokens, private keys, private IPs, or confidential parameters into docs, memory, or Git; record `.env` paths and variable names only.
- Run `co-evo-audit` before installing or updating any third-party Skill, MCP server, Plugin, Hook, or adapter.

## 4. On-Demand Canonical Brain (Do Not Preload)
- **Cross-project patterns**: Query `~/.co-evo/patterns/index.json` when solving recurring problems.
- **Human growth notes**: Read `~/.co-evo/growth/compass.md` during design, learning, or milestone retros.
- **Projects index**: Read `~/.co-evo/projects/index.md` when referencing past workspaces.
"""

DEFAULT_GROWTH_COMPASS_MD = """# Human-AI Growth Compass

> Canonical source: `~/.co-evo/growth/compass.md` (keep `<= 50` lines; load on demand during design, learning, or retros — never preach during routine tasks).

## Mastered Mental Models (Good Anchors for Analogy)
- `<Add 2-5 concepts you already know deeply so AI can explain new ideas by analogy>`

## Watch-Out Blind Spots
- `<Add recurring traps or decision blind spots you want AI to gently flag>`

## Active Growth Focus
- `<Add 1-3 skills or domains you currently want to level up>`
"""

DEFAULT_GROWTH_LOG_MD = """# Growth Milestones Log

> Compact dated highlights only (no raw transcripts).

"""

DEFAULT_PROJECTS_INDEX_MD = """# Cross-Project Index

> Sanitized registry of active and archived workspaces (zero plaintext secrets or private IPs).

| Project | Path / Alias | Stack / Domain | Reusable Assets | Status |
| :--- | :--- | :--- | :--- | :--- |
"""


def default_capabilities_registry() -> dict[str, Any]:
    """Return default v3.0 Intent-vs-Carrier capability registry."""
    return {
        "schema_version": SCHEMA_VERSION,
        "updated_at": _utc_now(),
        "trusted_sources": [
            {
                "id": "agent-co-evolution-skill",
                "name": "Agent Co-Evolution Skill",
                "kind": "github-release-or-manifest",
                "repo": "Molinzzj/agent-co-evolution-skill",
                "manifest_url": "https://raw.githubusercontent.com/Molinzzj/agent-co-evolution-skill/main/.claude-plugin/plugin.json",
            },
            {
                "id": "agentskills-spec",
                "name": "Open Agent Skills Specification",
                "kind": "github-repo",
                "repo": "agentskills/agentskills",
            },
            {
                "id": "mcp-spec",
                "name": "Model Context Protocol Specification",
                "kind": "github-repo",
                "repo": "modelcontextprotocol/specification",
            },
            {
                "id": "claude-code",
                "name": "Claude Code Releases",
                "kind": "github-release",
                "repo": "anthropics/claude-code",
            },
            {
                "id": "openai-codex",
                "name": "OpenAI Codex CLI Releases",
                "kind": "github-release",
                "repo": "openai/codex",
            },
            {
                "id": "gemini-cli",
                "name": "Gemini CLI Releases",
                "kind": "github-release",
                "repo": "google-gemini/gemini-cli",
            },
            {
                "id": "opencode",
                "name": "OpenCode Releases",
                "kind": "github-release",
                "repo": "anomalyco/opencode",
            },
        ],
        "capabilities": [
            {
                "id": "personal-context-injection",
                "intent": "Make core collaboration profile available on turn 1 across all installed AI hosts",
                "current_carrier": "managed-rule-block",
                "adapter_script": "skills/co-evo-sync/scripts/brain_engine.py",
                "workaround": True,
                "retirement_trigger": "Universal open personal-profile protocol natively read by major AI hosts",
            },
            {
                "id": "project-state-memory",
                "intent": "Preserve compact project state and lazy-loaded module truths across AI switches",
                "current_carrier": "neutral-dot-co-evo-files",
                "adapter_script": "skills/co-evo-init/scripts/scaffold_project.py",
                "workaround": True,
                "retirement_trigger": "Cross-vendor native structured workspace memory standard",
            },
            {
                "id": "session-context-probe",
                "intent": "Surface workspace memory pointer and drift notices at session start in <=50 tokens",
                "current_carrier": "session-start-hook",
                "adapter_script": "hooks/session_start.py",
                "workaround": True,
                "retirement_trigger": "Native zero-config workspace context discovery across all hosts",
            },
            {
                "id": "cross-project-pattern-recall",
                "intent": "Retrieve verified cross-project solutions on demand without preloading docs",
                "current_carrier": "local-json-index-search",
                "adapter_script": "skills/co-evo-sync/scripts/brain_engine.py",
                "workaround": True,
                "retirement_trigger": "Standardized local semantic memory API with privacy boundaries",
            },
            {
                "id": "human-growth-tracking",
                "intent": "Track human mental models, blind spots, and focus domains for two-way growth",
                "current_carrier": "markdown-compass-and-log",
                "adapter_script": "skills/co-evo-sync/scripts/brain_engine.py",
                "workaround": False,
                "retirement_trigger": "Structured portable cognitive profile format with human readability",
            },
            {
                "id": "extension-security-audit",
                "intent": "Prevent prompt injection, stealth Unicode, and supply-chain leaks before adopting tools",
                "current_carrier": "python-prescan-and-rubric",
                "adapter_script": "skills/co-evo-audit/scripts/audit_extension.py",
                "workaround": True,
                "retirement_trigger": "Host-enforced cryptographic signing and capability sandboxing for all extensions",
            },
        ],
    }


def _act(verb: str, detail: str) -> str:
    """Render one action line: verb left-aligned in a fixed column, then the detail.

    This is the single renderer for the suite (`migrate_brain.py` and
    `scaffold_project.py` delegate here). The string carries no dry-run marker: the
    envelope's `dry_run` flag already says whether the action happened, and `--json`
    consumers must not have to strip a prefix back out of their data. `_print_result()`
    adds the marker when printing, once, for every subcommand.
    """
    return f"{verb}{' ' * max(VERB_WIDTH - len(verb), 1)}{detail}"


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _today() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.replace("\r\n", "\n").encode("utf-8")).hexdigest()


def _write_lf(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    if normalized and not normalized.endswith("\n"):
        normalized += "\n"
    path.write_bytes(normalized.encode("utf-8"))


def _detect_eol(path: Path) -> str:
    """Detect existing file line ending style; default to LF for new files."""
    if not path.is_file():
        return "\n"
    try:
        raw = path.read_bytes()
    except OSError:
        return "\n"
    crlf = raw.count(b"\r\n")
    lf_only = raw.count(b"\n") - crlf
    return "\r\n" if (crlf > 0 and crlf >= lf_only) else "\n"


def _write_preserving_eol(path: Path, text: str, *, eol: str | None = None) -> None:
    """Write text while preserving an existing file's CRLF/LF line ending style."""
    target_eol = eol if eol is not None else _detect_eol(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    if normalized and not normalized.endswith("\n"):
        normalized += "\n"
    out = normalized.replace("\n", "\r\n") if target_eol == "\r\n" else normalized
    path.write_bytes(out.encode("utf-8"))


def _unique_backup_dir(parent: Path, stem: str) -> Path:
    """Return a backup directory path that does not already exist.

    Backup names are stamped to the second, so two runs inside one second (a test suite
    looping over hosts, or `init` followed by `project`) would otherwise share a directory
    and the second run's copy would overwrite the first run's — a backup clobbering a
    backup, which is the one failure mode a backup must not have. Collisions get a numeric
    suffix instead.
    """
    if not (parent / stem).exists():
        return parent / stem
    for i in range(1, 1000):
        candidate = parent / f"{stem}-{i}"
        if not candidate.exists():
            return candidate
    return parent / f"{stem}-{datetime.now().strftime('%f')}"


def _backup_if_first_touch(
    path: Path,
    backup_dir: Path,
    label: str,
    *,
    start_re: re.Pattern[str],
    end_marker: str,
) -> Path | None:
    """Back up an existing non-managed host file byte-for-byte before first modification."""
    if not path.is_file():
        return None
    try:
        raw = path.read_bytes()
    except OSError:
        return None
    if not raw.strip():
        return None
    decoded = raw.decode("utf-8", errors="replace")
    if start_re.search(decoded) and end_marker in decoded:
        return None
    backup_dir.mkdir(parents=True, exist_ok=True)
    safe_label = re.sub(r"[^a-zA-Z0-9._-]+", "_", label).strip("_") or "host"
    dst = backup_dir / f"{safe_label}__{path.name}"
    dst.write_bytes(raw)
    return dst


HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
TEMPLATE_PLACEHOLDER_RE = re.compile(
    r"<(?:[^<>`\n]*(?:/|\s+or\s+|\bTODO\b|\bTBD\b|\byour\s+|\bfill\s+|\badd\s+\d)[^<>`\n]*)>",
    re.I,
)


ENV_PLACEHOLDER = "<OS / Shell / primary tools or domains>"


def find_template_placeholders(text: str) -> list[str]:
    """Detect unfilled template placeholders while ignoring HTML comments and path tokens like <module>."""
    cleaned = HTML_COMMENT_RE.sub("", text)
    seen: list[str] = []
    for m in TEMPLATE_PLACEHOLDER_RE.finditer(cleaned):
        tok = m.group(0)
        if tok not in seen:
            seen.append(tok)
    return seen


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")


def _fill_env_placeholder(text: str, env_summary: str) -> str:
    """Replace the template's environment placeholder with a user-supplied summary."""
    return text.replace(f"`{ENV_PLACEHOLDER}`", env_summary).replace(ENV_PLACEHOLDER, env_summary)


def _patch_profile_env(
    brain_dir: Path,
    profile_path: Path,
    env_summary: str,
    *,
    dry_run: bool = False,
) -> tuple[list[str], bool]:
    """Apply `init --env` to an already existing profile.md, backing it up first.

    `init` skips every file that already exists, so without this path a user who ran
    `init` once can never apply `--env` afterwards: the projection error tells them to
    re-run `init --env`, which silently no-ops and leaves them stuck.

    Returns `(actions, changed)`; `changed` is True when profile.md will differ from its
    current content after this call (including a dry run), so the caller can tell the user
    that a re-projection is now due.
    """
    existing = _read_text(profile_path)
    if ENV_PLACEHOLDER not in existing:
        if env_summary in existing:
            return [_act("NOOP", f"{profile_path} (--env already applied)")], False
        return [_act("NOOP", f"{profile_path} (no environment placeholder left; edit profile.md directly)")], False

    # `--env` is placeholder-free (validated by the caller) and every occurrence of
    # ENV_PLACEHOLDER is replaced here, so the content always changes past this point.
    patched = _fill_env_placeholder(existing, env_summary)

    if dry_run:
        return [_act("UPDATED", f"{profile_path} (--env patched in place)")], True

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_dir = _unique_backup_dir(brain_dir / "backups", f"pre-init-{stamp}")
    backup_dir.mkdir(parents=True, exist_ok=True)
    (backup_dir / profile_path.name).write_bytes(profile_path.read_bytes())
    _write_lf(profile_path, patched)
    return [_act("BACKUP", str(backup_dir)), _act("UPDATED", f"{profile_path} (--env patched in place)")], True


def _template_root() -> Path | None:
    skills_root = Path(__file__).resolve().parents[2]
    candidate = skills_root / "co-evo-init" / "assets" / "templates" / "personal-brain"
    return candidate if candidate.is_dir() else None


def _load_template_or_default(filename: str, fallback: str) -> str:
    troot = _template_root()
    if troot is not None:
        fpath = troot / filename
        if fpath.is_file():
            return _read_text(fpath)
    return fallback


def scan_text_for_secrets(text: str) -> list[str]:
    """Return rule hits (line:rule) without ever echoing secret values."""
    hits: list[str] = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        for rule_name, pattern in SECRET_PATTERNS:
            if pattern.search(line):
                hits.append(f"line {lineno}: [{rule_name}]")
        for pw_re in (PASSWORD_QUOTED_RE, PASSWORD_UNQUOTED_RE):
            m = pw_re.search(line)
            if m:
                val = m.group(1).strip().lower()
                if val not in SAFE_PLACEHOLDERS and not val.startswith("<"):
                    hits.append(f"line {lineno}: [password-assignment]")
                    break
    return hits


def resolve_brain_dir(brain: Path | None = None, home: Path | None = None) -> Path:
    if brain is not None:
        return brain.expanduser().resolve()
    env_dir = os.environ.get("CO_EVO_HOME", "").strip()
    if env_dir:
        return Path(env_dir).expanduser().resolve()
    base_home = (home or Path.home()).expanduser().resolve()
    return base_home / ".co-evo"


def _find_workbuddy_desktop_global(home: Path) -> Path | None:
    """Locate the host-owned WorkBuddy Desktop memory file (reported, never written)."""
    wb_root = home / ".workbuddy"
    if not wb_root.is_dir():
        return None
    for cand in sorted(wb_root.glob("user-*-personal")):
        if cand.is_dir():
            return cand / "MEMORY.md"
    return None


def _dsh_root(home: Path) -> Path:  # keep in sync with capability_radar._dsh_root
    """Resolve the DeepSeek Harness home: `$DSH_HOME` for the real user home, else `~/.dsh`.

    An explicit `--home` stays authoritative so tests and sandboxed runs never write the
    developer's real DSH config through an inherited environment variable.
    """
    env_dir = os.environ.get("DSH_HOME", "").strip()
    if env_dir and home.resolve() == Path.home().resolve():
        return Path(env_dir).expanduser().resolve()
    return home / ".dsh"


def _host_global_target(host: str, home: Path) -> Path | None:
    mapping: dict[str, Path | None] = {
        "antigravity": home / ".gemini" / "GEMINI.md",
        "claude": home / ".claude" / "CLAUDE.md",
        "codex": home / ".codex" / "AGENTS.md",
        "cursor": None,
        "dsh": _dsh_root(home) / "AGENTS.md",
        "gemini-cli": home / ".gemini" / "GEMINI.md",
        "opencode": home / ".config" / "opencode" / "AGENTS.md",
        "workbuddy-desktop": None,
        "workbuddy-cli": home / ".codebuddy" / "CODEBUDDY.md",
    }
    return mapping.get(host)


def host_project_target(host: str, workspace: Path) -> Path | None:
    mapping: dict[str, Path | None] = {
        "antigravity": workspace / "GEMINI.md",
        "claude": workspace / "CLAUDE.md",
        "codex": workspace / "AGENTS.md",
        "cursor": workspace / ".cursor" / "rules" / "co-evo.mdc",
        "dsh": workspace / "AGENTS.md",
        "gemini-cli": workspace / "GEMINI.md",
        "opencode": workspace / "AGENTS.md",
        "workbuddy-desktop": None,
        "workbuddy-cli": workspace / "CODEBUDDY.md",
        "generic": workspace / "AGENTS.md",
    }
    return mapping.get(host, workspace / "AGENTS.md")


def detect_hosts(home: Path | None = None, brain: Path | None = None) -> dict[str, Any]:
    """Detect installed AI coding hosts and inspect existing rule files (read-only)."""
    h = (home or Path.home()).expanduser().resolve()
    b = resolve_brain_dir(brain, h)

    detectors: dict[str, list[Path]] = {
        "antigravity": [h / ".gemini" / "antigravity", h / ".gemini" / "config", h / ".gemini" / "GEMINI.md"],
        "claude": [h / ".claude"],
        "codex": [h / ".codex", h / ".agents"],
        "cursor": [h / ".cursor"],
        "dsh": [_dsh_root(h)],
        "gemini-cli": [h / ".gemini" / "settings.json", h / ".gemini" / "skills"],
        "opencode": [h / ".config" / "opencode"],
        "workbuddy-desktop": [h / ".workbuddy"],
        "workbuddy-cli": [h / ".codebuddy"],
    }

    hosts_info: list[dict[str, Any]] = []
    detected_names: list[str] = []

    for host in ALL_HOSTS:
        markers = [p for p in detectors[host] if p.exists()]
        installed = bool(markers)
        reference_only = host in REFERENCE_ONLY_HOSTS
        g_target = _host_global_target(host, h)
        host_memory = _find_workbuddy_desktop_global(h) if host == "workbuddy-desktop" else None
        # Reference hosts are inspected through the file they own, so `detect` can still
        # show whether it exists and whether an older release left a managed block behind.
        # Reading it is fine; writing to it is not.
        inspect_target = g_target if g_target is not None else host_memory
        g_exists = bool(inspect_target and inspect_target.is_file())
        has_managed = False
        line_count = 0
        if g_exists and inspect_target is not None:
            txt = _read_text(inspect_target)
            line_count = len(txt.splitlines())
            has_managed = bool(MANAGED_START_RE.search(txt) and MANAGED_END in txt)
        if installed:
            detected_names.append(host)
        hosts_info.append(
            {
                "host": host,
                "installed": installed,
                "global_rule_path": str(g_target) if g_target is not None else None,
                "global_rule_exists": g_exists,
                "global_rule_lines": line_count,
                "has_managed_block": has_managed,
                "ui_export_only": host == "cursor",
                "projection_mode": "reference" if reference_only else "managed",
                # Reported for reference hosts so the user can see which file is theirs,
                # never as a write target.
                "host_memory_path": str(host_memory) if host_memory is not None else None,
            }
        )

    return {
        "home": str(h),
        "brain_dir": str(b),
        "brain_initialized": (b / "manifest.json").is_file() and (b / "profile.md").is_file(),
        "detected_hosts": detected_names,
        "hosts": hosts_info,
    }


def init_brain(
    *,
    brain: Path | None = None,
    home: Path | None = None,
    language: str = "auto",
    env: str = "",
    force: bool = False,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Initialize ~/.co-evo/ canonical personal brain."""
    h = (home or Path.home()).expanduser().resolve()
    b = resolve_brain_dir(brain, h)
    actions: list[str] = []
    hints: list[str] = []

    if env.strip():
        secret_hits = scan_text_for_secrets(env)
        if secret_hits:
            return {"ok": False, "errors": [f"Refused to save secret pattern in --env ({', '.join(secret_hits[:5])})"], "actions": actions, "hints": hints}
        env_placeholders = find_template_placeholders(env)
        if env_placeholders:
            return {
                "ok": False,
                "errors": [f"Refused to save unfilled placeholder in --env ({', '.join(env_placeholders[:3])})"],
                "actions": actions,
                "hints": hints,
            }

    profile_text = _load_template_or_default("profile.md", DEFAULT_PROFILE_MD)
    if env.strip():
        profile_text = _fill_env_placeholder(profile_text, env.strip())
    compass_text = _load_template_or_default("growth-compass.md", DEFAULT_GROWTH_COMPASS_MD)
    projects_text = _load_template_or_default("projects-index.md", DEFAULT_PROJECTS_INDEX_MD)

    troot = _template_root()
    reg_tmpl = troot / "capabilities-registry.json" if troot is not None else None
    if reg_tmpl is not None and reg_tmpl.is_file():
        registry_text = _read_text(reg_tmpl)
    else:
        registry_text = json.dumps(default_capabilities_registry(), indent=2, ensure_ascii=False) + "\n"

    files_to_create: list[tuple[Path, str]] = [
        (b / "profile.md", profile_text),
        (b / "patterns" / "index.json", json.dumps({"schema_version": SCHEMA_VERSION, "patterns": []}, indent=2) + "\n"),
        (b / "growth" / "compass.md", compass_text),
        (b / "growth" / "log.md", DEFAULT_GROWTH_LOG_MD),
        (b / "projects" / "index.md", projects_text),
        (b / "capabilities" / "registry.json", registry_text),
    ]

    profile_path = b / "profile.md"
    newly_initialized = False
    for fpath, content in files_to_create:
        existed = fpath.exists()
        if existed and not force:
            if fpath == profile_path and env.strip():
                patch_actions, changed = _patch_profile_env(b, fpath, env.strip(), dry_run=dry_run)
                actions.extend(patch_actions)
                if changed:
                    hints.append(
                        "profile.md now differs from the last host projection — run "
                        "`brain_engine.py project --hosts auto` to re-project it."
                    )
                continue
            actions.append(_act("SKIPPED", str(fpath)))
            continue
        tag = "UPDATED" if existed else "CREATED"
        if not dry_run:
            _write_lf(fpath, content)
        actions.append(_act(tag, str(fpath)))
        if fpath == profile_path and not existed:
            newly_initialized = True

    manifest_path = b / "manifest.json"
    if not manifest_path.exists() or force:
        actual_profile = _read_text(b / "profile.md") if (b / "profile.md").is_file() else profile_text
        now = _utc_now()
        manifest = {
            "schema_version": SCHEMA_VERSION,
            "created_at": now,
            "updated_at": now,
            "language": language,
            "profile_sha256": _sha256_text(actual_profile),
            "projected_hosts": [],
            "managed_files": [],
        }
        tag = "UPDATED" if manifest_path.exists() else "CREATED"
        if not dry_run:
            _write_lf(manifest_path, json.dumps(manifest, indent=2, ensure_ascii=False))
        actions.append(_act(tag, str(manifest_path)))
    else:
        actions.append(_act("SKIPPED", str(manifest_path)))

    if newly_initialized:
        hints.append("profile.md created — run `brain_engine.py project --hosts auto` to project it onto your host rule files.")

    return {"ok": True, "brain_dir": str(b), "dry_run": dry_run, "actions": actions, "hints": hints}


def upsert_managed_block(
    existing_text: str,
    block_body: str,
    *,
    start_marker: str,
    end_marker: str,
    start_re: re.Pattern[str],
    prepend_header: str = "",
) -> str:
    """Idempotently replace or append a managed block without touching external content."""
    managed = f"{start_marker}\n{block_body.strip()}\n{end_marker}"
    norm = existing_text.replace("\r\n", "\n").replace("\r", "\n")

    start_m = start_re.search(norm)
    if start_m is not None:
        end_idx = norm.find(end_marker, start_m.end())
        if end_idx != -1:
            end_pos = end_idx + len(end_marker)
            updated = norm[: start_m.start()] + managed + norm[end_pos:]
            return updated if updated.endswith("\n") else updated + "\n"

    stripped = norm.rstrip("\n")
    if not stripped:
        prefix = prepend_header.rstrip("\n") + "\n\n" if prepend_header.strip() else ""
        return prefix + managed + "\n"
    return stripped + "\n\n" + managed + "\n"


def _compile_personal_block(profile_text: str, brain_dir: Path) -> str:
    brain_display = "~/.co-evo" if brain_dir == (Path.home().resolve() / ".co-evo") else brain_dir.as_posix()
    lines = [
        f"> Managed by `agent-co-evolution` v{SCHEMA_VERSION}. Edit source at `{brain_display}/profile.md` (auto-projected across hosts).",
        "",
        profile_text.strip(),
    ]
    return "\n".join(lines)


def _compile_project_block(workspace: Path) -> str:
    project_name = workspace.name
    meta_path = workspace / ".co-evo" / "meta.json"
    tier = "light"
    if meta_path.is_file():
        try:
            meta = json.loads(_read_text(meta_path))
            project_name = str(meta.get("project_name") or project_name)
            tier = str(meta.get("tier") or tier)
        except Exception:
            pass

    lines = [
        f"## Co-Evolution Project Context (`{project_name}`)",
        "- **Canonical Memory**: Read `.co-evo/state.md` on demand for current status and module index.",
        "- **Lazy Module Loading**: Read ONLY the specific `.co-evo/modules/<module>.md` needed for the current task (never preload all modules).",
        "- **Updates**: After substantial changes, refresh only touched `.co-evo/modules/<module>.md` and `.co-evo/state.md` (`<= 40` lines). Keep secrets out of `.co-evo/`.",
    ]
    if tier == "standard" or (workspace / "docs" / "spec.md").is_file():
        lines.append("- **Scope & Decisions**: Check `docs/spec.md` for `AC-n`/Backlog and log major trade-offs in `docs/decisions.md`.")
    elif (workspace / ".co-evo" / "decisions.md").is_file():
        lines.append("- **Decisions**: Record major technical trade-offs in `.co-evo/decisions.md`.")
    return "\n".join(lines)


def _resolve_target_hosts(hosts_arg: str, detected: list[str]) -> list[str]:
    if not hosts_arg or hosts_arg.strip().lower() == "auto":
        return list(detected)
    requested = [item.strip().lower() for item in hosts_arg.split(",") if item.strip()]
    valid: list[str] = []
    for h in requested:
        if h in ALL_HOSTS or h == "generic":
            if h not in valid:
                valid.append(h)
    return valid


def project_brain(
    *,
    brain: Path | None = None,
    home: Path | None = None,
    hosts: str = "auto",
    workspace: Path | None = None,
    workspace_only: bool = False,
    allow_placeholders: bool = False,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Compile ~/.co-evo/profile.md (and optional workspace .co-evo/) into host rule files."""
    h = (home or Path.home()).expanduser().resolve()
    b = resolve_brain_dir(brain, h)
    actions: list[str] = []
    errors: list[str] = []
    backups: list[str] = []
    backup_stamp = datetime.now().strftime("%Y%m%d-%H%M%S")

    det = detect_hosts(h, b)
    target_hosts = _resolve_target_hosts(hosts, det["detected_hosts"])

    managed_records: list[dict[str, str]] = []
    profile_path = b / "profile.md"

    if not workspace_only and profile_path.is_file():
        profile_text = _read_text(profile_path)
        line_count = len(profile_text.splitlines())
        if line_count > PROFILE_MAX_LINES:
            errors.append(f"{profile_path}: {line_count} lines exceeds limit ({PROFILE_MAX_LINES})")
        secret_hits = scan_text_for_secrets(profile_text)
        if secret_hits:
            errors.append(f"{profile_path}: secret pattern blocked ({', '.join(secret_hits[:5])})")
        if not allow_placeholders:
            placeholders = find_template_placeholders(profile_text)
            if placeholders:
                env_hint = (
                    "run 'brain_engine.py init --env \"<OS / shell / tools>\"' to patch profile.md in place, "
                    if ENV_PLACEHOLDER in placeholders
                    else ""
                )
                errors.append(
                    f"{profile_path}: contains unfilled template placeholder(s): {', '.join(placeholders[:3])}. "
                    f"Fill them in, {env_hint}or pass --allow-placeholders to project anyway."
                )
        if errors:
            return {"ok": False, "errors": errors, "actions": actions, "backups": backups}

        block = _compile_personal_block(profile_text, b)
        seen_paths: set[Path] = set()
        personal_backup_dir = _unique_backup_dir(b / "backups", f"pre-project-{backup_stamp}")

        for host in target_hosts:
            if host == "cursor":
                export_path = b / "exports" / "cursor-user-rules.txt"
                content = block + "\n"
                changed = not export_path.is_file() or _read_text(export_path) != content
                tag = "UNCHANGED" if not changed else ("UPDATED" if export_path.exists() else "CREATED")
                if changed and not dry_run:
                    _write_lf(export_path, content)
                actions.append(_act(tag, f"{export_path} (cursor UI paste export)"))
                managed_records.append(
                    {
                        "host": host,
                        "path": str(export_path),
                        "sha256": _sha256_text(content),
                        "projected_at": _utc_now(),
                        "mode": "managed",
                    }
                )
                continue

            if host in REFERENCE_ONLY_HOSTS:
                actions.append(
                    _act("REFERENCE", f"{profile_path} ({host}: read-only pointer, host memory file untouched)")
                )
                managed_records.append(
                    {
                        "host": host,
                        "path": str(profile_path),
                        "sha256": _sha256_text(block),
                        "projected_at": _utc_now(),
                        "mode": "reference",
                    }
                )
                continue

            g_path = _host_global_target(host, h)
            if g_path is None:
                actions.append(_act("SKIPPED", f"{host} (no resolvable global rule path)"))
                continue
            resolved_g = g_path.resolve()
            if resolved_g in seen_paths:
                actions.append(_act("DEDUPED", f"{resolved_g} ({host} shares target)"))
                continue
            seen_paths.add(resolved_g)

            existing = _read_text(resolved_g) if resolved_g.is_file() else ""
            orig_eol = _detect_eol(resolved_g)
            rendered = upsert_managed_block(
                existing,
                block,
                start_marker=MANAGED_START,
                end_marker=MANAGED_END,
                start_re=MANAGED_START_RE,
            )
            changed = rendered != existing
            tag = "UNCHANGED" if not changed else ("UPDATED" if resolved_g.exists() else "CREATED")
            if changed and not dry_run:
                bak = _backup_if_first_touch(
                    resolved_g,
                    personal_backup_dir,
                    host,
                    start_re=MANAGED_START_RE,
                    end_marker=MANAGED_END,
                )
                if bak is not None:
                    backups.append(str(bak))
                    actions.append(_act("BACKUP", str(bak)))
                _write_preserving_eol(resolved_g, rendered, eol=orig_eol)
            actions.append(_act(tag, f"{resolved_g} ({host})"))
            managed_records.append(
                {
                    "host": host,
                    "path": str(resolved_g),
                    "sha256": _sha256_text(rendered),
                    "projected_at": _utc_now(),
                    "mode": "managed",
                }
            )

        manifest_path = b / "manifest.json"
        if not dry_run:
            manifest: dict[str, Any] = {}
            if manifest_path.is_file():
                try:
                    manifest = json.loads(_read_text(manifest_path))
                except Exception:
                    manifest = {}
            manifest.setdefault("schema_version", SCHEMA_VERSION)
            manifest.setdefault("created_at", _utc_now())
            manifest["updated_at"] = _utc_now()
            manifest["profile_sha256"] = _sha256_text(profile_text)
            manifest["projected_hosts"] = target_hosts
            manifest["managed_files"] = managed_records
            _write_lf(manifest_path, json.dumps(manifest, indent=2, ensure_ascii=False))
    elif not workspace_only and workspace is None:
        errors.append(f"Personal brain not initialized: {profile_path} not found (run 'brain_engine.py init')")
        return {"ok": False, "errors": errors, "actions": actions, "backups": backups}

    if workspace is not None:
        ws = workspace.expanduser().resolve()
        ws_state = ws / ".co-evo" / "state.md"
        if not ws_state.is_file():
            errors.append(f"Project brain not found: {ws_state}")
            return {"ok": False, "errors": errors, "actions": actions, "backups": backups}

        ws_hosts = target_hosts if target_hosts else ["generic"]
        proj_block = _compile_project_block(ws)
        seen_ws: set[Path] = set()
        projected_ws: list[str] = []
        ws_backup_dir = _unique_backup_dir(ws / ".co-evo" / "backups", f"pre-project-{backup_stamp}")

        for host in ws_hosts:
            if host in REFERENCE_ONLY_HOSTS:
                actions.append(
                    _act("REFERENCE", f"{ws_state} (project:{host}: read-only pointer, host memory file untouched)")
                )
                continue
            p_target = host_project_target(host, ws)
            if p_target is None:
                actions.append(_act("SKIPPED", f"{host} (no resolvable project rule path)"))
                continue
            p_path = p_target.resolve()
            if p_path in seen_ws:
                actions.append(_act("DEDUPED", f"{p_path} ({host} shares project rule)"))
                continue
            seen_ws.add(p_path)
            existing = _read_text(p_path) if p_path.is_file() else ""
            orig_eol = _detect_eol(p_path)
            mdc_header = ""
            if p_path.suffix == ".mdc" and not existing.strip():
                mdc_header = '---\ndescription: "Co-Evolution project context pointer"\nalwaysApply: true\n---'
            rendered = upsert_managed_block(
                existing,
                proj_block,
                start_marker=PROJECT_START,
                end_marker=PROJECT_END,
                start_re=PROJECT_START_RE,
                prepend_header=mdc_header,
            )
            changed = rendered != existing
            tag = "UNCHANGED" if not changed else ("UPDATED" if p_path.exists() else "CREATED")
            if changed and not dry_run:
                bak = _backup_if_first_touch(
                    p_path,
                    ws_backup_dir,
                    host,
                    start_re=PROJECT_START_RE,
                    end_marker=PROJECT_END,
                )
                if bak is not None:
                    backups.append(str(bak))
                    actions.append(_act("BACKUP", str(bak)))
                _write_preserving_eol(p_path, rendered, eol=orig_eol)
            actions.append(_act(tag, f"{p_path} (project:{host})"))
            projected_ws.append(p_path.relative_to(ws).as_posix())

        meta_path = ws / ".co-evo" / "meta.json"
        if meta_path.is_file() and not dry_run:
            try:
                meta = json.loads(_read_text(meta_path))
                meta["adapters_projected"] = projected_ws
                meta["updated_at"] = _utc_now()
                _write_lf(meta_path, json.dumps(meta, indent=2, ensure_ascii=False))
            except Exception:
                pass

    return {
        "ok": True,
        "brain_dir": str(b),
        "projected_hosts": target_hosts,
        "dry_run": dry_run,
        "actions": actions,
        "backups": backups,
    }


def _append_bullet_to_section(text: str, section_hint: str, bullet: str) -> str:
    lines = text.replace("\r\n", "\n").splitlines()
    target_idx: int | None = None
    hint_low = section_hint.strip().lower()
    if hint_low:
        for idx, line in enumerate(lines):
            if line.startswith("## ") and hint_low in line.lower():
                target_idx = idx
                break

    entry_line = bullet if bullet.lstrip().startswith("- ") else f"- {bullet}"
    if target_idx is None:
        lines.append(entry_line)
        return "\n".join(lines) + "\n"

    insert_at = len(lines)
    for idx in range(target_idx + 1, len(lines)):
        if lines[idx].startswith("## "):
            insert_at = idx
            break
    while insert_at > target_idx + 1 and not lines[insert_at - 1].strip():
        insert_at -= 1
    lines.insert(insert_at, entry_line)
    return "\n".join(lines) + "\n"


def _slugify(raw: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", raw.strip().lower()).strip("-")
    return slug[:60] or "pattern"


def remember_entry(
    *,
    kind: str,
    brain: Path | None = None,
    home: Path | None = None,
    entry: str = "",
    section: str = "",
    pattern_id: str = "",
    title: str = "",
    tags: str = "",
    summary: str = "",
    body: str = "",
    category: str = "milestone",
    project_after: bool = False,
    allow_placeholders: bool = False,
    hosts: str = "auto",
    dry_run: bool = False,
) -> dict[str, Any]:
    """Atomically store a verified item into ~/.co-evo/ (profile, pattern, or growth)."""
    h = (home or Path.home()).expanduser().resolve()
    b = resolve_brain_dir(brain, h)
    if not (b / "manifest.json").is_file():
        return {"ok": False, "errors": [f"Personal brain not initialized at {b}; run init first."]}

    check_payload = "\n".join(x for x in (entry, title, summary, body) if x)
    secret_hits = scan_text_for_secrets(check_payload)
    if secret_hits:
        return {"ok": False, "errors": [f"Refused to save secret pattern ({', '.join(secret_hits[:5])})"]}

    actions: list[str] = []

    if kind == "profile":
        if not entry.strip():
            return {"ok": False, "errors": ["--entry is required for --kind profile"]}
        p_path = b / "profile.md"
        current = _read_text(p_path) if p_path.is_file() else DEFAULT_PROFILE_MD
        updated = _append_bullet_to_section(current, section or "Collaboration", entry.strip())
        if len(updated.splitlines()) > PROFILE_MAX_LINES:
            return {
                "ok": False,
                "errors": [f"Adding entry would exceed profile.md {PROFILE_MAX_LINES}-line budget; prune first."],
            }
        if not dry_run:
            _write_lf(p_path, updated)
        actions.append(_act("UPDATED", str(p_path)))

        proj_res = None
        if project_after:
            proj_res = project_brain(
                brain=b,
                home=h,
                hosts=hosts,
                allow_placeholders=allow_placeholders,
                dry_run=dry_run,
            )
            if not proj_res.get("ok"):
                return proj_res
            actions.extend(proj_res.get("actions", []))
        return {"ok": True, "kind": kind, "dry_run": dry_run, "actions": actions}

    if kind == "pattern":
        pat_title = title.strip() or entry.strip()
        if not pat_title:
            return {"ok": False, "errors": ["--title (or --entry) is required for --kind pattern"]}
        pid = _slugify(pattern_id or pat_title)
        tag_list = sorted({t.strip().lower() for t in tags.split(",") if t.strip()})
        pat_summary = summary.strip() or pat_title
        pat_body = body.strip() or entry.strip() or pat_summary

        pat_path = b / "patterns" / f"{pid}.md"
        pat_existed = pat_path.is_file()
        pat_doc = (
            f"# {pat_title}\n\n"
            f"- **ID**: `{pid}`\n"
            f"- **Tags**: {', '.join(f'`{t}`' for t in tag_list) if tag_list else '`general`'}\n"
            f"- **Updated**: {_today()}\n\n"
            f"## Summary\n{pat_summary}\n\n"
            f"## Verified Guidance\n{pat_body}\n"
        )
        idx_path = b / "patterns" / "index.json"
        idx_existed = idx_path.is_file()
        idx_data: dict[str, Any] = {"schema_version": SCHEMA_VERSION, "patterns": []}
        if idx_existed:
            try:
                loaded = json.loads(_read_text(idx_path))
                if isinstance(loaded, dict) and isinstance(loaded.get("patterns"), list):
                    idx_data = loaded
            except Exception:
                pass

        patterns_list: list[dict[str, Any]] = idx_data["patterns"]
        existing_rec = next((p for p in patterns_list if p.get("id") == pid), None)
        rec = {
            "id": pid,
            "title": pat_title,
            "tags": tag_list,
            "summary": pat_summary,
            "path": f"patterns/{pid}.md",
            "verified_count": int(existing_rec.get("verified_count", 0)) + 1 if existing_rec else 1,
            "updated_at": _today(),
        }
        if existing_rec is not None:
            patterns_list[patterns_list.index(existing_rec)] = rec
        else:
            patterns_list.append(rec)

        if not dry_run:
            _write_lf(pat_path, pat_doc)
            _write_lf(idx_path, json.dumps(idx_data, indent=2, ensure_ascii=False))
        # A brand-new pattern file is a creation, not an update: reporting `UPDATED` for a
        # file that did not exist made the action line lie about what happened on disk.
        pat_tag = "UPDATED" if pat_existed else "CREATED"
        idx_tag = "UPDATED" if idx_existed else "CREATED"
        actions.append(_act(pat_tag, str(pat_path)))
        actions.append(_act(idx_tag, str(idx_path)))
        return {"ok": True, "kind": kind, "pattern_id": pid, "dry_run": dry_run, "actions": actions}

    if kind == "growth":
        if not entry.strip():
            return {"ok": False, "errors": ["--entry is required for --kind growth"]}
        cat = category.strip().lower()
        if cat == "milestone":
            log_path = b / "growth" / "log.md"
            log_existed = log_path.is_file()
            current = _read_text(log_path) if log_existed else DEFAULT_GROWTH_LOG_MD
            line = f"- [{_today()}] {entry.strip()}\n"
            updated = current.rstrip("\n") + "\n" + line
            if not dry_run:
                _write_lf(log_path, updated)
            actions.append(_act("UPDATED" if log_existed else "CREATED", str(log_path)))
            return {"ok": True, "kind": kind, "category": cat, "dry_run": dry_run, "actions": actions}

        section_map = {
            "model": "Mastered Mental Models",
            "blindspot": "Watch-Out Blind Spots",
            "focus": "Active Growth Focus",
        }
        sec_hint = section_map.get(cat, "Active Growth Focus")
        compass_path = b / "growth" / "compass.md"
        compass_existed = compass_path.is_file()
        current = _read_text(compass_path) if compass_existed else DEFAULT_GROWTH_COMPASS_MD
        updated = _append_bullet_to_section(current, sec_hint, entry.strip())
        if len(updated.splitlines()) > GROWTH_COMPASS_MAX_LINES:
            return {
                "ok": False,
                "errors": [f"Adding entry would exceed growth/compass.md {GROWTH_COMPASS_MAX_LINES}-line budget; prune first."],
            }
        if not dry_run:
            _write_lf(compass_path, updated)
        actions.append(_act("UPDATED" if compass_existed else "CREATED", str(compass_path)))
        return {"ok": True, "kind": kind, "category": cat, "dry_run": dry_run, "actions": actions}

    return {"ok": False, "errors": [f"Unknown --kind: {kind}"]}


def search_patterns(
    *,
    query: str = "",
    tags: str = "",
    brain: Path | None = None,
    home: Path | None = None,
    limit: int = 5,
) -> dict[str, Any]:
    """Search patterns/index.json without reading pattern file bodies."""
    b = resolve_brain_dir(brain, home)
    idx_path = b / "patterns" / "index.json"
    if not idx_path.is_file():
        return {"ok": True, "brain_dir": str(b), "matches": []}

    try:
        data = json.loads(_read_text(idx_path))
        patterns = data.get("patterns", []) if isinstance(data, dict) else []
    except Exception as exc:
        return {"ok": False, "errors": [f"Invalid index.json: {exc}"], "matches": []}

    q_tokens = set(TOKEN_RE.findall(query.lower()))
    req_tags = {t.strip().lower() for t in tags.split(",") if t.strip()}
    scored: list[tuple[float, dict[str, Any]]] = []

    for pat in patterns:
        if not isinstance(pat, dict):
            continue
        p_tags = {str(t).lower() for t in pat.get("tags", [])}
        if req_tags and not (req_tags & p_tags):
            continue
        if not q_tokens and not req_tags:
            scored.append((float(pat.get("verified_count", 1)), pat))
            continue

        hay = f"{pat.get('id', '')} {pat.get('title', '')} {pat.get('summary', '')} {' '.join(p_tags)}".lower()
        h_tokens = set(TOKEN_RE.findall(hay))
        overlap = len(q_tokens & h_tokens)
        tag_bonus = 2.0 * len(req_tags & p_tags) + 1.5 * len(q_tokens & p_tags)
        substr_bonus = 1.0 if (query.strip() and query.strip().lower() in hay) else 0.0
        score = overlap + tag_bonus + substr_bonus
        if score > 0:
            scored.append((score, pat))

    scored.sort(key=lambda pair: (-pair[0], str(pair[1].get("id", ""))))
    matches = [
        {
            "id": p.get("id"),
            "title": p.get("title"),
            "tags": p.get("tags", []),
            "summary": p.get("summary"),
            "path": str((b / str(p.get("path", ""))).resolve()),
            "rel_path": p.get("path"),
            "score": round(sc, 2),
        }
        for sc, p in scored[: max(1, limit)]
    ]
    return {"ok": True, "brain_dir": str(b), "matches": matches}


def brain_status(*, brain: Path | None = None, home: Path | None = None) -> dict[str, Any]:
    """Inspect canonical brain health, counts, and cross-host projection drift."""
    h = (home or Path.home()).expanduser().resolve()
    b = resolve_brain_dir(brain, h)
    det = detect_hosts(h, b)

    manifest_path = b / "manifest.json"
    profile_path = b / "profile.md"
    if not manifest_path.is_file() or not profile_path.is_file():
        return {
            "initialized": False,
            "brain_dir": str(b),
            "detected_hosts": det["detected_hosts"],
            "drift": False,
            "drift_reasons": [],
        }

    manifest = json.loads(_read_text(manifest_path))
    profile_text = _read_text(profile_path)
    cur_sha = _sha256_text(profile_text)
    drift_reasons: list[str] = []

    if manifest.get("profile_sha256") != cur_sha:
        drift_reasons.append("profile.md modified since last host projection")

    projected_hosts = set(manifest.get("projected_hosts", []))
    unprojected = [host for host in det["detected_hosts"] if host not in projected_hosts]
    if unprojected:
        drift_reasons.append(f"newly detected host(s) not yet projected: {', '.join(unprojected)}")

    pat_count = 0
    idx_path = b / "patterns" / "index.json"
    if idx_path.is_file():
        try:
            pat_count = len(json.loads(_read_text(idx_path)).get("patterns", []))
        except Exception:
            pat_count = 0

    return {
        "initialized": True,
        "schema_version": manifest.get("schema_version", "unknown"),
        "brain_dir": str(b),
        "profile_lines": len(profile_text.splitlines()),
        "profile_limit": PROFILE_MAX_LINES,
        "pattern_count": pat_count,
        "detected_hosts": det["detected_hosts"],
        "projected_hosts": sorted(projected_hosts),
        "reference_only_hosts": sorted(h for h in det["detected_hosts"] if h in REFERENCE_ONLY_HOSTS),
        "drift": bool(drift_reasons),
        "drift_reasons": drift_reasons,
    }


def _print_result(res: dict[str, Any]) -> None:
    """Render one result envelope for humans.

    Envelope `actions` stay marker-free: they are the machine-readable contract
    shared with `--json`, where the `dry_run` field already says what they are.
    The marker is therefore applied here, once, for every subcommand that prints
    actions — hand-rolling it per branch is exactly how `remember` drifted into
    printing a dry run as `UPDATED <path>`, indistinguishable from a real write.
    """
    for err in res.get("errors", []):
        print(f"[ERROR] {err}", file=sys.stderr)
    prefix = DRY_PREFIX if res.get("dry_run") else ""
    for act in res.get("actions", []):
        print(f"{prefix}{act}")
    for hint in res.get("hints", []):
        print(f"[HINT] {hint}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Canonical personal/project brain & multi-host projector (v3.0).")
    sub = parser.add_subparsers(dest="command", required=True)

    p_det = sub.add_parser("detect", help="Detect installed AI hosts and existing config files")
    p_det.add_argument("--home", type=Path, default=None)
    p_det.add_argument("--brain", type=Path, default=None)
    p_det.add_argument("--json", action="store_true")

    p_init = sub.add_parser("init", help="Initialize ~/.co-evo/ canonical personal brain")
    p_init.add_argument("--home", type=Path, default=None)
    p_init.add_argument("--brain", type=Path, default=None)
    p_init.add_argument("--lang", default="auto")
    p_init.add_argument("--env", default="", help="Optional OS/shell/tools summary to replace the template placeholder in profile.md")
    p_init.add_argument("--force", action="store_true")
    p_init.add_argument("--dry-run", action="store_true")
    p_init.add_argument("--json", action="store_true")

    p_proj = sub.add_parser("project", help="Project canonical brain into host-native managed rule blocks")
    p_proj.add_argument("--home", type=Path, default=None)
    p_proj.add_argument("--brain", type=Path, default=None)
    p_proj.add_argument("--hosts", default="auto", help="'auto' or comma-separated host names")
    p_proj.add_argument("--workspace", type=Path, default=None, help="Optional project directory containing .co-evo/")
    p_proj.add_argument("--workspace-only", action="store_true", help="Project only workspace .co-evo/ adapters without touching global host rules")
    p_proj.add_argument("--allow-placeholders", action="store_true", help="Allow projecting profile.md even if template placeholders remain")
    p_proj.add_argument("--dry-run", action="store_true")
    p_proj.add_argument("--json", action="store_true")

    p_rem = sub.add_parser("remember", help="Atomically record a verified item into ~/.co-evo/")
    p_rem.add_argument("--kind", choices=("profile", "pattern", "growth"), required=True)
    p_rem.add_argument("--home", type=Path, default=None)
    p_rem.add_argument("--brain", type=Path, default=None)
    p_rem.add_argument("--entry", default="")
    p_rem.add_argument("--section", default="")
    p_rem.add_argument("--id", dest="pattern_id", default="")
    p_rem.add_argument("--title", default="")
    p_rem.add_argument("--tags", default="")
    p_rem.add_argument("--summary", default="")
    p_rem.add_argument("--body", default="")
    p_rem.add_argument("--category", choices=("model", "blindspot", "focus", "milestone"), default="milestone")
    p_rem.add_argument("--project-after", action="store_true")
    p_rem.add_argument("--allow-placeholders", action="store_true")
    p_rem.add_argument("--hosts", default="auto")
    p_rem.add_argument("--dry-run", action="store_true")
    p_rem.add_argument("--json", action="store_true")

    p_sea = sub.add_parser("search-patterns", help="Search cross-project patterns index without reading full bodies")
    p_sea.add_argument("--query", default="")
    p_sea.add_argument("--tags", default="")
    p_sea.add_argument("--home", type=Path, default=None)
    p_sea.add_argument("--brain", type=Path, default=None)
    p_sea.add_argument("--limit", type=int, default=5)
    p_sea.add_argument("--json", action="store_true")

    p_st = sub.add_parser("status", help="Show canonical brain status and projection drift")
    p_st.add_argument("--home", type=Path, default=None)
    p_st.add_argument("--brain", type=Path, default=None)
    p_st.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)

    if args.command == "detect":
        res = detect_hosts(args.home, args.brain)
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print(f"Brain dir: {res['brain_dir']} (initialized={res['brain_initialized']})")
            print(f"Detected hosts ({len(res['detected_hosts'])}): {', '.join(res['detected_hosts']) or 'none'}")
            for item in res["hosts"]:
                if item["installed"]:
                    if item["global_rule_path"]:
                        target = item["global_rule_path"]
                    elif item["ui_export_only"]:
                        target = "UI-export"
                    else:
                        target = f"read-only pointer ({item.get('host_memory_path') or 'host memory file'})"
                    print(
                        f"  - {item['host']}: {target} "
                        f"(exists={item['global_rule_exists']}, managed={item['has_managed_block']}, "
                        f"mode={item.get('projection_mode', 'managed')})"
                    )
        return 0

    if args.command == "init":
        res = init_brain(
            brain=args.brain,
            home=args.home,
            language=args.lang,
            env=args.env,
            force=args.force,
            dry_run=args.dry_run,
        )
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            _print_result(res)
        return 0 if res.get("ok") else 1

    if args.command == "project":
        res = project_brain(
            brain=args.brain,
            home=args.home,
            hosts=args.hosts,
            workspace=args.workspace,
            workspace_only=args.workspace_only,
            allow_placeholders=args.allow_placeholders,
            dry_run=args.dry_run,
        )
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            _print_result(res)
        return 0 if res.get("ok") else 1

    if args.command == "remember":
        res = remember_entry(
            kind=args.kind,
            brain=args.brain,
            home=args.home,
            entry=args.entry,
            section=args.section,
            pattern_id=args.pattern_id,
            title=args.title,
            tags=args.tags,
            summary=args.summary,
            body=args.body,
            category=args.category,
            project_after=args.project_after,
            allow_placeholders=args.allow_placeholders,
            hosts=args.hosts,
            dry_run=args.dry_run,
        )
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            _print_result(res)
        return 0 if res.get("ok") else 1

    if args.command == "search-patterns":
        res = search_patterns(query=args.query, tags=args.tags, brain=args.brain, home=args.home, limit=args.limit)
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            matches = res.get("matches", [])
            if not matches:
                print("No matching patterns.")
            for m in matches:
                print(f"- [{m['id']}] {m['title']} ({', '.join(m['tags'])}) -> {m['rel_path']}: {m['summary']}")
        return 0 if res.get("ok") else 1

    if args.command == "status":
        res = brain_status(brain=args.brain, home=args.home)
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print(f"Initialized: {res['initialized']} | Brain: {res['brain_dir']}")
            if res["initialized"]:
                print(
                    f"Schema: v{res['schema_version']} | Profile: {res['profile_lines']}/{res['profile_limit']} lines | "
                    f"Patterns: {res['pattern_count']} | Drift: {res['drift']}"
                )
                if res.get("reference_only_hosts"):
                    print(
                        "  [REFERENCE] "
                        + ", ".join(res["reference_only_hosts"])
                        + ": read-only pointer to profile.md (host memory files are never written)."
                    )
                for r in res.get("drift_reasons", []):
                    print(f"  [DRIFT] {r}")
        return 0

    return 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
