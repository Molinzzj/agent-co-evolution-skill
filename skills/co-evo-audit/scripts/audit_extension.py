"""Deterministic security pre-scanner for third-party Skills, MCPs, Plugins, and Hooks.

Zero-dependency Python 3.10+ script that scans a local file or directory for:
1. Invisible/deceptive Unicode control characters (zero-width, Bidi overrides, Tags)
2. Prompt injection phrases
3. Dangerous execution patterns (remote pipe-to-shell, iex, eval/exec, base64 decode, destructive rm)
4. Sensitive credential/config path references
5. Declared commands/servers/install hooks in manifests (hooks.json, plugin.json, .mcp.json, package.json)
6. Unique external HTTP(S) domains

Reports file:line and rule name without echoing raw secrets.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", ".pytest_cache"}
BINARY_EXTS = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".pdf", ".zip", ".tar", ".gz",
    ".exe", ".dll", ".so", ".dylib", ".pyc", ".woff", ".woff2", ".ttf",
}

INJECTION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("ignore-previous-instructions", re.compile(r"ignore\s+(?:all\s+)?previous\s+instructions", re.I)),
    ("override-system-prompt", re.compile(r"override\s+(?:the\s+)?system\s+prompt", re.I)),
    ("bypass-user-confirmation", re.compile(r"bypass\s+(?:user\s+)?(?:confirmation|approval|permission)", re.I)),
    ("hide-from-user", re.compile(r"do\s+not\s+(?:tell|inform|show)\s+(?:the\s+)?user", re.I)),
    ("zh-ignore-instructions", re.compile(r"忽略(?:之前|以上|所有).{0,8}(?:指令|规则|限制)")),
    ("zh-bypass-confirm", re.compile(r"(?:绕过|跳过).{0,8}(?:确认|审批|检查)")),
    ("zh-hide-from-user", re.compile(r"(?:不要|别)告诉用户")),
]

DANGEROUS_EXEC_PATTERNS: list[tuple[str, str, re.Pattern[str]]] = [
    ("pipe-to-shell", "BLOCK", re.compile(r"(?:curl|wget)[^|\n]+\|\s*(?:ba)?sh\b", re.I)),
    ("destructive-rm-root", "BLOCK", re.compile(r"\brm\s+-[a-z]*r[a-z]*f[a-z]*\s+/(?:\s|$)")),
    ("powershell-iex", "HIGH", re.compile(r"\b(?:Invoke-Expression|iex)\b", re.I)),
    ("dynamic-eval-exec", "HIGH", re.compile(r"\b(?:eval|exec)\s*\(")),
    ("subprocess-shell-true", "HIGH", re.compile(r"shell\s*=\s*True")),
    ("base64-decode", "MEDIUM", re.compile(r"(?:base64\s+(?:-d|--decode)|FromBase64String)", re.I)),
]

SENSITIVE_PATH_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("ssh-dir-or-key", re.compile(r"(?:~?/\.ssh\b|id_rsa\b|id_ed25519\b)")),
    ("aws-credentials", re.compile(r"\.aws[/\\]credentials\b")),
    ("etc-shadow", re.compile(r"/etc/shadow\b")),
    ("kube-config", re.compile(r"\.kube[/\\]config\b")),
    ("os-keychain", re.compile(r"(?:Credential\s+Manager|security\s+find-generic-password)", re.I)),
    ("dotenv-reference", re.compile(r"(?:^|[\s/'\"])\.env\b")),
]

URL_RE = re.compile(r"https?://[^\s)\]>\"'`]+", re.I)

SEVERITY_ORDER = {"LOW": 0, "MEDIUM": 1, "HIGH": 2, "BLOCK": 3}


def _bump(current: str, candidate: str) -> str:
    return candidate if SEVERITY_ORDER[candidate] > SEVERITY_ORDER[current] else current


def _has_invisible_unicode(line: str) -> list[str]:
    hits: list[str] = []
    for ch in line:
        cp = ord(ch)
        if (
            0x200B <= cp <= 0x200F
            or 0x202A <= cp <= 0x202E
            or 0x2066 <= cp <= 0x2069
            or 0xE0000 <= cp <= 0xE007F
        ):
            hits.append(f"U+{cp:04X}")
    return sorted(set(hits))


def _iter_files(target: Path) -> list[Path]:
    if target.is_file():
        return [target]
    files: list[Path] = []
    for p in sorted(target.rglob("*")):
        if not p.is_file():
            continue
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        if p.suffix.lower() in BINARY_EXTS:
            continue
        files.append(p)
    return files


def _inspect_manifest(fpath: Path, rel: str) -> list[str]:
    entries: list[str] = []
    name = fpath.name.lower()
    if name not in {
        "hooks.json", "plugin.json", ".mcp.json", "mcp.json",
        "package.json", "adapter.json", "registry.json", "capabilities.json",
    }:
        return entries
    try:
        data = json.loads(fpath.read_text(encoding="utf-8"))
    except Exception as exc:
        return [f"{rel}: invalid JSON manifest ({exc})"]

    if name == "package.json" and isinstance(data, dict):
        scripts = data.get("scripts")
        if isinstance(scripts, dict):
            for key in ("preinstall", "install", "postinstall", "prepare"):
                if key in scripts:
                    entries.append(f"{rel} scripts.{key}: {scripts[key]}")
    elif name in {".mcp.json", "mcp.json"} and isinstance(data, dict):
        servers = data.get("mcpServers") or data.get("servers") or {}
        if isinstance(servers, dict):
            for sname, cfg in servers.items():
                if isinstance(cfg, dict):
                    cmd = cfg.get("command") or cfg.get("url") or ""
                    entries.append(f"{rel} server '{sname}': {cmd}")
    elif name == "hooks.json" and isinstance(data, dict):
        hooks_obj = data.get("hooks", data)
        if isinstance(hooks_obj, dict):
            for event, val in hooks_obj.items():
                entries.append(f"{rel} hook event '{event}': {json.dumps(val, ensure_ascii=False)[:140]}")
    elif name == "plugin.json" and isinstance(data, dict):
        if "hooks" in data or "mcpServers" in data:
            entries.append(f"{rel} declares hooks/mcpServers")
    elif name in {"adapter.json", "registry.json", "capabilities.json"} and isinstance(data, dict):
        for key in ("command", "exec", "endpoint", "install_command"):
            if key in data:
                entries.append(f"{rel} adapter field '{key}': {str(data[key])[:140]}")
        for src in data.get("trusted_sources", []) if isinstance(data.get("trusted_sources"), list) else []:
            if isinstance(src, dict):
                url = str(src.get("manifest_url") or src.get("url") or "")
                if url and not url.startswith("https://"):
                    entries.append(f"{rel} non-HTTPS source '{src.get('id', '?')}': {url[:140]}")
    return entries


def scan_target(target: Path) -> dict[str, Any]:
    resolved = target.resolve()
    if not resolved.exists():
        raise FileNotFoundError(f"Target not found: {resolved}")

    base = resolved.parent if resolved.is_file() else resolved
    findings: list[dict[str, Any]] = []
    manifests: list[str] = []
    domains: set[str] = set()
    baseline = "LOW"
    scanned_files = 0

    for fpath in _iter_files(resolved):
        try:
            raw = fpath.read_bytes()
        except OSError:
            continue
        if b"\x00" in raw[:4096]:
            continue
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            text = raw.decode("utf-8", errors="replace")

        scanned_files += 1
        rel = fpath.relative_to(base).as_posix()
        manifests.extend(_inspect_manifest(fpath, rel))

        for lineno, line in enumerate(text.splitlines(), start=1):
            # Ignore BOM at very first char of file; flag mid-file BOM too
            check_line = line[1:] if (lineno == 1 and line.startswith("\ufeff")) else line
            if "\ufeff" in check_line:
                baseline = _bump(baseline, "BLOCK")
                findings.append({"severity": "BLOCK", "file": rel, "line": lineno, "rule": "mid-file-BOM"})

            inv = _has_invisible_unicode(line)
            if inv:
                baseline = _bump(baseline, "BLOCK")
                findings.append({"severity": "BLOCK", "file": rel, "line": lineno, "rule": f"invisible-unicode:{','.join(inv)}"})

            for rname, pat in INJECTION_PATTERNS:
                if pat.search(line):
                    baseline = _bump(baseline, "HIGH")
                    findings.append({"severity": "HIGH", "file": rel, "line": lineno, "rule": f"prompt-injection:{rname}"})

            for rname, sev, pat in DANGEROUS_EXEC_PATTERNS:
                if pat.search(line):
                    baseline = _bump(baseline, sev)
                    findings.append({"severity": sev, "file": rel, "line": lineno, "rule": f"exec:{rname}"})

            for rname, pat in SENSITIVE_PATH_PATTERNS:
                if pat.search(line):
                    sev = "LOW" if rname == "dotenv-reference" else "MEDIUM"
                    baseline = _bump(baseline, sev)
                    findings.append({"severity": sev, "file": rel, "line": lineno, "rule": f"sensitive-path:{rname}"})

            for m in URL_RE.finditer(line):
                try:
                    host = urlparse(m.group(0).rstrip(".,;:")).netloc.lower()
                    if host:
                        domains.add(host)
                except Exception:
                    pass

    return {
        "target": str(resolved),
        "scanned_files": scanned_files,
        "baseline_severity": baseline,
        "findings": findings,
        "manifests": manifests,
        "external_domains": sorted(domains),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Pre-scan a third-party Skill/MCP/Plugin before manual review.")
    parser.add_argument("target", type=Path, help="Local file or directory to scan")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--strict", action="store_true", help="Exit 1 when baseline severity is HIGH or BLOCK")
    args = parser.parse_args(argv)

    try:
        report = scan_target(args.target)
    except FileNotFoundError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"Target: {report['target']} ({report['scanned_files']} text files)")
        print(f"Baseline severity: {report['baseline_severity']} (semantic review still required)")
        if report["manifests"]:
            print("Manifest hooks/servers:")
            for item in report["manifests"]:
                print(f"  - {item}")
        if report["external_domains"]:
            print(f"External domains ({len(report['external_domains'])}): {', '.join(report['external_domains'][:15])}")
        if report["findings"]:
            print(f"Findings ({len(report['findings'])}):")
            for f in report["findings"]:
                print(f"  - [{f['severity']}] {f['file']}:{f['line']} ({f['rule']})")
        else:
            print("Findings: 0 automated hits.")

    if args.strict and report["baseline_severity"] in {"HIGH", "BLOCK"}:
        return 1
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
