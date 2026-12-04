---
name: agent-co-evolution
description: >-
  跨 Agent 通用的「人机共同成长」方法论总控技能（Universal Co-Evolution Skill for any AI
  coding agent）。当用户希望：建立省 Token 的个人全局核心规则与记忆体系（bootstrap personal core）、
  启动新项目并做深度访谈与三层能力寻宝（onboard new project / scaffold）、防止需求发散或压缩
  会话状态（scope guard / context compaction）、做里程碑复盘与规则瘦身（retro / evolve）、
  安装第三方 Skill/MCP/Plugin 前做安全审计（security audit）、或将个人规则与经验脱敏白名单
  同步到 GitHub（sanitized memory sync & Agent Git attribution）时激活。
---

# 人机共同成长总控技能 (`agent-co-evolution`)

本技能帮助用户与任意 AI 编程助手（Antigravity、Claude Code、Codex、Cursor、Gemini CLI、OpenCode 等）建立一套**越用越懂你、低上下文开销、可安全跨平台复用**的协作与进化体系。

## 一、 三大核心北极星（全场景最高准绳）

1. **经济（省 Token 铁律）**
   - 严格采用**渐进式披露**：常驻全局核心文件控制 `≤ 70` 行；检索代码优先使用局部搜索与按行分段读取，禁止盲读大文件或把长日志全量塞入上下文；项目专属能力默认留在 `<project>` 局部，不污染其他项目的上下文。
2. **安全（防外来风险与零泄露）**
   - 文档、对话与 Git 严禁落盘密码、API Key、Token、私钥、真实个人域名、内网/VPN IP 或保密业务参数；
   - **外部扩展安全闸门**：安装或更新任何第三方 Skill、MCP Server、Plugin 或 Hook 前，必须先执行五步安全审计并获用户明确批准。
3. **质量（真实经验可复用）**
   - 外部接口、器件参数、路径与验证结果以实际读取或运行输出为准，严禁凭记忆脑补，存疑一律标 `[待确认]`；
   - 只有同时满足「**实测验证有效** + **跨项目通用**」的经验才允许升格进全局规则，且修改全局记忆前必先展示摘要或 diff 由用户确认。

## 二、 按需路由表（强制单篇读取）

> **省 Token 约束**：每次任务**只允许按需读取下方命中的 1~2 篇 `references/*.md`**，严禁一次性通读全部参考文件。

| 当前场景 / 用户意图 | 按需读取模块 | 关联模板 / 脚本 |
| :--- | :--- | :--- |
| 初次建立个人全局内核、配置协作偏好与记忆体系 | [references/bootstrap-interview.md](references/bootstrap-interview.md) | [global-core.md](assets/templates/global-core.md) |
| 新建项目启动引导、逐题深聊需求与三层能力寻宝 | [references/project-onboarding.md](references/project-onboarding.md) | [standard-engineering/](assets/templates/standard-engineering/AGENT_RULES.md)、[remote-ops-kb/](assets/templates/remote-ops-kb/AGENT_RULES.md) |
| 开发中需求变更防发散（Scope Guard）与阶段交接压缩 | [references/scope-and-compaction.md](references/scope-and-compaction.md) | [docs/state.md](assets/templates/standard-engineering/docs/state.md) |
| 里程碑复盘、三级漏斗经验升格与定期规则瘦身体检 | [references/retro-funnel.md](references/retro-funnel.md) | [projects-index.md](assets/templates/projects-index.md) |
| 安装或更新任何外部 Skill / MCP / Plugin / Hook 前 | [references/extension-security-audit.md](references/extension-security-audit.md) | — |
| 个人规则白名单脱敏同步至 Git、换机还原与 Git 归属 | [references/memory-sync-and-git.md](references/memory-sync-and-git.md) | [memory_sync_template.py](scripts/memory_sync_template.py) |
| 适配不同 AI Agent 路径与可选生命周期 Hooks 进阶 | [references/platform-adapters.md](references/platform-adapters.md) | — |
