# 模块七：跨 Agent 平台路径适配与可选 Hook 进阶

本技能遵循开放 Agent Skills 规范，核心方法论与模板不绑定任何特定厂商。不同 AI 编程助手的规则与技能发现路径如下：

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

> **跨工具单源技巧**：若团队多人同时使用多种 Agent，可在项目根目录维护一份精炼的规范主文件（如 `AGENT_RULES.md`），再让 `GEMINI.md`、`CLAUDE.md`、`CODEBUDDY.md`、`AGENTS.md` 统一写为 3 行指针，避免规则多处漂移。
> **WorkBuddy 形态区分**：WorkBuddy 桌面端（Desktop）自带三层记忆与 `.workbuddy/` 工作区目录；WorkBuddy Code CLI（`codebuddy`）遵循 `.codebuddy/` 体系并自带 `~/.codebuddy/memories/` 自动记忆，按当前实际运行宿主二选一，不混写双份。

## 二、 宿主原生记忆 vs. 项目本地 `project-memory/` 选型

按项目规模与协作方式选一种主落点，避免维护双份正文：

1. **轻量 / 单宿主项目（直接复用宿主原生记忆）**：仅在单一客户端内开发且无需拆多模块文档时，直接写宿主内置工作区记忆，不必另建 `project-memory/` 或 `docs/state.md`：
   - **Claude Code**：沿用 `CLAUDE.md` 与内置 Auto Memory（`~/.claude/projects/<project>/memory/MEMORY.md`）；
   - **WorkBuddy Desktop**：常驻快照覆写 `<repo>/.workbuddy/memory/MEMORY.md`（≤ 3000 字符），过程记录追加写入同日 `<repo>/.workbuddy/memory/YYYY-MM-DD.md`；
   - **WorkBuddy Code CLI**：沿用 `CODEBUDDY.md`（或 `.codebuddy/CODEBUDDY.md`）与内置 Auto Memory（`~/.codebuddy/memories/<project-id>/MEMORY.md`）。
2. **中大型多模块工程 / 跨客户端协作**：优先采用 `<project-skills-dir>/project-memory/SKILL.md`（≤ 40 行快照）+ 按模块拆分的 `references/<module>.md`，保证按需渐进加载且不绑定单一宿主；若同时使用宿主的原生记忆，只在原生入口放 1 行指针指向主记忆，正文只保留一份。
3. **极简目录约束**：若项目未铺设 `docs/` 或工程骨架，Backlog 与关键决策直接记入当前生效的记忆快照对应小节，不强行新建额外目录。

## 三、 可选进阶：生命周期 Hooks（适用于支持 Hooks 的平台）

若你使用的平台（如 Antigravity、Claude Code 或 WorkBuddy Code CLI v1.16.0+）原生支持生命周期 Hooks，可按需开启轻钩子（引入外部 Hook 脚本前须先过五步安全检查；不支持 Hooks 的平台，如仅跑纯对话的客户端或 WorkBuddy Desktop 非 CLI 会话，忽略本节，完全不影响核心能力）：

1. **新空目录引导与已有项目记忆指针（`SessionStart` Hook）**
   - **新空/近空目录**：仅当检测到工作区为空或仅含 `.git` / `README.md` 等无害元文件（且无初始化标记或 `.agent-no-init` 免打扰文件）时，注入 1 句简短提示触发 [project-onboarding.md](project-onboarding.md)。
   - **已有项目（按需动态指针）**：探测到项目存在 `<project-skills-dir>/project-memory/SKILL.md`、自定义项目记忆 Skill 或旧版 `docs/state.md` 时，只读取入口文件路径、最后修改时间、同级 `references/*.md` 篇数和精简 Git 状态（分支名与未提交改动数），注入 1 句约 40 Token 的动态指针提醒模型按需读取，**绝不预读或注入文件正文**；无记忆文件或普通对话目录静默跳过，零打扰。
2. **对话流 0-Token 内联状态条（`PreInvocation` Hook）**
   - 读取平台会话日志中记录的真实上下文 Token 与缓存命中率，按「每轮用户提问步数」去重，仅在每轮首次调用模型前通过仅对用户可见的界面渲染字段（如 Antigravity 的 `metadata.user_markdown` 配合空 `systemMessage`）输出一行紧凑占用进度条，实现**模型侧 0 Token 消耗的实时上下文可视化**；当上下文占用达到阈值（如 ≥ 60%）时，同步提醒用户及时更新项目记忆或压缩上下文（如 `/compact`）。
3. **GitHub 更新自检（`SessionStart` Hook）**
   - 仓库已内置插件级 [hooks/hooks.json](../../../hooks/hooks.json) 与零依赖脚本 [check_update.py](../scripts/check_update.py)。
   - **工作方式**：以本地时间缓存节流（默认每 `6` 小时最多联网一次，`2` 秒超时，离线/出错静默跳过且 `30` 分钟内不重试）；若为 Git 克隆目录则通过 `git ls-remote` 对比远端提交（本地领先时不误报），若为 `npx skills add` 或插件缓存目录则对比 GitHub `plugin.json` 版本号；检测到更新后按客户端格式注入 1 句短提示（Antigravity `injectSteps` / Claude Code 与 WorkBuddy Code CLI `hookSpecificOutput`，脚本自动识别 `CLAUDE_PLUGIN_ROOT`、`CODEBUDDY_PLUGIN_ROOT` 与 `PLUGIN_ROOT`），让模型询问用户是否立即拉取。
   - **手动接入全局 Hook**：如果是通过 `npx skills add` 或手动复制安装（不经过插件市场），可把 `python <skill-path>/scripts/check_update.py --target <skill-or-repo-path>` 挂进你自己的 `SessionStart` 钩子（WorkBuddy Code CLI 在 Windows 下强制通过 Git Bash 执行 hook，且内置兼容 `.claude-plugin/plugin.json` 规范）。
