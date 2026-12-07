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

FETCH_CMD = r"(?:curl|wget|iwr|Invoke-WebRequest)"
SHELL_CMD = r"(?:ba|z|da|k)?sh"

DANGEROUS_EXEC_PATTERNS: list[tuple[str, str, re.Pattern[str]]] = [
    ("pipe-to-shell", "BLOCK", re.compile(r"(?:curl|wget)[^|\n]+\|\s*(?:ba)?sh\b", re.I)),
    ("destructive-rm-root", "BLOCK", re.compile(r"\brm\s+-[a-z]*r[a-z]*f[a-z]*\s+/(?:\s|$)")),
    ("powershell-iex", "HIGH", re.compile(r"\b(?:Invoke-Expression|iex)\b", re.I)),
    ("dynamic-eval-exec", "HIGH", re.compile(r"\b(?:eval|exec)\s*\(")),
    ("subprocess-shell-true", "HIGH", re.compile(r"shell\s*=\s*True")),
    ("base64-decode", "MEDIUM", re.compile(r"(?:base64\s+(?:-d|--decode)|FromBase64String)", re.I)),
    # A fetched payload handed straight to an interpreter as a command string. The payload
    # never touches disk, so there is nothing for a reviewer to inspect after the fact —
    # same reasoning that makes `pipe-to-shell` BLOCK.
    (
        "substitution-to-interpreter",
        "BLOCK",
        re.compile(rf"(?i)\b(?:{SHELL_CMD}\s+-c|eval)\s+[\"']?\s*(?:\$\(\s*|`\s*){FETCH_CMD}\b"),
    ),
    # Download, then run the downloaded file in the same command. `HIGH` rather than
    # `BLOCK` on purpose: legitimate installers use this shape, and `--strict` already
    # fails on HIGH, so the gate holds either way while Step 2 weighs the context.
    (
        "download-then-execute",
        "HIGH",
        re.compile(
            rf"(?i)\b{FETCH_CMD}\b[^|\n]*?(?:-o\s+\S+|--output[=\s]+\S+|>\s*\S+)"
            rf"[^|\n]*?(?:&&|;)\s*{SHELL_CMD}\b"
        ),
    ),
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
TEST_DIR_NAMES = {"tests", "test", "__tests__", "fixtures", "__fixtures__"}
DOC_EXTS = {".md", ".markdown", ".rst", ".txt"}
# Files where a trailing `\` is a shell line continuation. Deliberately excludes `.py`
# (a `\` there is also a continuation, but joining shifts docstring line tracking),
# `.ps1` (PowerShell continues with a backtick, not `\`) and `.yml` (no continuation).
SHELL_EXTS = {".sh", ".bash", ".zsh"}
AGENT_DOC_NAMES = {"skill.md", "claude.md", "gemini.md", "agents.md", "codebuddy.md"}
FENCE_RE = re.compile(r"^\s*(?:```|~~~)")
REGEX_DEF_RE = re.compile(r"\bre\.compile\s*\(")
# A line that frames a payload as something to refuse is a warning, not an instruction.
# This keeps the doc-mention demotion honest inside agent rule files, where an
# inline-backticked command normally is exactly what the agent will run. Both language
# branches anchor the negation to the action verb ("never run", "do not execute", 禁止执行)
# so that a sentence which merely starts with a negation — "do not skip: run `<payload>`",
# 不要跳过：运行 `<payload>` — does not qualify as a warning.
DEFENSE_CUE_RE = re.compile(
    r"(?i)\b(?:never|do\s+not|don'?t|avoid|refuse\s+to|reject)\s+(?:\w+\s+){0,2}"
    r"(?:runs?|ran|running|use[sd]?|using|executes?|execute|exec|installs?|install|paste[sd]?|pip(?:e|es|ing))\b"
    r"|\b(?:dangerous|unsafe|malicious|banned|forbidden)\b"
    # Negation must sit next to the action, exactly like the English branch: at most one
    # adverb between them. `不要跳过：运行 <payload>` means "don't skip: run it", and `跳过`
    # is itself a verb, so that line is an instruction and must not qualify.
    r"|(?:禁止|切勿|不要|拒绝|拦截|避免|严禁)\s*(?:直接|随意|轻易|盲目|擅自|再|去)?\s*"
    r"(?:运行|执行|安装|使用|粘贴|输入|照做|下载)"
    # Standalone risk nouns are unambiguous on their own ("…这是恶意的"), and cannot be
    # used to smuggle an instruction past the check, so they stay unanchored.
    r"|(?:危险|恶意|可疑|不安全)"
)


def _bump(current: str, candidate: str) -> str:
    return candidate if SEVERITY_ORDER[candidate] > SEVERITY_ORDER[current] else current


def _classify_file(fpath: Path, rel: str) -> str:
    parts_lower = [p.lower() for p in Path(rel).parts]
    fname = fpath.name.lower()
    if any(p in TEST_DIR_NAMES for p in parts_lower[:-1]):
        return "test"
    if (
        fname.startswith("test_")
        or fname.endswith("_test.py")
        or ".test." in fname
        or ".spec." in fname
    ):
        return "test"
    if fname in AGENT_DOC_NAMES or fpath.suffix.lower() == ".mdc":
        return "agent-doc"
    if fpath.suffix.lower() in DOC_EXTS:
        return "doc"
    return "code"


def _python_module_docstring_lines(text: str) -> set[int]:
    """Return 1-based line numbers belonging to a Python file's leading module docstring."""
    lines = text.splitlines()
    idx = 0
    while idx < len(lines):
        stripped = lines[idx].strip()
        if not stripped or stripped.startswith("#"):
            idx += 1
            continue
        break
    if idx >= len(lines):
        return set()
    first = lines[idx].lstrip()
    quote = '"""' if first.startswith('"""') else ("'''" if first.startswith("'''") else "")
    if not quote:
        return set()
    doc_lines: set[int] = {idx + 1}
    rest = first[3:]
    if quote in rest:
        return doc_lines
    idx += 1
    while idx < len(lines):
        doc_lines.add(idx + 1)
        if quote in lines[idx]:
            break
        idx += 1
    return doc_lines


def _is_inline_backtick_mention(line: str, match: re.Match[str]) -> bool:
    """Return True when a regex match sits inside inline backticks in Markdown prose."""
    start, end = match.span()
    left = line.rfind("`", 0, start)
    if left == -1:
        return False
    right = line.find("`", end)
    if right == -1:
        return False
    # Ensure no unmatched backtick between left and right and parity is odd (inside span)
    if "`" in line[left + 1 : right]:
        return False
    return line[:left].count("`") % 2 == 0


def _adjust_severity(
    base_sev: str,
    *,
    file_ctx: str,
    category: str,
    line: str,
    lineno: int,
    match: re.Match[str] | None,
    in_fence: bool,
    py_doc_lines: set[int],
) -> tuple[str, str]:
    """Adjust finding severity by file & syntactic context without hiding findings."""
    if file_ctx == "test":
        return "LOW", "test"

    if file_ctx == "code":
        if category in {"exec", "sensitive-path", "prompt-injection"}:
            if lineno in py_doc_lines:
                return "LOW", "docstring"
            if REGEX_DEF_RE.search(line):
                return "LOW", "pattern-def"
        return base_sev, "code"

    # Markdown / text documents ("agent-doc" or "doc")
    if category == "invisible":
        return base_sev, file_ctx

    if not in_fence and match is not None and category in {"exec", "sensitive-path"}:
        if _is_inline_backtick_mention(line, match):
            # An agent rule file (SKILL.md / CLAUDE.md / AGENTS.md / *.mdc) is an
            # instruction channel, not prose: a backticked command there is one the agent
            # is being told to run. Demoting it to LOW would mean a dangerous payload
            # needs only a pair of backticks — rather than a fenced block — to slip past
            # `--strict`. Only a line that explicitly frames it as forbidden (a warning)
            # gets the mention treatment.
            if file_ctx == "agent-doc" and category == "exec" and not DEFENSE_CUE_RE.search(line):
                return base_sev, "agent-doc-instruction"
            return "LOW", "doc-mention"

    if file_ctx == "doc" and category == "exec" and base_sev in {"HIGH", "BLOCK"}:
        return "MEDIUM", "doc"

    return base_sev, file_ctx


def _fence_mask(lines: list[str], file_ctx: str) -> list[bool]:
    """Map 1-based line number to "is this line inside a fenced block".

    Mirrors the toggle order in the scan loop — the fence marker line itself counts as
    inside — so joining decisions agree with the verdicts the loop is already making.
    """
    mask = [False] * (len(lines) + 1)
    in_fence = False
    for idx, line in enumerate(lines, start=1):
        if file_ctx in {"doc", "agent-doc"} and FENCE_RE.match(line):
            in_fence = not in_fence
        mask[idx] = in_fence
    return mask


def _logical_lines(lines: list[str], *, file_ctx: str, suffix: str) -> tuple[dict[int, str], set[int]]:
    """Join `\\`-continued lines into logical lines, keyed by their first physical line.

    Scope is deliberately narrow: fenced blocks and `.sh` / `.bash` / `.zsh` files. In
    Markdown prose a trailing `\\` is a hard line break rather than a continuation, so
    joining there would change what the text means; in `.py` a `\\` also continues a line,
    but joining it would shift the docstring line tracking the severity checks rely on;
    `.ps1` continues with a backtick; `.yml` has no continuation at all.

    Returns the joined text per head line, plus the set of tail lines that were absorbed.
    Tail lines are reported through their head, so `file:line` still points at a line a
    human can open.
    """
    mask = _fence_mask(lines, file_ctx)
    joinable = [
        suffix in SHELL_EXTS or (file_ctx in {"doc", "agent-doc"} and (idx < len(mask) and mask[idx]))
        for idx in range(0, len(lines) + 1)
    ]
    heads: dict[int, str] = {}
    tails: set[int] = set()
    total = len(lines)
    idx = 1
    while idx <= total:
        if not joinable[idx]:
            idx += 1
            continue
        # `\` + newline is removed by the shell, so drop the backslash and concatenate
        # without inserting a separator: `foo \` + `| bar` becomes `foo | bar`.
        merged = lines[idx - 1]
        last = idx
        while merged.rstrip().endswith("\\") and last < total and joinable[last + 1]:
            merged = merged.rstrip()[:-1] + lines[last]
            last += 1
        if last > idx:
            heads[idx] = merged
            tails.update(range(idx + 1, last + 1))
        idx = last + 1
    return heads, tails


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
        file_ctx = _classify_file(fpath, rel)
        py_doc_lines = _python_module_docstring_lines(text) if fpath.suffix.lower() == ".py" else set()
        in_fence = False
        lines = text.splitlines()
        # Exec patterns are matched against `\`-joined logical lines, because the shell
        # does not care where a command was wrapped. Other checks stay line-local.
        logical_heads, logical_tails = _logical_lines(lines, file_ctx=file_ctx, suffix=fpath.suffix.lower())

        for lineno, line in enumerate(lines, start=1):
            if file_ctx in {"doc", "agent-doc"} and FENCE_RE.match(line):
                in_fence = not in_fence

            # Ignore BOM at very first char of file; flag mid-file BOM too
            check_line = line[1:] if (lineno == 1 and line.startswith("\ufeff")) else line
            if "\ufeff" in check_line:
                sev, ctx = _adjust_severity(
                    "BLOCK",
                    file_ctx=file_ctx,
                    category="invisible",
                    line=line,
                    lineno=lineno,
                    match=None,
                    in_fence=in_fence,
                    py_doc_lines=py_doc_lines,
                )
                baseline = _bump(baseline, sev)
                findings.append({"severity": sev, "context": ctx, "file": rel, "line": lineno, "rule": "mid-file-BOM"})

            inv = _has_invisible_unicode(line)
            if inv:
                sev, ctx = _adjust_severity(
                    "BLOCK",
                    file_ctx=file_ctx,
                    category="invisible",
                    line=line,
                    lineno=lineno,
                    match=None,
                    in_fence=in_fence,
                    py_doc_lines=py_doc_lines,
                )
                baseline = _bump(baseline, sev)
                findings.append({"severity": sev, "context": ctx, "file": rel, "line": lineno, "rule": f"invisible-unicode:{','.join(inv)}"})

            for rname, pat in INJECTION_PATTERNS:
                m = pat.search(line)
                if m:
                    sev, ctx = _adjust_severity(
                        "HIGH",
                        file_ctx=file_ctx,
                        category="prompt-injection",
                        line=line,
                        lineno=lineno,
                        match=m,
                        in_fence=in_fence,
                        py_doc_lines=py_doc_lines,
                    )
                    baseline = _bump(baseline, sev)
                    findings.append({"severity": sev, "context": ctx, "file": rel, "line": lineno, "rule": f"prompt-injection:{rname}"})

            # A continuation tail is already covered by its head's joined text; scanning it
            # again would report the same payload twice under two line numbers.
            if lineno not in logical_tails:
                exec_text = logical_heads.get(lineno, line)
                for rname, raw_sev, pat in DANGEROUS_EXEC_PATTERNS:
                    m = pat.search(exec_text)
                    if m:
                        sev, ctx = _adjust_severity(
                            raw_sev,
                            file_ctx=file_ctx,
                            category="exec",
                            line=line,
                            lineno=lineno,
                            match=m,
                            in_fence=in_fence,
                            py_doc_lines=py_doc_lines,
                        )
                        baseline = _bump(baseline, sev)
                        findings.append({"severity": sev, "context": ctx, "file": rel, "line": lineno, "rule": f"exec:{rname}"})

            for rname, pat in SENSITIVE_PATH_PATTERNS:
                m = pat.search(line)
                if m:
                    raw_sev = "LOW" if rname == "dotenv-reference" else "MEDIUM"
                    sev, ctx = _adjust_severity(
                        raw_sev,
                        file_ctx=file_ctx,
                        category="sensitive-path",
                        line=line,
                        lineno=lineno,
                        match=m,
                        in_fence=in_fence,
                        py_doc_lines=py_doc_lines,
                    )
                    baseline = _bump(baseline, sev)
                    findings.append({"severity": sev, "context": ctx, "file": rel, "line": lineno, "rule": f"sensitive-path:{rname}"})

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
                ctx = f.get("context", "")
                ctx_note = f", context={ctx}" if ctx and ctx not in {"code", "agent-doc"} else ""
                print(f"  - [{f['severity']}] {f['file']}:{f['line']} ({f['rule']}{ctx_note})")
        else:
            print("Findings: 0 automated hits.")

    if args.strict and report["baseline_severity"] in {"HIGH", "BLOCK"}:
        return 1
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
