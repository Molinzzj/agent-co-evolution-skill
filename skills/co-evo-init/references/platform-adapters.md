# 跨 Agent 平台路径适配与可选 Hook 接入

本技能遵循开放 Agent Skills 规范，核心模板与脚本不绑定特定厂商。常见 AI 编程助手的规则与技能发现路径如下：

## 一、 7 大主流 Agent 平台映射表

| Agent 平台 | 全局常驻规则路径 | 项目级规则路径 | 全局 Skills 目录 | 项目级 Skills 目录 |
| :--- | :--- | :--- | :--- | :--- |
| **Antigravity** | `~/.gemini/GEMINI.md`（与 Gemini CLI 共用，及 `~/.gemini/config/rules/*.md`） | `<repo>/GEMINI.md` / `AGENTS.md` | `~/.gemini/config/skills/` | `<repo>/.agents/skills/` |
| **Claude Code** | `~/.claude/CLAUDE.md` | `<repo>/CLAUDE.md` | `~/.claude/skills/` | `<repo>/.claude/skills/` |
| **OpenAI Codex** | `~/.codex/AGENTS.md` | `<repo>/AGENTS.md` | `~/.agents/skills/`（兼容 `~/.codex/skills/`） | `<repo>/.agents/skills/`（兼容 `.codex/skills/`） |
| **Cursor** | Cursor User Rules（仅 UI 设置，无文件同步路径） | `<repo>/.cursor/rules/*.mdc` / `AGENTS.md` | `~/.cursor/skills/` | `<repo>/.cursor/skills/` |
| **Gemini CLI** | `~/.gemini/GEMINI.md`（与 Antigravity 共用） | `<repo>/GEMINI.md` | `~/.gemini/skills/` | `<repo>/.gemini/skills/` |
| **OpenCode** | `~/.config/opencode/AGENTS.md` | `<repo>/AGENTS.md` | `~/.config/opencode/skills/` | `<repo>/.opencode/skills/` |
| **WorkBuddy (Desktop / CLI)** | Desktop：`~/.workbuddy/user-<id>-personal/MEMORY.md`（另有只读云记忆）；CLI：`~/.codebuddy/CODEBUDDY.md` 及 `~/.codebuddy/rules/*.md` | Desktop：`<repo>/.workbuddy/memory/MEMORY.md`；CLI：`<repo>/CODEBUDDY.md` 或 `.codebuddy/{CODEBUDDY.md,rules/*.md}` | Desktop：`~/.workbuddy/skills/`；CLI：`~/.codebuddy/skills/` | Desktop：`<repo>/.workbuddy/skills/`；CLI：`<repo>/.codebuddy/skills/` |

> **跨工具单源技巧**：团队多人混用多种 Agent 时，可在项目根目录维护一份精炼的规范主文件（如 `AGENT_RULES.md`），再让 `GEMINI.md`、`CLAUDE.md`、`CODEBUDDY.md`、`AGENTS.md` 写为 3 行指针，避免规则漂移。
> **WorkBuddy 形态区分**：WorkBuddy 桌面端自带三层记忆与 `.workbuddy/`；WorkBuddy Code CLI（`codebuddy`）遵循 `.codebuddy/` 体系并自带 `~/.codebuddy/memories/`，按实际运行宿主二选一，不混写双份。

## 二、 宿主原生记忆 vs. 项目本地 `project-memory/`

1. **轻量 / 单宿主项目**：直接用宿主内置工作区记忆（如 Claude Code Auto Memory、WorkBuddy Desktop `<repo>/.workbuddy/memory/MEMORY.md` + `YYYY-MM-DD.md`、WorkBuddy CLI Auto Memory），传 `--native-memory` 给 `scaffold_project.py` 跳过 `project-memory/` 骨架。
2. **中大型多模块工程 / 跨客户端协作**：使用 `<project-skills-dir>/project-memory/SKILL.md`（`≤ 40` 行快照）+ 按模块拆分的 `references/<module>.md`，保证按需加载且不绑定单一宿主。

## 三、 可选 `SessionStart` 主动感知 Hook

仓库自带跨平台零依赖钩子脚本 `hooks/session_start.py`（由 `hooks/hooks.json` 挂载）：
- **插件市场安装**（Claude Code / WorkBuddy CLI）：安装后自动生效，每次启动自动探测：
  1. 空/近空目录 -> 提示触发 `co-evo-init`（有 `.agent-no-init` 或 `.agy-no-init` 时静默跳过）；
  2. 已有 `project-memory/SKILL.md` / `ops-guide/SKILL.md` / `.workbuddy/memory/MEMORY.md` / `docs/state.md` -> 注入约 40 Token 的轻量指针和 Git 摘要（**绝不注入文件正文**）；
  3. 每 6 小时节流检查一次 GitHub 更新（2 秒超时，离线静默跳过）。
- **手动复制 / `npx skills add` 安装接入**：如果客户端未自动加载仓库根目录 `hooks/hooks.json`，可把下面命令配进宿主全局 `SessionStart` 钩子（会自动识别 `agy` / `claude` / `text` 输出格式）：
  ```bash
  python <co-evo-repo-or-plugin-dir>/hooks/session_start.py
  ```
  如果只复制了单技能，也可单独把 `co-evo-memory/scripts/session_probe.py` 挂进 `SessionStart`（WorkBuddy Code CLI 在 Windows 下默认通过 Git Bash 执行 Hook）。
