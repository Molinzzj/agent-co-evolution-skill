---
name: agent-co-evolution
description: "Cross-agent human-agent co-evolution workflow. Use when bootstrapping a token-efficient global rules file and project index, onboarding a new project with Q&A and tool lookup, guarding scope or compacting session state, running milestone retros and rule cleanup, authoring or blind-reviewing single skills, auditing third-party skills/MCPs/plugins before install, or backing up sanitized rules to Git with separate agent Git attribution. 适用于跨 Agent 建立个人全局说明、新项目启动引导、防需求跑偏与状态压缩、阶段复盘清理规则、编写与独立盲审单个 Skill、第三方扩展五步安全检查及白名单脱敏同步。"
license: MIT
compatibility: "Works with any Agent Skills-compatible coding agent (Antigravity, Claude Code, Codex, Cursor, Gemini CLI, OpenCode, WorkBuddy). Optional sync script requires Python 3.10+ and Git."
metadata:
  author: Molinzzj
  version: "1.4.1"
---

# 人机共同成长技能 (`agent-co-evolution`)

帮用户和任意 AI 编程助手（Antigravity、Claude Code、Codex、Cursor、Gemini CLI、OpenCode、WorkBuddy 等）建立一套**说人话、省 Token、安全防泄露、经验可跨项目复用**的日常工程工作流。

## 适用场景（何时触发）

- 第一次建立极简个人全局规则（`≤ 70` 行）、协作习惯和过往项目索引；
- 在空仓库或新项目启动时，逐题聊清需求、低成本查找工具并按最小作用域建好目录；
- 开发中出现需求跑偏或方案二选一时控范围，用宿主原生记忆或项目本地 `project-memory/` 维护模块化现状与状态快照；
- 里程碑结束时做复盘，只把实测有效且通用的经验写进全局，或清理冗余老规则；
- 新写、改造或用上下文隔离方式盲审单个 Skill 的质量与触发词边界；
- 安装或更新任何第三方 Skill、MCP Server、Plugin、Hook 前做五步安全检查；
- 把个人规则和技能用白名单脱敏同步到 Git，同时用独立 Agent 署名提交，不改用户本机全局 `git config`。

## 核心原则

1. **省 Token**：按需加载文档；查代码先局部搜索再按行分段读，别整篇读大文件或塞入长日志；项目专属规则与工具默认只装在 `<project>` 目录里。
2. **安全防泄露**：文档、对话和 Git 里绝不写明文密码、API Key、Token、私钥、真实个人域名、内网/VPN IP 或保密参数；第三方扩展必须先过五步安全检查并等用户批准再装。
3. **实事求是与可复用**：接口、器件参数、路径和验证结果以实际读到或跑出来为准，拿不准标 `[待确认]`；改任何全局规则前必先展示摘要或 diff 经用户确认。
4. **宿主原生优先，不重复造记忆**：宿主已有工作区记忆时（如 WorkBuddy Desktop：`<repo>/.workbuddy/memory/MEMORY.md` 常驻快照 + 同日 `YYYY-MM-DD.md` 追加日志），一律写原生位置，不另建 `project-memory/`；仅需跨客户端共读时才补 1 行指针，不做双份正文。路径落点先查 [platform-adapters.md](references/platform-adapters.md)，别每次现场推理。

## 执行步骤与按需文档

每次任务开始时，先确认用户当前处于下面哪个场景，**只按需读取命中的 1~2 篇 `references/*.md`**（严禁一次性全量读取）：

| 当前场景 / 用户意图 | 按需读取模块 | 关联模板 / 脚本 |
| :--- | :--- | :--- |
| 第一次建立个人全局说明、沟通偏好和项目索引 | [references/bootstrap-interview.md](references/bootstrap-interview.md) | [global-core.md](assets/templates/global-core.md) |
| 新建项目引导、逐题聊清需求与低成本找现成工具 | [references/project-onboarding.md](references/project-onboarding.md) | [standard-engineering/](assets/templates/standard-engineering/AGENT_RULES.md)、[remote-ops-kb/](assets/templates/remote-ops-kb/AGENT_RULES.md) |
| 开发中需求跑偏防发散（Scope Guard）与项目记忆压缩 | [references/scope-and-compaction.md](references/scope-and-compaction.md) | [project-memory/SKILL.md.tmpl](assets/templates/standard-engineering/skills/project-memory/SKILL.md.tmpl) |
| 里程碑复盘、提炼跨项目通用经验与定期清理冗余规则 | [references/retro-funnel.md](references/retro-funnel.md) | [projects-index.md](assets/templates/projects-index.md) |
| 新写、改造或独立盲审单个 Skill 的结构、密度与边界 | [references/skill-blind-review.md](references/skill-blind-review.md) | — |
| 安装或更新任何第三方 Skill / MCP / Plugin / Hook 前 | [references/extension-security-audit.md](references/extension-security-audit.md) | — |
| 个人规则白名单脱敏同步到 Git、换机还原与 Git 署名 | [references/memory-sync-and-git.md](references/memory-sync-and-git.md) | [memory_sync_template.py](scripts/memory_sync_template.py) |
| 适配不同 AI Agent 路径与可选生命周期 Hooks 说明 | [references/platform-adapters.md](references/platform-adapters.md) | — |

## 脚本与验收

- **备份与安全扫描**：可用零依赖脚本 `python scripts/memory_sync_template.py init-config --dir <repo>` 初始化配置，每次推送前必须运行 `python scripts/memory_sync_template.py scan` 并确认退出码为 `0`（零敏感命中）。
- **启动更新自检（可选）**：支持生命周期 Hooks 的客户端可通过 `hooks/hooks.json` 或 `python scripts/check_update.py` 在 `SessionStart` 每 6 小时检查一次 GitHub 更新，有新版或新提交时提示用户是否拉取。
- **文档与状态验收**：全局说明文件保持 `≤ 70` 行，项目记忆 `SKILL.md` 顶部快照保持 `≤ 40` 行（兼容旧版 `docs/state.md` `≤ 60` 行）并附可核查文件路径或退出码；改全局文件前先展示摘要/diff 经用户批准。
- **交付汇报格式**：按「已实测通过 / 未验证项 / 风险与待确认」如实汇报。
