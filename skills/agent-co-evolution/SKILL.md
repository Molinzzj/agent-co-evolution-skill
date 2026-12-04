---
name: agent-co-evolution
description: >-
  跨 Agent 通用的「人机共同成长」入口技能（Universal Co-Evolution Skill for any AI coding agent）。
  当用户希望：建立省 Token 的个人全局说明与项目索引（bootstrap global config）、启动新项目并
  逐题聊清需求与低成本查找可用工具（onboard new project / scaffold）、防止需求跑偏或压缩
  会话状态（scope guard / context compaction）、做里程碑复盘与清理冗余规则（retro / evolve）、
  安装第三方 Skill/MCP/Plugin 前做安全检查（security audit）、或将个人规则与经验脱敏白名单
  同步到 GitHub（sanitized memory sync & Agent Git attribution）时激活。
---

# 人机共同成长入口技能 (`agent-co-evolution`)

本技能帮助用户和任意 AI 编程助手（Antigravity、Claude Code、Codex、Cursor、Gemini CLI、OpenCode 等）建立一套**沟通顺畅、省 Token、安全可控且可跨项目复用**的工作流。

## 一、 三个核心原则

1. **省 Token**：按需加载文档，常驻全局文件控制在 `≤ 70` 行；查代码先局部搜索再按行分段读，别把大文件或长日志全塞进上下文；项目专属规则/Skill 默认只装在 `<project>` 目录里。
2. **安全防泄露**：文档、对话和 Git 里严禁写明文密码、API Key、Token、私钥、真实个人域名、内网/VPN IP 或保密业务参数；
   - **第三方扩展安装前必查**：装或更新任何外部 Skill、MCP Server、Plugin 或 Hook 前，必须先过五步安全检查并等用户明确批准。
3. **经验可复用**：接口、器件参数、路径和验证结果必须以实际读到或跑出来为准，严禁靠猜，拿不准标 `[待确认]`；
   - 只有**实测有效且跨项目用得上**的经验才允许写进全局规则，改全局文件前必须先给用户看摘要或 diff 确认。

## 二、 按需读取表（每次只读命中的篇目）

> **省 Token 要求**：每次任务**只按需读下面命中的 1~2 篇 `references/*.md`**，别一次性把全部文档都读进上下文。

| 当前场景 / 用户意图 | 按需读取模块 | 关联模板 / 脚本 |
| :--- | :--- | :--- |
| 第一次建立个人全局说明、沟通偏好和项目索引 | [references/bootstrap-interview.md](references/bootstrap-interview.md) | [global-core.md](assets/templates/global-core.md) |
| 新建项目引导、逐题聊清需求与低成本找现成工具 | [references/project-onboarding.md](references/project-onboarding.md) | [standard-engineering/](assets/templates/standard-engineering/AGENT_RULES.md)、[remote-ops-kb/](assets/templates/remote-ops-kb/AGENT_RULES.md) |
| 开发中需求跑偏防发散（Scope Guard）与状态快照压缩 | [references/scope-and-compaction.md](references/scope-and-compaction.md) | [docs/state.md](assets/templates/standard-engineering/docs/state.md) |
| 里程碑复盘、提炼跨项目通用经验与定期清理冗余规则 | [references/retro-funnel.md](references/retro-funnel.md) | [projects-index.md](assets/templates/projects-index.md) |
| 安装或更新任何第三方 Skill / MCP / Plugin / Hook 前 | [references/extension-security-audit.md](references/extension-security-audit.md) | — |
| 个人规则白名单脱敏同步到 Git、换机还原与 Git 署名 | [references/memory-sync-and-git.md](references/memory-sync-and-git.md) | [memory_sync_template.py](scripts/memory_sync_template.py) |
| 适配不同 AI Agent 路径与可选生命周期 Hooks 说明 | [references/platform-adapters.md](references/platform-adapters.md) | — |
