# 模块七：跨 Agent 平台路径适配与可选 Hook 进阶

本技能遵循开放 Agent Skills 规范，核心方法论与模板不绑定任何特定厂商。不同 AI 编程助手的规则与技能发现路径如下：

## 一、 6 大主流 Agent 平台映射表

| Agent 平台 | 全局常驻规则路径 | 项目级规则路径 | 全局 Skills 目录 | 项目级 Skills 目录 |
| :--- | :--- | :--- | :--- | :--- |
| **Antigravity** | `~/.gemini/GEMINI.md`（与 Gemini CLI 共用，及 `~/.gemini/config/rules/*.md`） | `<repo>/GEMINI.md` / `AGENTS.md` | `~/.gemini/config/skills/` | `<repo>/.agents/skills/` |
| **Claude Code** | `~/.claude/CLAUDE.md` | `<repo>/CLAUDE.md` | `~/.claude/skills/` | `<repo>/.claude/skills/` |
| **OpenAI Codex** | `~/.codex/AGENTS.md` | `<repo>/AGENTS.md` | `~/.agents/skills/`（兼容 `~/.codex/skills/`） | `<repo>/.agents/skills/`（兼容 `.codex/skills/`） |
| **Cursor** | Cursor User Rules（仅 UI 设置，无文件同步路径） | `<repo>/.cursor/rules/*.mdc` / `AGENTS.md` | `~/.cursor/skills/` | `<repo>/.cursor/skills/` |
| **Gemini CLI** | `~/.gemini/GEMINI.md`（与 Antigravity 共用） | `<repo>/GEMINI.md` | `~/.gemini/skills/` | `<repo>/.gemini/skills/` |
| **OpenCode** | `~/.config/opencode/AGENTS.md` | `<repo>/AGENTS.md` | `~/.config/opencode/skills/` | `<repo>/.opencode/skills/` |

> **跨工具单源技巧**：若团队多人同时使用多种 Agent，可在项目根目录维护一份精炼的规范主文件（如 `AGENT_RULES.md`），再让 `GEMINI.md`、`CLAUDE.md`、`AGENTS.md` 统一写为 3 行指针，避免规则多处漂移。

## 二、 可选进阶：生命周期 Hooks（适用于支持 Hooks 的平台）

若你使用的平台（如 Antigravity 或 Claude Code）原生支持生命周期 Hooks，可按需开启两个高性价比轻钩子（引入外部 Hook 脚本前须先过五步安全检查；不支持 Hooks 的平台忽略本节，完全不影响核心能力）：

1. **新空目录引导与已有项目记忆指针（`SessionStart` Hook）**
   - **新空/近空目录**：仅当检测到工作区为空或仅含 `.git` / `README.md` 等无害元文件（且无初始化标记或 `.agent-no-init` 免打扰文件）时，注入 1 句简短提示触发 [project-onboarding.md](project-onboarding.md)。
   - **已有项目（按需动态指针）**：探测到项目存在 `<project-skills-dir>/project-memory/SKILL.md`、自定义项目记忆 Skill 或旧版 `docs/state.md` 时，只读取入口文件路径、最后修改时间、同级 `references/*.md` 篇数和精简 Git 状态（分支名与未提交改动数），注入 1 句约 40 Token 的动态指针提醒模型按需读取，**绝不预读或注入文件正文**；无记忆文件或普通对话目录静默跳过，零打扰。
2. **对话流 0-Token 内联状态条（`PreInvocation` Hook）**
   - 读取平台会话日志中记录的真实上下文 Token 与缓存命中率，按「每轮用户提问步数」去重，仅在每轮首次调用模型前通过仅对用户可见的界面渲染字段（如 Antigravity 的 `metadata.user_markdown` 配合空 `systemMessage`）输出一行紧凑占用进度条，实现**模型侧 0 Token 消耗的实时上下文可视化**；当上下文占用达到阈值（如 ≥ 60%）时，同步提醒用户及时更新项目记忆或压缩上下文（如 `/compact`）。
