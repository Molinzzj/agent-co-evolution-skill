"""Deterministic project skeleton generator for co-evo-init.

Zero-dependency Python 3.10+ script that scaffolds standard-engineering or
remote-ops-kb project files, substitutes host-specific paths, merges
.gitignore safely, and optionally appends a sanitized row to projects-index.md.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

TEMPLATES_ROOT = Path(__file__).resolve().parent.parent / "assets" / "templates"

HOST_MAP: dict[str, tuple[str, str]] = {
    "antigravity": ("GEMINI.md", ".agents/skills"),
    "claude": ("CLAUDE.md", ".claude/skills"),
    "codex": ("AGENTS.md", ".agents/skills"),
    "cursor": ("AGENTS.md", ".cursor/skills"),
    "gemini": ("GEMINI.md", ".gemini/skills"),
    "opencode": ("AGENTS.md", ".opencode/skills"),
    "workbuddy-desktop": ("AGENT_RULES.md", ".workbuddy/skills"),
    "workbuddy-cli": ("CODEBUDDY.md", ".codebuddy/skills"),
    "generic": ("AGENT_RULES.md", ".agents/skills"),
}


def _sanitize_module_name(raw: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9._-]+", "-", raw.strip()).strip("-")
    return cleaned or "core"


def _write_lf(path: Path, text: str, *, dry_run: bool, force: bool, actions: list[str]) -> None:
    existed = path.exists()
    if existed and not force:
        actions.append(f"SKIPPED  {path}")
        return
    tag = "UPDATED" if existed else "CREATED"
    if not dry_run:
        path.parent.mkdir(parents=True, exist_ok=True)
        normalized = text.replace("\r\n", "\n").replace("\r", "\n")
        if not normalized.endswith("\n"):
            normalized += "\n"
        path.write_bytes(normalized.encode("utf-8"))
    actions.append(f"{tag}  {path}")


def _merge_gitignore(target_dir: Path, template_path: Path, *, dry_run: bool, actions: list[str]) -> None:
    if not template_path.is_file():
        return
    tmpl_lines = [line.rstrip("\r\n") for line in template_path.read_text(encoding="utf-8").splitlines()]
    gi_path = target_dir / ".gitignore"
    if gi_path.exists():
        existing_raw = gi_path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
        existing_set = {line.strip() for line in existing_raw.splitlines() if line.strip()}
        missing = [line for line in tmpl_lines if line.strip() and line.strip() not in existing_set]
        if not missing:
            actions.append(f"SKIPPED  {gi_path} (already contains memory entries)")
            return
        sep = "" if (not existing_raw or existing_raw.endswith("\n")) else "\n"
        new_text = existing_raw + sep + "\n# Added by co-evo-init\n" + "\n".join(missing) + "\n"
        tag = "UPDATED"
    else:
        new_text = "\n".join(tmpl_lines) + "\n"
        tag = "CREATED"
    if not dry_run:
        gi_path.parent.mkdir(parents=True, exist_ok=True)
        gi_path.write_bytes(new_text.replace("\r\n", "\n").encode("utf-8"))
    actions.append(f"{tag}  {gi_path}")


def _render_text(text: str, project_name: str, skills_rel: str) -> str:
    return (
        text.replace("<项目名称>", project_name)
        .replace("<运维工作区名称>", project_name)
        .replace("<project-skills-dir>", skills_rel)
    )


def _populate_module_rows(skill_text: str, modules: list[str], placeholder_line: str) -> str:
    if not modules:
        return skill_text
    rows = [
        f"| `{mod}` | `<一句话职责>` | `<待补充>` | [references/{mod}.md](references/{mod}.md) |"
        for mod in modules
    ]
    replacement = "\n".join(rows)
    if placeholder_line in skill_text:
        return skill_text.replace(placeholder_line, replacement)
    return skill_text.rstrip("\n") + "\n" + replacement + "\n"


def _update_projects_index(
    index_path: Path,
    project_name: str,
    stack: str,
    template: str,
    *,
    dry_run: bool,
    actions: list[str],
) -> None:
    if not index_path.is_file():
        actions.append(f"SKIPPED  {index_path} (file not found)")
        return
    raw = index_path.read_text(encoding="utf-8").replace("\r\n", "\n")
    marker = f"| {project_name} |"
    if marker in raw or f"| `{project_name}` |" in raw:
        actions.append(f"SKIPPED  {index_path} (entry for {project_name} exists)")
        return
    row = f"| {project_name} | `<workspace>/{project_name}` | {stack or '`<待补充>`'} | 采用 `{template}` 骨架 | 进行中 |"
    sep = "" if raw.endswith("\n") else "\n"
    updated = raw + sep + row + "\n"
    if not dry_run:
        index_path.write_bytes(updated.encode("utf-8"))
    actions.append(f"UPDATED  {index_path} (appended {project_name})")


def scaffold(args: argparse.Namespace) -> tuple[int, list[str]]:
    target = args.target.resolve()
    project_name = (args.name or target.name).strip() or "my-project"
    template = args.template
    tmpl_dir = TEMPLATES_ROOT / template
    if not tmpl_dir.is_dir():
        return 2, [f"[ERROR] Unknown template directory: {tmpl_dir}"]

    rules_filename, skills_rel = HOST_MAP[args.host]
    modules = [_sanitize_module_name(m) for m in args.modules.split(",") if m.strip()] if args.modules else []
    actions: list[str] = []

    if not args.dry_run:
        target.mkdir(parents=True, exist_ok=True)

    rules_src = tmpl_dir / "AGENT_RULES.md"
    if rules_src.is_file():
        rules_text = _render_text(rules_src.read_text(encoding="utf-8"), project_name, skills_rel)
        _write_lf(target / rules_filename, rules_text, dry_run=args.dry_run, force=args.force, actions=actions)

    if template == "standard-engineering":
        for doc_name in ("spec.md", "decisions.md"):
            src = tmpl_dir / "docs" / doc_name
            if src.is_file():
                txt = _render_text(src.read_text(encoding="utf-8"), project_name, skills_rel)
                _write_lf(target / "docs" / doc_name, txt, dry_run=args.dry_run, force=args.force, actions=actions)

        gi_tmpl = tmpl_dir / "gitignore.template"
        _merge_gitignore(target, gi_tmpl, dry_run=args.dry_run, actions=actions)

        if not args.native_memory:
            pm_dir = target / skills_rel / "project-memory"
            skill_tmpl = tmpl_dir / "skills" / "project-memory" / "SKILL.md.tmpl"
            ref_tmpl = tmpl_dir / "skills" / "project-memory" / "references" / "_template.md"
            if skill_tmpl.is_file():
                s_txt = _render_text(skill_tmpl.read_text(encoding="utf-8"), project_name, skills_rel)
                placeholder = "| `<module>` | `<一句话职责>` | `<src/module 或端口>` | [references/_template.md](references/_template.md) |"
                s_txt = _populate_module_rows(s_txt, modules, placeholder)
                _write_lf(pm_dir / "SKILL.md", s_txt, dry_run=args.dry_run, force=args.force, actions=actions)
            if ref_tmpl.is_file():
                raw_ref = ref_tmpl.read_text(encoding="utf-8")
                _write_lf(pm_dir / "references" / "_template.md", raw_ref, dry_run=args.dry_run, force=args.force, actions=actions)
                for mod in modules:
                    mod_txt = raw_ref.replace("<模块名称>", mod)
                    _write_lf(pm_dir / "references" / f"{mod}.md", mod_txt, dry_run=args.dry_run, force=args.force, actions=actions)

    elif template == "remote-ops-kb":
        ops_dir = target / skills_rel / "ops-guide"
        skill_tmpl = tmpl_dir / "skills" / "ops-guide" / "SKILL.md.tmpl"
        ref_tmpl = tmpl_dir / "skills" / "ops-guide" / "references" / "_template.md"
        if skill_tmpl.is_file():
            s_txt = _render_text(skill_tmpl.read_text(encoding="utf-8"), project_name, skills_rel)
            placeholder = "| `<service-name>` | `<简述职责>` | `<远端目录与端口>` | [references/_template.md](references/_template.md) |"
            if modules:
                rows = [
                    f"| `{mod}` | `<简述职责>` | `<远端目录与端口>` | [references/{mod}.md](references/{mod}.md) |"
                    for mod in modules
                ]
                s_txt = s_txt.replace(placeholder, "\n".join(rows)) if placeholder in s_txt else s_txt
            _write_lf(ops_dir / "SKILL.md", s_txt, dry_run=args.dry_run, force=args.force, actions=actions)
        if ref_tmpl.is_file():
            raw_ref = ref_tmpl.read_text(encoding="utf-8")
            _write_lf(ops_dir / "references" / "_template.md", raw_ref, dry_run=args.dry_run, force=args.force, actions=actions)
            for mod in modules:
                mod_txt = raw_ref.replace("<服务名称>", mod).replace("<service>", mod)
                _write_lf(ops_dir / "references" / f"{mod}.md", mod_txt, dry_run=args.dry_run, force=args.force, actions=actions)

    if args.projects_index is not None:
        _update_projects_index(
            args.projects_index.resolve(),
            project_name,
            args.stack or "",
            template,
            dry_run=args.dry_run,
            actions=actions,
        )

    return 0, actions


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Scaffold a co-evolution project workspace.")
    parser.add_argument("--target", type=Path, required=True, help="Target project directory")
    parser.add_argument("--name", default="", help="Project name (defaults to target folder name)")
    parser.add_argument(
        "--template",
        choices=("standard-engineering", "remote-ops-kb"),
        default="standard-engineering",
        help="Project template type",
    )
    parser.add_argument(
        "--host",
        choices=tuple(HOST_MAP.keys()),
        default="generic",
        help="Target AI coding agent host for rules/skills paths",
    )
    parser.add_argument("--modules", default="", help="Comma-separated initial module/service names")
    parser.add_argument("--native-memory", action="store_true", help="Skip project-memory skill when using host native memory")
    parser.add_argument("--projects-index", type=Path, default=None, help="Optional path to projects-index.md to append a row")
    parser.add_argument("--stack", default="", help="Optional stack summary for projects-index row")
    parser.add_argument("--dry-run", action="store_true", help="Preview actions without writing files")
    parser.add_argument("--force", action="store_true", help="Overwrite existing files")
    args = parser.parse_args(argv)

    code, lines = scaffold(args)
    prefix = "[DRY-RUN] " if args.dry_run else ""
    for line in lines:
        print(f"{prefix}{line}")
    return code


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
