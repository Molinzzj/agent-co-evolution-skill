---
name: co-evo-audit
description: "Run deterministic security pre-scan and 5-step risk assessment BEFORE installing or adopting any third-party Skill, MCP Server, Plugin, Hook, or adapter spec. 安装或更新第三方扩展、MCP、插件、Hook或新范式适配器前的自动预扫与五步安检。"
license: MIT
compatibility: "Works with any Agent Skills client. Pre-scan script requires Python 3.10+."
metadata:
  author: Molinzzj
  version: "3.3.0"
---

# Extension & Adapter Security Audit (`co-evo-audit`)

> Always converse and write audit reports in the user's active language.

Before installing, adopting, or updating any third-party Skill, MCP Server, Plugin, Hook, or new paradigm adapter: **run automated pre-scan -> perform 5-step manual review -> obtain explicit user approval**.

## Step 1: Deterministic Automated Pre-Scan
```bash
python scripts/audit_extension.py <local-extension-path>
```
The script flags:
- Invisible or deceptive Unicode controls (zero-width spaces, Bidi overrides, Tag chars, mid-file BOM);
- Prompt-injection patterns (instruction override, approval bypass, hidden actions);
- Dangerous execution payloads (`curl|sh`, `iex`, dynamic `eval`/`exec`, `shell=True`, Base64 decode, `rm -rf /`), plus a remote payload handed to an interpreter — either as a command-substitution string (`BLOCK`) or downloaded to a file and executed in the same command (`HIGH`);
- Sensitive credential paths (`~/.ssh`, `.aws/credentials`, `/etc/shadow`, `.kube/config`, `.env`) and all external domains;
- Declared commands, servers, and install hooks inside `hooks.json`, `plugin.json`, `.mcp.json`, `package.json`, and `adapter.json`/`registry.json`.

Severity is context-aware, never silently dropped: fenced examples in a plain `README` are held at `MEDIUM` for manual review, while a backticked payload inside an agent rule file (`SKILL.md` / `CLAUDE.md` / `AGENTS.md`) keeps its exec severity — only a line that explicitly warns against it counts as a mention. Exec patterns are matched against **logical** lines: a trailing `\` inside a fenced block or a `.sh` / `.bash` / `.zsh` file is joined before matching, and the hit is reported on the first physical line. Markdown prose is never joined (a trailing `\` there is a hard line break), and `.py` / `.ps1` / `.yml` are excluded.

**Step 1 boundary — what it does not do.** This is a high-confidence pre-scanner, not a SAST engine. It matches canonical command spellings, so a payload wrapped across lines *inside a quoted string* with no `\` scores `LOW` with no findings, and deliberately obfuscated assembly (variables, encoding, multi-file splits) is out of scope by design. Those are Step 2's job: read the hit's surroundings and the entrypoints — never read a clean `baseline_severity` as clearance. This file describes payload shapes rather than quoting them, because an agent rule file is an instruction channel and a quoted payload there keeps its full severity by design.

## Step 2: Five-Step Semantic Review
1. **Source Trust**: Verify repo ownership (official catalog / reputable project / personal repo / anonymous snippet), activity, and license.
2. **Inspect Every Hit & Entrypoint**: Read the surrounding lines of every automated hit plus the main `SKILL.md` / manifest / `README`.
3. **Permission Surface**: Verify minimal API keys/env vars, filesystem read/write scope, and outbound domains.
4. **Minimal Scope**: Default to project-local scope rather than global installation.
5. **Risk Verdict (Never Install Without Approval)**:
   - Assign **`LOW` / `MEDIUM` / `HIGH` / `BLOCK`**;
   - Report `Source / Scan & Review Findings / Permission Surface / Recommended Scope`;
   - Reject `BLOCK` outright; for all other levels, wait for explicit user approval before installing or enabling.
