"""Deterministic project brain & workspace scaffolder for co-evo-init (v3.0).

Zero-dependency Python 3.10+ script that:
- Defaults to host-neutral <repo>/.co-evo/ (state.md + modules/*.md + meta.json)
- Supports progressive tiers: --tier light (zero docs clutter) or --tier standard (adds docs/spec.md & docs/decisions.md)
- Auto-projects non-destructive managed pointer blocks across all detected AI hosts (or explicit --hosts / --host)
- Preserves backward compatibility with --native-memory, --legacy-skill-memory, and remote-ops-kb templates.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

TEMPLATES_ROOT = Path(__file__).resolve().parent.parent / "assets" / "templates"

# `None` as the rule file means the host owns that file itself (WorkBuddy Desktop keeps
# its workspace memory there and rewrites it on its own schedule), so the scaffolder
# points at `.co-evo/` instead of writing into it.
HOST_MAP: dict[str, tuple[str | None, str]] = {
    "antigravity": ("GEMINI.md", ".agents/skills"),
    "claude": ("CLAUDE.md", ".claude/skills"),
    "codex": ("AGENTS.md", ".agents/skills"),
    "cursor": (".cursor/rules/co-evo.mdc", ".cursor/skills"),
    "dsh": ("AGENTS.md", ".dsh/skills"),
    "gemini-cli": ("GEMINI.md", ".gemini/skills"),
    "gemini": ("GEMINI.md", ".gemini/skills"),
    "opencode": ("AGENTS.md", ".opencode/skills"),
    "workbuddy-desktop": (None, ".workbuddy/skills"),
    "workbuddy-cli": ("CODEBUDDY.md", ".codebuddy/skills"),
    "generic": ("AGENTS.md", ".agents/skills"),
}

_FALLBACK_VERB_WIDTH = 9


def _act(verb: str, detail: str) -> str:
    """Render one action line through `brain_engine._act`, the suite's single renderer."""
    engine = _load_brain_engine()
    if engine is not None:
        return engine._act(verb, detail)
    return f"{verb}{' ' * max(_FALLBACK_VERB_WIDTH - len(verb), 1)}{detail}"


PROJECT_START = "<!-- co-evo:project:start v3.0 -->"
PROJECT_END = "<!-- co-evo:project:end -->"
PROJECT_START_RE = re.compile(r"<!--\s*co-evo:project:start(?:\s+v[0-9.]+)?\s*-->")


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _load_brain_engine() -> Any | None:
    candidate = Path(__file__).resolve().parents[2] / "co-evo-sync" / "scripts" / "brain_engine.py"
    if not candidate.is_file():
        return None
    try:
        spec = importlib.util.spec_from_file_location("co_evo_brain_engine", candidate)
        if spec is None or spec.loader is None:
            return None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    except Exception:
        return None


def _sanitize_module_name(raw: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9._-]+", "-", raw.strip()).strip("-")
    return cleaned or "core"


def _write_lf(path: Path, text: str, *, dry_run: bool, force: bool, actions: list[str]) -> None:
    existed = path.exists()
    if existed and not force:
        actions.append(_act("SKIPPED", str(path)))
        return
    tag = "UPDATED" if existed else "CREATED"
    if not dry_run:
        path.parent.mkdir(parents=True, exist_ok=True)
        normalized = text.replace("\r\n", "\n").replace("\r", "\n")
        if normalized and not normalized.endswith("\n"):
            normalized += "\n"
        path.write_bytes(normalized.encode("utf-8"))
    actions.append(_act(tag, str(path)))


def _detect_eol(path: Path) -> str:
    if not path.is_file():
        return "\n"
    try:
        raw = path.read_bytes()
    except OSError:
        return "\n"
    crlf = raw.count(b"\r\n")
    lf_only = raw.count(b"\n") - crlf
    return "\r\n" if (crlf > 0 and crlf >= lf_only) else "\n"


def _upsert_project_block(path: Path, block_body: str, *, dry_run: bool, actions: list[str]) -> None:
    existed = path.is_file()
    orig_eol = _detect_eol(path) if existed else "\n"
    existing = path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n") if existed else ""
    managed = f"{PROJECT_START}\n{block_body.strip()}\n{PROJECT_END}"
    m = PROJECT_START_RE.search(existing)
    if m is not None:
        end_idx = existing.find(PROJECT_END, m.end())
        if end_idx != -1:
            rendered = existing[: m.start()] + managed + existing[end_idx + len(PROJECT_END) :]
            if not rendered.endswith("\n"):
                rendered += "\n"
        else:
            rendered = existing.rstrip("\n") + "\n\n" + managed + "\n"
    elif not existing.strip():
        header = ""
        if path.suffix == ".mdc":
            header = '---\ndescription: "Co-Evolution project context pointer"\nalwaysApply: true\n---\n\n'
        rendered = header + managed + "\n"
    else:
        rendered = existing.rstrip("\n") + "\n\n" + managed + "\n"

    if rendered == existing:
        actions.append(_act("UNCHANGED", str(path)))
        return
    tag = "UPDATED" if existed else "CREATED"
    if not dry_run:
        path.parent.mkdir(parents=True, exist_ok=True)
        out = rendered.replace("\n", "\r\n") if orig_eol == "\r\n" else rendered
        path.write_bytes(out.encode("utf-8"))
    actions.append(_act(tag, str(path)))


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
            actions.append(_act("SKIPPED", f"{gi_path} (already contains memory entries)"))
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
    actions.append(_act(tag, str(gi_path)))


def _render_text(text: str, project_name: str, skills_rel: str) -> str:
    return (
        text.replace("<project-name>", project_name)
        .replace("<ops-workspace-name>", project_name)
        .replace("<项目名称>", project_name)
        .replace("<运维工作区名称>", project_name)
        .replace("<project-skills-dir>", skills_rel)
    )


def _populate_rows(doc_text: str, modules: list[str], placeholder_line: str, row_tpl: str) -> str:
    if not modules:
        return doc_text
    rows = [row_tpl.format(mod=mod) for mod in modules]
    replacement = "\n".join(rows)
    if placeholder_line in doc_text:
        return doc_text.replace(placeholder_line, replacement)
    return doc_text.rstrip("\n") + "\n" + replacement + "\n"


def _update_projects_index(
    index_path: Path,
    project_name: str,
    stack: str,
    tier: str,
    template: str,
    *,
    dry_run: bool,
    actions: list[str],
) -> None:
    if not index_path.is_file():
        actions.append(_act("SKIPPED", f"{index_path} (file not found)"))
        return
    raw = index_path.read_text(encoding="utf-8").replace("\r\n", "\n")
    if f"| {project_name} |" in raw or f"| `{project_name}` |" in raw:
        actions.append(_act("SKIPPED", f"{index_path} (entry for {project_name} exists)"))
        return
    row = f"| {project_name} | `<workspace>/{project_name}` | {stack or '`<TBD>`'} | `{template}` (`{tier}`) | Active |"
    sep = "" if raw.endswith("\n") else "\n"
    updated = raw + sep + row + "\n"
    if not dry_run:
        index_path.write_bytes(updated.encode("utf-8"))
    actions.append(_act("UPDATED", f"{index_path} (appended {project_name})"))


def _resolve_hosts(args: argparse.Namespace) -> list[str]:
    if args.host:
        return [args.host]
    if args.hosts and args.hosts.strip().lower() != "auto":
        parsed = [h.strip().lower() for h in args.hosts.split(",") if h.strip() and h.strip().lower() in HOST_MAP]
        return parsed or ["generic"]
    engine = _load_brain_engine()
    if engine is not None:
        det = engine.detect_hosts(home=args.home)
        found = [h for h in det.get("detected_hosts", []) if h in HOST_MAP]
        if found:
            return found
    return ["generic"]


def _build_project_pointer_block(project_name: str, tier: str, template: str) -> str:
    lines = [
        f"## Co-Evolution Project Context (`{project_name}`)",
        "- **Canonical Memory**: Read `.co-evo/state.md` on demand for current phase and module index.",
        "- **Lazy Module Loading**: Read ONLY the single `.co-evo/modules/<module>.md` needed for the active task.",
        "- **Updates**: After substantial changes, refresh touched `.co-evo/modules/<module>.md` and `.co-evo/state.md` (`<= 40` lines). Keep secrets out of `.co-evo/`.",
    ]
    if template == "remote-ops-kb":
        lines.append("- **Remote Ops Safety**: Probe `sudo -n true`, verify mount points, back up before edits, and never record plaintext secrets.")
    if tier == "standard":
        lines.append("- **Scope & ADRs**: Check `docs/spec.md` for `AC-n`/Backlog and log major trade-offs in `docs/decisions.md`.")
    else:
        lines.append("- **Decisions**: Record major technical trade-offs in `.co-evo/decisions.md`.")
    return "\n".join(lines)


def scaffold(args: argparse.Namespace) -> tuple[int, list[str]]:
    target = args.target.resolve()
    project_name = (args.name or target.name).strip() or "my-project"
    template = args.template
    tier = args.tier
    tmpl_dir = TEMPLATES_ROOT / template
    proj_brain_tmpl = TEMPLATES_ROOT / "project-brain"
    if not tmpl_dir.is_dir():
        return 2, [f"[ERROR] Unknown template directory: {tmpl_dir}"]

    selected_hosts = _resolve_hosts(args)
    primary_host = selected_hosts[0]
    primary_rules_rel, primary_skills_rel = HOST_MAP[primary_host]
    modules = [_sanitize_module_name(m) for m in args.modules.split(",") if m.strip()] if args.modules else []
    actions: list[str] = []

    if not args.dry_run:
        target.mkdir(parents=True, exist_ok=True)

    gi_tmpl = TEMPLATES_ROOT / "standard-engineering" / "gitignore.template"
    _merge_gitignore(target, gi_tmpl, dry_run=args.dry_run, actions=actions)

    if tier == "standard" and template == "standard-engineering":
        for doc_name in ("spec.md", "decisions.md"):
            src = tmpl_dir / "docs" / doc_name
            if src.is_file():
                txt = _render_text(src.read_text(encoding="utf-8"), project_name, primary_skills_rel)
                _write_lf(target / "docs" / doc_name, txt, dry_run=args.dry_run, force=args.force, actions=actions)

    if args.legacy_skill_memory and not args.native_memory:
        rules_src = tmpl_dir / "AGENT_RULES.md"
        if rules_src.is_file() and primary_rules_rel is not None:
            rules_text = _render_text(rules_src.read_text(encoding="utf-8"), project_name, primary_skills_rel)
            _write_lf(target / primary_rules_rel, rules_text, dry_run=args.dry_run, force=args.force, actions=actions)
        elif rules_src.is_file():
            actions.append(_act("REFERENCE", f"{primary_host} keeps its own memory file; v2 rule file not written"))

        if template == "standard-engineering":
            pm_dir = target / primary_skills_rel / "project-memory"
            skill_tmpl = tmpl_dir / "skills" / "project-memory" / "SKILL.md.tmpl"
            ref_tmpl = tmpl_dir / "skills" / "project-memory" / "references" / "_template.md"
            if skill_tmpl.is_file():
                s_txt = _render_text(skill_tmpl.read_text(encoding="utf-8"), project_name, primary_skills_rel)
                s_txt = _populate_rows(
                    s_txt,
                    modules,
                    "| `<module>` | `<one-line role>` | `<src/module or port>` | [references/_template.md](references/_template.md) |",
                    "| `{mod}` | `<one-line role>` | `<TBD>` | [references/{mod}.md](references/{mod}.md) |",
                )
                _write_lf(pm_dir / "SKILL.md", s_txt, dry_run=args.dry_run, force=args.force, actions=actions)
            if ref_tmpl.is_file():
                raw_ref = ref_tmpl.read_text(encoding="utf-8")
                _write_lf(pm_dir / "references" / "_template.md", raw_ref, dry_run=args.dry_run, force=args.force, actions=actions)
                for mod in modules:
                    _write_lf(
                        pm_dir / "references" / f"{mod}.md",
                        raw_ref.replace("<module-name>", mod),
                        dry_run=args.dry_run,
                        force=args.force,
                        actions=actions,
                    )
        else:
            ops_dir = target / primary_skills_rel / "ops-guide"
            skill_tmpl = tmpl_dir / "skills" / "ops-guide" / "SKILL.md.tmpl"
            ref_tmpl = tmpl_dir / "skills" / "ops-guide" / "references" / "_template.md"
            if skill_tmpl.is_file():
                s_txt = _render_text(skill_tmpl.read_text(encoding="utf-8"), project_name, primary_skills_rel)
                s_txt = _populate_rows(
                    s_txt,
                    modules,
                    "| `<service-name>` | `<short role>` | `<remote dir & ports>` | [references/_template.md](references/_template.md) |",
                    "| `{mod}` | `<short role>` | `<remote dir & ports>` | [references/{mod}.md](references/{mod}.md) |",
                )
                _write_lf(ops_dir / "SKILL.md", s_txt, dry_run=args.dry_run, force=args.force, actions=actions)
            if ref_tmpl.is_file():
                raw_ref = ref_tmpl.read_text(encoding="utf-8")
                _write_lf(ops_dir / "references" / "_template.md", raw_ref, dry_run=args.dry_run, force=args.force, actions=actions)
                for mod in modules:
                    _write_lf(
                        ops_dir / "references" / f"{mod}.md",
                        raw_ref.replace("<service-name>", mod).replace("<service>", mod),
                        dry_run=args.dry_run,
                        force=args.force,
                        actions=actions,
                    )
    else:
        projected_rels: list[str] = []
        reference_hosts: list[str] = []
        if not args.native_memory:
            co_evo_dir = target / ".co-evo"
            state_tmpl = proj_brain_tmpl / "state.md"
            mod_tmpl = (
                tmpl_dir / "skills" / "ops-guide" / "references" / "_template.md"
                if template == "remote-ops-kb"
                else proj_brain_tmpl / "modules" / "_template.md"
            )
            if state_tmpl.is_file():
                s_txt = _render_text(state_tmpl.read_text(encoding="utf-8"), project_name, primary_skills_rel)
                s_txt = _populate_rows(
                    s_txt,
                    modules,
                    "| `<module>` | `<one-line role>` | `<src/module or port>` | [modules/_template.md](modules/_template.md) |",
                    "| `{mod}` | `<one-line role>` | `<TBD>` | [modules/{mod}.md](modules/{mod}.md) |",
                )
                _write_lf(co_evo_dir / "state.md", s_txt, dry_run=args.dry_run, force=args.force, actions=actions)
            if mod_tmpl.is_file():
                raw_mod = mod_tmpl.read_text(encoding="utf-8")
                _write_lf(co_evo_dir / "modules" / "_template.md", raw_mod, dry_run=args.dry_run, force=args.force, actions=actions)
                for mod in modules:
                    rendered_mod = raw_mod.replace("<module-name>", mod).replace("<service-name>", mod).replace("<service>", mod)
                    _write_lf(co_evo_dir / "modules" / f"{mod}.md", rendered_mod, dry_run=args.dry_run, force=args.force, actions=actions)

            if tier == "light":
                dec_src = TEMPLATES_ROOT / "standard-engineering" / "docs" / "decisions.md"
                if dec_src.is_file():
                    _write_lf(
                        co_evo_dir / "decisions.md",
                        _render_text(dec_src.read_text(encoding="utf-8"), project_name, primary_skills_rel),
                        dry_run=args.dry_run,
                        force=args.force,
                        actions=actions,
                    )

        seen_targets: set[Path] = set()
        pointer_block = _build_project_pointer_block(project_name, tier, template)
        for idx, host in enumerate(selected_hosts):
            rel_rule, skills_rel = HOST_MAP[host]
            if rel_rule is None:
                actions.append(
                    _act("REFERENCE", f".co-evo/state.md ({host}: read-only pointer, host memory file untouched)")
                )
                reference_hosts.append(host)
                continue
            rule_path = (target / rel_rule).resolve()
            if rule_path in seen_targets:
                actions.append(_act("DEDUPED", f"{rule_path} ({host})"))
                continue
            seen_targets.add(rule_path)
            projected_rels.append(Path(rel_rule).as_posix())

            if tier == "standard" and idx == 0 and not rule_path.exists() and rule_path.suffix == ".md":
                rules_src = tmpl_dir / "AGENT_RULES.md"
                if rules_src.is_file():
                    base_txt = _render_text(rules_src.read_text(encoding="utf-8"), project_name, skills_rel)
                    _write_lf(rule_path, base_txt, dry_run=args.dry_run, force=True, actions=actions)
            if not args.native_memory:
                _upsert_project_block(rule_path, pointer_block, dry_run=args.dry_run, actions=actions)
            elif not rule_path.exists():
                rules_src = tmpl_dir / "AGENT_RULES.md"
                if rules_src.is_file():
                    base_txt = _render_text(rules_src.read_text(encoding="utf-8"), project_name, skills_rel)
                    _write_lf(rule_path, base_txt, dry_run=args.dry_run, force=args.force, actions=actions)

        if not args.native_memory:
            meta = {
                "schema_version": "3.0",
                "project_name": project_name,
                "tier": tier,
                "template": template,
                "modules": modules,
                "adapters_projected": projected_rels,
                "reference_only_adapters": reference_hosts,
                "created_at": _utc_now(),
                "updated_at": _utc_now(),
            }
            _write_lf(
                target / ".co-evo" / "meta.json",
                json.dumps(meta, indent=2, ensure_ascii=False),
                dry_run=args.dry_run,
                force=args.force,
                actions=actions,
            )

    if args.projects_index is not None:
        _update_projects_index(
            args.projects_index.resolve(),
            project_name,
            args.stack or "",
            tier,
            template,
            dry_run=args.dry_run,
            actions=actions,
        )

    return 0, actions


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Scaffold a host-neutral .co-evo/ project workspace (v3.0).")
    parser.add_argument("--target", type=Path, required=True, help="Target project directory")
    parser.add_argument("--name", default="", help="Project name (defaults to target folder name)")
    parser.add_argument("--tier", choices=("light", "standard"), default="light", help="Progressive workspace tier")
    parser.add_argument(
        "--template",
        choices=("standard-engineering", "remote-ops-kb"),
        default="standard-engineering",
        help="Project template type",
    )
    parser.add_argument("--hosts", default="auto", help="'auto' (all detected hosts) or comma-separated host list")
    parser.add_argument("--host", choices=tuple(HOST_MAP.keys()), default=None, help="Explicit single host (v2 compat)")
    parser.add_argument("--home", type=Path, default=None, help="Optional home dir override for host auto-detection")
    parser.add_argument("--modules", default="", help="Comma-separated initial module/service names")
    parser.add_argument("--native-memory", action="store_true", help="Skip .co-evo/ when relying solely on host native memory")
    parser.add_argument("--legacy-skill-memory", action="store_true", help="Use v2.0 <skills-dir>/project-memory/SKILL.md layout")
    parser.add_argument("--projects-index", type=Path, default=None, help="Optional projects/index.md to append a row")
    parser.add_argument("--stack", default="", help="Optional stack summary for projects index row")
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
