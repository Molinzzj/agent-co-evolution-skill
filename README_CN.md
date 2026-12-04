[English](README.md) | **简体中文**

# Agent Co-Evolution Skill (`agent-co-evolution`)

一套**跨 Agent 通用、极致省 Token、安全防泄露优先的「人机共同成长」Skill**，适用于 **Antigravity、Claude Code、OpenAI Codex、Cursor、Gemini CLI、OpenCode** 等所有支持开放 Skills 规范的 AI 编程助手。

与其把几百行杂乱规则一次性塞进全局上下文，本 Skill 建立了一套可持续进化的闭环机制：保持极简常驻个人内核 → 新项目通过逐题深聊与三层寻宝一键建骨架 → 开发期用范围守卫与状态压缩防发散 → 里程碑结束走「三级漏斗」沉淀真实可复用经验 → 引入外部扩展前强制过五步安全审计 → 用白名单脱敏同步到 Git 并以独立 Agent 身份提交、绝不污染用户全局 Git 配置。

## 三大核心北极星

1. **经济（省 Token 铁律）**：采用渐进式披露（`SKILL.md` 路由总纲 + 按需单篇读取 `references/*.md`）、局部检索优先于通读大文件、项目专属能力默认最小作用域落盘。
2. **安全（防外来风险与零泄露）**：严禁明文凭据落盘；本地专属敏感词留在被 `.gitignore` 忽略的 `.sync-denylist.local` 中；引入或更新任何第三方 Skill / MCP / Plugin / Hook 前必须先过五步安全审计。
3. **质量（真实经验可复用）**：只把经过实测验证且跨项目可复用的规律升格进全局记忆，并且任何全局记忆修改前必先展示摘要或 diff 由用户确认。

## 共同成长闭环

```mermaid
flowchart TD
    Boot["1. 初建个人轻内核<br>(bootstrap-interview.md)"] --> Onboard["2. 新项目启动与寻宝<br>(project-onboarding.md)"]
    Onboard -->|"范围守卫 & 状态压缩"| Work["3. 日常开发闭环<br>(scope-and-compaction.md)"]
    Work -->|"需要引入外部能力"| Audit["4. 五步安全审计闸门<br>(extension-security-audit.md)"]
    Audit --> Work
    Work -->|"里程碑 / 阶段收尾"| Retro["5. 三级漏斗复盘与瘦身<br>(retro-funnel.md)"]
    Retro -->|"diff 经用户确认"| Sync["6. 白名单脱敏同步 & Agent Git 归属<br>(memory-sync-and-git.md)"]
    Sync --> Boot
```

## 仓库目录与模块导航

```text
agent-co-evolution-skill/
├── README.md                                         # 英文说明（默认）
├── README_CN.md                                      # 简体中文说明（本文）
├── LICENSE                                           # MIT 开源协议
├── .gitignore
└── skills/
    └── agent-co-evolution/
        ├── SKILL.md                                  # 单入口总控（仅占 1 条描述位，按场景路由读取）
        ├── references/
        │   ├── bootstrap-interview.md                # 1. 初建个人共同成长体系：逐题访谈与轻内核模板
        │   ├── project-onboarding.md                 # 2. 新项目启动：深度访谈 + 省 Token 三层能力寻宝
        │   ├── scope-and-compaction.md               # 3. 日常纪律：范围守卫与 ≤60 行状态快照压缩
        │   ├── retro-funnel.md                       # 4. 持续进化：三级漏斗经验升格与防膨胀体检
        │   ├── extension-security-audit.md           # 5. 安全闸门：外部 Skill/MCP/Plugin 五步审计
        │   ├── memory-sync-and-git.md                # 6. 记忆备份与归属：白名单脱敏同步与 Agent Git 署名
        │   └── platform-adapters.md                  # 7. 跨平台适配：6 大 Agent 路径映射与可选 Hook 附录
        ├── assets/
        │   └── templates/
        │       ├── global-core.md                    # ≤70 行个人轻内核通用模板
        │       ├── projects-index.md                 # 脱敏跨项目索引模板
        │       ├── standard-engineering/             # 标准工程骨架（AGENT_RULES.md + docs/*）
        │       └── remote-ops-kb/                    # 渐进式远端运维知识库骨架
        └── scripts/
            └── memory_sync_template.py               # 零外部依赖 Python 3 白名单同步、脱敏扫描与还原脚本
```

## 跨 Agent 安装指南

将 `skills/agent-co-evolution/` 复制到你使用的 Agent 全局或项目技能目录即可生效（详细路径与可选 Hook 见 [跨平台适配指南](skills/agent-co-evolution/references/platform-adapters.md)）：

| Agent 平台 | 全局 Skills 路径 | 项目级 Skills 路径 | 手动触发方式 |
| :--- | :--- | :--- | :--- |
| **Antigravity** | `~/.gemini/config/skills/agent-co-evolution/` | `<repo>/.agents/skills/agent-co-evolution/` | `/agent-co-evolution` |
| **Claude Code** | `~/.claude/skills/agent-co-evolution/` | `<repo>/.claude/skills/agent-co-evolution/` | `/agent-co-evolution` |
| **OpenAI Codex** | `~/.codex/skills/agent-co-evolution/` | `<repo>/.agents/skills/agent-co-evolution/` | `$agent-co-evolution` |
| **Cursor** | `~/.cursor/skills/agent-co-evolution/` | `<repo>/.cursor/skills/agent-co-evolution/` | `/agent-co-evolution` |
| **Gemini CLI** | `~/.gemini/skills/agent-co-evolution/` | `<repo>/.gemini/skills/agent-co-evolution/` | `/agent-co-evolution` |
| **OpenCode** | `~/.config/opencode/skills/agent-co-evolution/` | `<repo>/.opencode/skills/agent-co-evolution/` | 自动匹配 / Skill 工具 |

### 快速安装示例（以 Antigravity 全局为例）

```bash
git clone https://github.com/Molinzzj/agent-co-evolution-skill.git
mkdir -p ~/.gemini/config/skills
cp -r agent-co-evolution-skill/skills/agent-co-evolution ~/.gemini/config/skills/
```

## 常用唤起指令示例

- **从零建立个人记忆与规则体系**：「用 `agent-co-evolution` 逐题采访我，帮我建一套省 Token、安全的个人全局核心规则与项目索引。」
- **新项目启动引导与寻宝**：「用 `agent-co-evolution` 启动这个新项目：先聊清目标与技术栈，再帮我搜集并安全审计可用的 Skill/MCP，最后建好目录。」
- **阶段收尾复盘升格**：「执行 `agent-co-evolution` 的里程碑复盘，压缩更新 `docs/state.md`，并评估哪些实测经验值得升格到全局。」
- **安装第三方扩展前安检**：「先用 `agent-co-evolution` 的五步安全审计检查 `<仓库地址>`，确认无风险再让我批准安装。」

## 开源协议

[MIT License](LICENSE) © 2026 Molinzzj
