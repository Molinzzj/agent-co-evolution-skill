"""跨 Agent 通用记忆白名单同步、脱敏扫描与换机还原模板脚本（零外部依赖）。"""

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

# 扫描时跳过的目录与纯二进制扩展名
SKIP_DIRS = {".git", "__pycache__", "node_modules"}
BINARY_EXTS = {
    ".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".ico",
    ".pyc", ".pyo", ".exe", ".dll", ".so", ".zip", ".tar", ".gz",
}

# 通用凭据与内网 IP 检测规则（输出仅报规则名与行号，绝不回显敏感原文）
SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("github-token", re.compile(r"\b(?:gho|ghp|ghu|ghs|ghr)_[A-Za-z0-9]{10,}\b")),
    ("github-pat", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{10,}\b")),
    ("api-key-sk", re.compile(r"\bsk-[A-Za-z0-9]{20,}\b")),
    ("google-api-key", re.compile(r"\bAIza[0-9A-Za-z_-]{20,}\b")),
    ("aws-access-key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("private-key-header", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("private-ipv4-192", re.compile(r"\b192\.168\.\d{1,3}\.\d{1,3}\b")),
    ("private-ipv4-10", re.compile(r"\b10\.\d{1,3}\.\d{1,3}\.\d{1,3}\b")),
    ("tailscale-cgnat-ip", re.compile(r"\b100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3}\b")),
]

PASSWORD_QUOTED_RE = re.compile(
    r"""(?i)\b(?:password|passwd|api_key|apikey|secret_key|access_token)\s*[:=]\s*["']([^"'\r\n<>{}$]{6,})["']"""
)
PASSWORD_UNQUOTED_RE = re.compile(
    r"""(?i)\b(?:password|passwd|api_key|apikey|secret_key|access_token)\s*[:=]\s*([A-Za-z0-9._+@!#%^&*-]{6,})(?:\s|$)"""
)
SAFE_PLACEHOLDERS = {
    "<redacted>", "redacted", "example", "placeholder", "changeme",
    "your_password", "******", "undefined", "nullable", "optional",
}

SAMPLE_CONFIG: dict[str, Any] = {
    "mirror_dir": "global",
    "denylist_file": ".sync-denylist.local",
    "files": [
        {"source": "~/.gemini/GEMINI.md", "mirror": "GEMINI.md"},
        {"source": "~/.gemini/config/hooks.json", "mirror": "hooks.json"},
    ],
    "dirs": [
        {"source": "~/.gemini/config/rules", "mirror": "rules"},
        {"source": "~/.gemini/config/skills", "mirror": "skills"},
    ],
}

SAMPLE_DENYLIST = """# 本地专属敏感词黑名单（请确保已加入 .gitignore，绝不提交至 Git）
# 每行一个拦截关键词（大小写不敏感），命中即阻断同步与提交：
# your-personal-domain.example
# confidential-project-codename
"""


def expand_path(raw: str, base: Path | None = None) -> Path:
    """展开 ~ 与环境变量，若为相对路径则相对 base 解析。"""
    expanded = os.path.expandvars(os.path.expanduser(raw.strip()))
    p = Path(expanded)
    if not p.is_absolute() and base is not None:
        return (base / p).resolve()
    return p.resolve()


def load_config(config_path: Path) -> tuple[Path, dict[str, Any]]:
    """读取同步白名单 JSON 配置，并返回 (仓库根目录, 配置字典)。"""
    cfg = json.loads(config_path.read_text(encoding="utf-8"))
    repo_root = (
        expand_path(cfg["repo_root"], config_path.parent)
        if cfg.get("repo_root")
        else config_path.parent.resolve()
    )
    return repo_root, cfg


def load_local_denylist(denylist_path: Path) -> list[tuple[int, str]]:
    """读取本地被忽略的敏感词黑名单（行号 + 小写关键词）。"""
    if not denylist_path.exists():
        return []
    entries: list[tuple[int, str]] = []
    for idx, raw in enumerate(denylist_path.read_text(encoding="utf-8").splitlines(), start=1):
        term = raw.strip()
        if not term or term.startswith("#"):
            continue
        entries.append((idx, term.lower()))
    return entries


def copy_file_if_changed(
    src: Path, dst: Path, backup_existing: bool = False, dry_run: bool = False
) -> str:
    """按需复制单文件；目标存在且内容不同时可选生成 .bak 备份。"""
    if dst.exists() and filecmp.cmp(src, dst, shallow=False):
        return "unchanged"
    if dry_run:
        return "would-update" if dst.exists() else "would-create"
    dst.parent.mkdir(parents=True, exist_ok=True)
    if backup_existing and dst.exists():
        shutil.copy2(dst, dst.with_name(dst.name + ".bak"))
    shutil.copy2(src, dst)
    return "updated" if dst.exists() else "created"


def sync_tree(
    src_dir: Path,
    dst_dir: Path,
    clean: bool = False,
    backup_existing: bool = False,
    dry_run: bool = False,
) -> tuple[int, int]:
    """递归镜像同步目录（自动跳过 .git / __pycache__ / node_modules）。"""
    changed = 0
    cleaned = 0
    if not src_dir.exists():
        return changed, cleaned

    expected_rel: set[Path] = set()
    for src_file in src_dir.rglob("*"):
        if not src_file.is_file() or any(part in SKIP_DIRS for part in src_file.parts):
            continue
        rel = src_file.relative_to(src_dir)
        expected_rel.add(rel)
        res = copy_file_if_changed(
            src_file, dst_dir / rel, backup_existing=backup_existing, dry_run=dry_run
        )
        if res != "unchanged":
            changed += 1
            if dry_run:
                print(f"[DRY-RUN] {res}: {dst_dir / rel}")

    if clean and dst_dir.exists():
        for dst_file in list(dst_dir.rglob("*")):
            if dst_file.is_file() and dst_file.relative_to(dst_dir) not in expected_rel:
                cleaned += 1
                if dry_run:
                    print(f"[DRY-RUN] would-remove: {dst_file}")
                else:
                    dst_file.unlink()
    return changed, cleaned


def cmd_init_config(target_dir: Path, force: bool = False) -> int:
    """生成示例 sync_config.json 与 .sync-denylist.local 模板。"""
    target_dir.mkdir(parents=True, exist_ok=True)
    cfg_file = target_dir / "sync_config.json"
    deny_file = target_dir / ".sync-denylist.local"

    if cfg_file.exists() and not force:
        print(f"[SKIP] 已存在配置：{cfg_file}（如需覆盖请加 --force）")
    else:
        cfg_file.write_text(
            json.dumps(SAMPLE_CONFIG, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        print(f"[INIT] 已生成白名单配置模板：{cfg_file}")

    if not deny_file.exists() or force:
        deny_file.write_text(SAMPLE_DENYLIST, encoding="utf-8")
        print(f"[INIT] 已生成本地黑名单模板：{deny_file}（请勿提交至 Git）")
    return 0


def cmd_scan(repo_root: Path, denylist_name: str = ".sync-denylist.local") -> int:
    """对仓库文本文件执行通用凭据、内网 IP 与本地黑名单扫描。"""
    denylist_path = expand_path(denylist_name, repo_root)
    denylist = load_local_denylist(denylist_path)
    skip_names = {denylist_path.name, "sync_config.local.json"}

    findings: list[str] = []
    scanned_files = 0

    for root, dirs, files in os.walk(repo_root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for fname in files:
            if fname in skip_names:
                continue
            fpath = Path(root) / fname
            if fpath.suffix.lower() in BINARY_EXTS:
                continue
            try:
                content = fpath.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue

            scanned_files += 1
            rel = fpath.relative_to(repo_root)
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

    if findings:
        print(
            f"[SCAN] FAILED：扫描 {scanned_files} 个文件，命中 {len(findings)} 处疑似敏感信息：",
            file=sys.stderr,
        )
        for item in findings:
            print(f"  - {item}", file=sys.stderr)
        return 1

    print(
        f"[SCAN] PASSED：已扫描 {scanned_files} 个文件，零敏感信息命中（本地黑名单规则 {len(denylist)} 条）。"
    )
    return 0


def cmd_sync(config_path: Path, clean: bool = False) -> int:
    """执行白名单同步并自动运行脱敏安全扫描。"""
    repo_root, cfg = load_config(config_path)
    mirror_root = expand_path(cfg.get("mirror_dir", "global"), repo_root)
    total_changed = 0
    total_cleaned = 0

    for entry in cfg.get("files", []):
        src = expand_path(entry["source"])
        dst = mirror_root / entry["mirror"]
        if src.exists() and copy_file_if_changed(src, dst) != "unchanged":
            total_changed += 1

    for entry in cfg.get("dirs", []):
        src_dir = expand_path(entry["source"])
        dst_dir = mirror_root / entry["mirror"]
        c, cl = sync_tree(src_dir, dst_dir, clean=clean)
        total_changed += c
        total_cleaned += cl

    print(f"[SYNC] 白名单同步完成：更新/新增 {total_changed} 项，清理 {total_cleaned} 项。")

    scan_code = cmd_scan(repo_root, cfg.get("denylist_file", ".sync-denylist.local"))
    if scan_code != 0:
        print("[SYNC] 安全扫描未通过，请先脱敏后再提交或推送！", file=sys.stderr)
        return scan_code

    if (repo_root / ".git").exists():
        print("\n=== git status --short ===")
        subprocess.run(["git", "-C", str(repo_root), "status", "--short"], check=False)
    return 0


def cmd_restore(config_path: Path, dry_run: bool = False) -> int:
    """将镜像目录资产安全还原到目标机器，覆盖前自动保留 .bak 备份。"""
    repo_root, cfg = load_config(config_path)
    mirror_root = expand_path(cfg.get("mirror_dir", "global"), repo_root)
    if not mirror_root.exists():
        print(f"[RESTORE] 未找到镜像目录：{mirror_root}", file=sys.stderr)
        return 1

    changed = 0
    for entry in cfg.get("files", []):
        src = mirror_root / entry["mirror"]
        dst = expand_path(entry["source"])
        if src.exists():
            res = copy_file_if_changed(src, dst, backup_existing=True, dry_run=dry_run)
            if res != "unchanged":
                changed += 1
                if dry_run:
                    print(f"[DRY-RUN] {res}: {dst}")

    for entry in cfg.get("dirs", []):
        src_dir = mirror_root / entry["mirror"]
        dst_dir = expand_path(entry["source"])
        c, _ = sync_tree(src_dir, dst_dir, backup_existing=True, dry_run=dry_run)
        changed += c

    label = "DRY-RUN 预览" if dry_run else "还原完成"
    print(f"[RESTORE] {label}：共涉及 {changed} 个文件。")
    return 0


def main() -> int:
    """命令行入口：分发 init-config / sync / scan / restore。"""
    parser = argparse.ArgumentParser(description="通用 Agent 记忆白名单脱敏同步工具")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init-config", help="在指定目录生成 sync_config.json 与本地黑名单模板")
    p_init.add_argument("--dir", default=".", help="目标仓库根目录")
    p_init.add_argument("--force", action="store_true", help="覆盖已存在配置文件")

    p_sync = sub.add_parser("sync", help="按白名单同步配置到镜像目录并自动运行安全扫描")
    p_sync.add_argument("--config", default="sync_config.json", help="白名单配置文件路径")
    p_sync.add_argument("--clean", action="store_true", help="清理镜像中已失效的过期文件")

    p_scan = sub.add_parser("scan", help="独立扫描仓库内所有文本文件是否存在敏感信息")
    p_scan.add_argument("--root", default=".", help="待扫描仓库根目录")
    p_scan.add_argument("--denylist", default=".sync-denylist.local", help="本地黑名单路径")

    p_restore = sub.add_parser("restore", help="将镜像配置还原到当前环境（自动保留 .bak 备份）")
    p_restore.add_argument("--config", default="sync_config.json", help="白名单配置文件路径")
    p_restore.add_argument("--dry-run", action="store_true", help="仅预览拟还原清单，不写入磁盘")

    args = parser.parse_args()
    if args.command == "init-config":
        return cmd_init_config(Path(args.dir).resolve(), force=args.force)
    if args.command == "sync":
        return cmd_sync(Path(args.config).resolve(), clean=args.clean)
    if args.command == "scan":
        return cmd_scan(Path(args.root).resolve(), denylist_name=args.denylist)
    if args.command == "restore":
        return cmd_restore(Path(args.config).resolve(), dry_run=args.dry_run)
    return 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
