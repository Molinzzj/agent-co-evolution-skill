"""Canonical brain, rule & skill health diagnostics for co-evo-retro (v3.0).

Zero-dependency Python 3.10+ script that checks:
- Canonical personal brain (--brain ~/.co-evo): manifest.json, profile.md (<= 50 lines),
  growth/compass.md (<= 50 lines), patterns/index.json link integrity, capabilities/registry.json, and projection drift.
- Legacy global rules file length (<= 70 lines).
- Skills directory SKILL.md format (LF, <= 70 lines, frontmatter keys, name match, description length & sibling overlap).
- Project brain (<repo>/.co-evo/state.md <= 40-line snapshot, meta.json, .gitignore, relative links)
  with full backward-compatible fallback for v2.0 project-memory/SKILL.md and docs/state.md.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

SKILL_NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
REL_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)#]+)(?:#[^)]+)?\)")
TOKEN_RE = re.compile(r"[a-z0-9]{3,}|[\u4e00-\u9fff]{2,}")
STOP_TOKENS = {
    "use", "when", "and", "the", "for", "with", "this", "that", "from", "into",
    "any", "before", "after", "need", "needs", "agent", "skill", "skills", "rule",
    "rules", "file", "files", "run", "auto", "使用", "用于", "或者", "以及", "时候", "触发", "规则", "技能",
}


def _parse_frontmatter(skill_md: Path) -> tuple[dict[str, Any], list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    raw = skill_md.read_bytes()
    if b"\r\n" in raw:
        errors.append(f"{skill_md}: uses CRLF line endings (must be LF)")
    text = raw.decode("utf-8", errors="replace")
    lines = text.splitlines()
    if len(lines) > 70:
        errors.append(f"{skill_md}: {len(lines)} lines exceeds 70-line limit")
    if not text.startswith("---\n"):
        errors.append(f"{skill_md}: missing opening '---' with LF")
        return {}, errors, warnings
    parts = text.split("\n---\n", 1)
    if len(parts) != 2:
        errors.append(f"{skill_md}: missing closing '---' separator")
        return {}, errors, warnings

    fm_text = parts[0][4:]
    if re.search(r"^[a-zA-Z0-9_-]+:\s*[>|][-+]?\s*$", fm_text, re.M):
        errors.append(f"{skill_md}: multiline folded scalar (>-, >, |) is disallowed in frontmatter")

    parsed: dict[str, Any] = {}
    top_keys: list[str] = []
    cur_map: dict[str, str] | None = None
    for raw_line in fm_text.splitlines():
        if not raw_line.strip():
            continue
        if not raw_line.startswith(" "):
            key, _, val = raw_line.partition(":")
            key, val = key.strip(), val.strip()
            top_keys.append(key)
            if val == "":
                cur_map = {}
                parsed[key] = cur_map
            else:
                cur_map = None
                if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
                    val = val[1:-1]
                parsed[key] = val
        elif cur_map is not None:
            sk, _, sv = raw_line.strip().partition(":")
            sv = sv.strip()
            if (sv.startswith('"') and sv.endswith('"')) or (sv.startswith("'") and sv.endswith("'")):
                sv = sv[1:-1]
            cur_map[sk.strip()] = sv

    if top_keys[:2] != ["name", "description"]:
        errors.append(f"{skill_md}: first two keys must be name, description (got {top_keys[:2]})")

    name = parsed.get("name", "")
    if not isinstance(name, str) or not SKILL_NAME_RE.match(name) or len(name) > 64:
        errors.append(f"{skill_md}: invalid name {name!r}")
    elif name != skill_md.parent.name:
        errors.append(f"{skill_md}: name {name!r} != parent dir {skill_md.parent.name!r}")

    desc = parsed.get("description", "")
    if not isinstance(desc, str) or not (1 <= len(desc) <= 1024):
        errors.append(f"{skill_md}: description length must be 1..1024")
    elif len(desc) > 300:
        warnings.append(f"{skill_md}: description is {len(desc)} chars (>300 may dilute auto-triggering)")

    for m in REL_LINK_RE.finditer(parts[1]):
        target = m.group(1).strip()
        if target.startswith(("http://", "https://", "mailto:")):
            continue
        if not (skill_md.parent / target).resolve().exists():
            errors.append(f"{skill_md}: broken relative link -> {target}")

    return parsed, errors, warnings


def _tokenize_desc(desc: str) -> set[str]:
    return {t for t in TOKEN_RE.findall(desc.lower()) if t not in STOP_TOKENS}


def check_brain(brain_dir: Path) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    if not brain_dir.is_dir():
        errors.append(f"Personal brain directory not found: {brain_dir}")
        return errors, warnings

    manifest_path = brain_dir / "manifest.json"
    profile_path = brain_dir / "profile.md"
    compass_path = brain_dir / "growth" / "compass.md"
    idx_path = brain_dir / "patterns" / "index.json"
    reg_path = brain_dir / "capabilities" / "registry.json"

    manifest: dict[str, Any] = {}
    if not manifest_path.is_file():
        errors.append(f"Missing manifest.json in {brain_dir}")
    else:
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8", errors="replace"))
            if not manifest.get("schema_version"):
                errors.append(f"{manifest_path}: missing schema_version")
        except Exception as exc:
            errors.append(f"{manifest_path}: invalid JSON ({exc})")

    if not profile_path.is_file():
        errors.append(f"Missing profile.md in {brain_dir}")
    else:
        p_text = profile_path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
        p_lines = len(p_text.splitlines())
        if p_lines > 50:
            errors.append(f"{profile_path}: {p_lines} lines exceeds 50-line budget")
        cur_sha = hashlib.sha256(p_text.encode("utf-8")).hexdigest()
        rec_sha = str(manifest.get("profile_sha256") or "")
        if rec_sha and cur_sha != rec_sha:
            warnings.append(f"{profile_path}: modified since last projection (run brain_engine.py project)")

    if compass_path.is_file():
        c_lines = len(compass_path.read_text(encoding="utf-8", errors="replace").splitlines())
        if c_lines > 50:
            errors.append(f"{compass_path}: {c_lines} lines exceeds 50-line budget")
    else:
        warnings.append(f"Missing optional growth compass: {compass_path}")

    if idx_path.is_file():
        try:
            idx_data = json.loads(idx_path.read_text(encoding="utf-8", errors="replace"))
            for pat in idx_data.get("patterns", []):
                rel = str(pat.get("path") or "")
                if rel and not (brain_dir / rel).is_file():
                    errors.append(f"{idx_path}: missing pattern target -> {rel}")
        except Exception as exc:
            errors.append(f"{idx_path}: invalid JSON ({exc})")

    if reg_path.is_file():
        try:
            reg = json.loads(reg_path.read_text(encoding="utf-8", errors="replace"))
            if not isinstance(reg.get("capabilities"), list):
                errors.append(f"{reg_path}: missing 'capabilities' list")
        except Exception as exc:
            errors.append(f"{reg_path}: invalid JSON ({exc})")
    else:
        warnings.append(f"Missing capability registry: {reg_path}")

    return errors, warnings


def check_global_rules(path: Path) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    if not path.is_file():
        errors.append(f"Global rules file not found: {path}")
        return errors, warnings
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    if len(lines) > 70:
        errors.append(f"Global rules {path} has {len(lines)} lines (limit <= 70)")
    return errors, warnings


def check_skills_dir(skills_dir: Path) -> tuple[list[str], list[str], int]:
    errors: list[str] = []
    warnings: list[str] = []
    if not skills_dir.is_dir():
        errors.append(f"Skills directory not found: {skills_dir}")
        return errors, warnings, 0

    skill_mds = sorted(p for p in skills_dir.glob("*/SKILL.md") if p.is_file())
    if not skill_mds:
        warnings.append(f"No */SKILL.md found under {skills_dir}")
        return errors, warnings, 0

    descs: list[tuple[str, set[str]]] = []
    for smd in skill_mds:
        parsed, e, w = _parse_frontmatter(smd)
        errors.extend(e)
        warnings.extend(w)
        name = str(parsed.get("name") or smd.parent.name)
        desc = str(parsed.get("description") or "")
        if desc:
            descs.append((name, _tokenize_desc(desc)))

    for i in range(len(descs)):
        for j in range(i + 1, len(descs)):
            n1, t1 = descs[i]
            n2, t2 = descs[j]
            if not t1 or not t2:
                continue
            jaccard = len(t1 & t2) / len(t1 | t2)
            if jaccard >= 0.45:
                warnings.append(
                    f"High description overlap ({jaccard:.2f}) between '{n1}' and '{n2}' (shared: {sorted(t1 & t2)[:6]})"
                )
    return errors, warnings, len(skill_mds)


def _count_snapshot_lines(text: str) -> int:
    lines = text.splitlines()
    in_snap = False
    count = 0
    for line in lines:
        low = line.lower()
        if line.startswith("## ") and ("snapshot" in low or "快照" in line):
            in_snap = True
            count = 1
            continue
        if in_snap:
            if line.startswith("## "):
                break
            count += 1
    return count


def check_project(project_dir: Path) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    if not project_dir.is_dir():
        errors.append(f"Project directory not found: {project_dir}")
        return errors, warnings

    v3_state = project_dir / ".co-evo" / "state.md"
    if v3_state.is_file():
        raw = v3_state.read_text(encoding="utf-8", errors="replace")
        snap_lines = _count_snapshot_lines(raw)
        if snap_lines > 40:
            errors.append(f"{v3_state}: snapshot section is {snap_lines} lines (limit <= 40)")
        for m in REL_LINK_RE.finditer(raw):
            target = m.group(1).strip()
            if not target.startswith(("http://", "https://", "mailto:")) and not (v3_state.parent / target).resolve().exists():
                errors.append(f"{v3_state}: broken relative link -> {target}")
        meta_path = project_dir / ".co-evo" / "meta.json"
        if meta_path.is_file():
            try:
                json.loads(meta_path.read_text(encoding="utf-8", errors="replace"))
            except Exception as exc:
                errors.append(f"{meta_path}: invalid JSON ({exc})")
        else:
            warnings.append(f"{project_dir}: missing .co-evo/meta.json")
        gi = project_dir / ".gitignore"
        if not gi.is_file() or ".co-evo" not in gi.read_text(encoding="utf-8", errors="replace"):
            warnings.append(f"{project_dir}: .gitignore missing '.co-evo' ignore entries")
        return errors, warnings

    pm_candidates = list(project_dir.glob(".*/skills/project-memory/SKILL.md"))
    if pm_candidates:
        pm = pm_candidates[0]
        raw = pm.read_text(encoding="utf-8", errors="replace")
        snap_lines = _count_snapshot_lines(raw)
        if snap_lines > 40:
            errors.append(f"{pm}: snapshot section is {snap_lines} lines (limit <= 40)")
        for m in REL_LINK_RE.finditer(raw):
            target = m.group(1).strip()
            if not target.startswith(("http://", "https://", "mailto:")) and not (pm.parent / target).resolve().exists():
                errors.append(f"{pm}: broken relative link -> {target}")
        gi = project_dir / ".gitignore"
        if not gi.is_file() or "project-memory" not in gi.read_text(encoding="utf-8", errors="replace"):
            warnings.append(f"{project_dir}: .gitignore missing 'project-memory' ignore entry")
        warnings.append(f"{project_dir}: legacy v2.0 project-memory layout detected (upgradeable via co-evo-evolve)")
    else:
        legacy = project_dir / "docs" / "state.md"
        if legacy.is_file():
            cnt = len(legacy.read_text(encoding="utf-8", errors="replace").splitlines())
            if cnt > 60:
                errors.append(f"{legacy}: {cnt} lines exceeds legacy 60-line limit")
        else:
            warnings.append(f"{project_dir}: no .co-evo/state.md, project-memory/SKILL.md, or docs/state.md found")

    return errors, warnings


def run_health_check(
    *,
    brain: Path | None = None,
    global_rules: Path | None = None,
    skills_dir: Path | None = None,
    project: Path | None = None,
) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    checked_skills = 0

    if brain is not None:
        e, w = check_brain(brain.resolve())
        errors.extend(e)
        warnings.extend(w)
    if global_rules is not None:
        e, w = check_global_rules(global_rules.resolve())
        errors.extend(e)
        warnings.extend(w)
    if skills_dir is not None:
        e, w, checked_skills = check_skills_dir(skills_dir.resolve())
        errors.extend(e)
        warnings.extend(w)
    if project is not None:
        e, w = check_project(project.resolve())
        errors.extend(e)
        warnings.extend(w)

    return {
        "ok": len(errors) == 0,
        "checked_skills": checked_skills,
        "errors": errors,
        "warnings": warnings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Health check for ~/.co-evo/ brain, rules, skills, and project memory.")
    parser.add_argument("--brain", type=Path, default=None, help="Path to personal canonical brain (~/.co-evo)")
    parser.add_argument("--global-rules", type=Path, default=None, help="Path to global rules markdown file")
    parser.add_argument("--skills-dir", type=Path, default=None, help="Path to skills directory")
    parser.add_argument("--project", type=Path, default=None, help="Path to project repository")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    args = parser.parse_args(argv)

    if args.brain is None and args.global_rules is None and args.skills_dir is None and args.project is None:
        parser.error("Provide at least one of --brain, --global-rules, --skills-dir, or --project")

    report = run_health_check(
        brain=args.brain,
        global_rules=args.global_rules,
        skills_dir=args.skills_dir,
        project=args.project,
    )

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"Checked skills: {report['checked_skills']}")
        for err in report["errors"]:
            print(f"[ERROR] {err}")
        for warn in report["warnings"]:
            print(f"[WARN]  {warn}")
        if report["ok"]:
            print("[PASS] Brain, rule & skill health check passed.")
        else:
            print(f"[FAIL] {len(report['errors'])} error(s) found.")

    return 0 if report["ok"] else 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
