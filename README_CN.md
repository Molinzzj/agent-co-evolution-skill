[English](README.md) | **简体中文**

# Agent Co-Evolution Skill (`agent-co-evolution`)

一套**跨 Agent 通用、极致省 Token、安全防泄露优先的「人机共同成长」Skill**，适用于 **Antigravity、Claude Code、OpenAI Codex、Cursor、Gemini CLI、OpenCode、WorkBuddy** 等所有支持开放 Skills 规范的 AI 编程助手。

与其把几百行杂乱规则一次性塞进全局上下文，这个 Skill 提供了一套好维护、低消耗的日常工程习惯：平时只常驻极简的个人全局说明 → 新项目逐题聊清需求再低成本查找可用工具并建好目录 → 开发时控范围、优先使用宿主原生记忆（或按需用项目本地 `project-memory/` 维护模块状态与 ≤40 行快照） → 项目做完只把实测有效、能跨项目复用的经验写进全局 → 装第三方扩展前先跑五步安全检查 → 用白名单脱敏同步到 Git，且提交署名用独立 Agent 身份、不碰用户本机全局 Git 配置。

## 四个核心原则

1. **省 Token**：按需读取文档（`SKILL.md` 索引表 + 命中哪篇读哪篇 `references/*.md`），代码优先局部搜索不整篇通读，项目专属能力默认只装在当前项目目录里。
2. **安全防泄露**：文档和代码里绝不写明文凭据；个人敏感词留在被 `.gitignore` 忽略的 `.sync-denylist.local` 里；装或更新任何第三方 Skill / MCP / Plugin / Hook 前必须先做五步安全检查。
3. **经验可复用**：只有经过实测、且多项目用得上的经验才写进全局规则，改全局文件前必须先给用户看摘要或 diff 确认。
4. **宿主原生优先**：宿主已内置工作区记忆时（如 WorkBuddy Desktop 的 `.workbuddy/memory/`），直接写入原生位置，不另造双份 `project-memory/`，仅需跨客户端共读时才补 1 行指针。

## 整个工作流怎么转

```mermaid
flowchart TD
    Boot["1. 初始化个人全局配置<br>(bootstrap-interview.md)"] --> Onboard["2. 新项目启动与找现成工具<br>(project-onboarding.md)"]
    Onboard -->|"控范围 & 压缩状态"| Work["3. 日常开发规范<br>(scope-and-compaction.md)"]
    Work -->|"需要装第三方工具"| Audit["4. 五步安全检查<br>(extension-security-audit.md)"]
    Audit --> Work
    Work -->|"阶段收尾 / 复盘"| Retro["5. 三步复盘与清理规则<br>(retro-funnel.md)"]
    Retro -->|"diff 经用户确认"| Sync["6. 白名单脱敏同步 & Agent Git 署名<br>(memory-sync-and-git.md)"]
    Sync --> Boot
```

## 仓库目录结构

```text
agent-co-evolution-skill/
├── README.md                                         # 英文说明（默认）
├── README_CN.md                                      # 简体中文说明（本文）
├── LICENSE                                           # MIT 开源协议
├── .gitignore
├── .claude-plugin/
│   ├── marketplace.json                              # Claude Code 插件市场索引
│   └── plugin.json                                   # Claude Code 插件元数据清单
├── hooks/
│   └── hooks.json                                    # 可选 SessionStart GitHub 更新自检钩子
└── skills/
    └── agent-co-evolution/
        ├── SKILL.md                                  # 入口技能（符合 agentskills.io 规范）
        ├── references/
        │   ├── bootstrap-interview.md                # 初建个人全局配置：逐题提问与模板
        │   ├── project-onboarding.md                 # 新项目启动：逐题聊需求 + 低成本找现成工具
        │   ├── scope-and-compaction.md               # 日常开发：防需求跑偏与模块化 project-memory 压缩
        │   ├── retro-funnel.md                       # 复盘与维护：只记实测通用经验 + 定期清理冗余规则
        │   ├── extension-security-audit.md           # 安装前安检：第三方 Skill/MCP/Plugin/Hook 五步检查
        │   ├── memory-sync-and-git.md                # 记忆备份：白名单脱敏同步与 Agent Git 署名
        │   ├── platform-adapters.md                  # 跨平台适配：7 大 Agent 路径映射、宿主原生记忆优先与 Hooks 说明
        │   └── skill-blind-review.md                 # 单 Skill 编写、瘦身与上下文隔离独立盲审
        ├── assets/
        │   └── templates/
        │       ├── global-core.md                    # ≤70 行个人全局说明模板
        │       ├── projects-index.md                 # 脱敏过往项目索引模板
        │       ├── standard-engineering/             # 标准工程骨架（AGENT_RULES.md + project-memory/ (SKILL.md.tmpl) + docs/*）
        │       └── remote-ops-kb/                    # 远端运维知识库骨架（含 SKILL.md.tmpl）
        └── scripts/
            ├── check_update.py                       # SessionStart 节流（6 小时）GitHub 更新自检脚本
            └── memory_sync_template.py               # 零依赖 Python 3.10+ 白名单同步、敏感词扫描与还原脚本
```

## 跨 Agent 安装指南

### 一键标准安装（推荐，兼容支持 Agent Skills 的客户端）

```bash
npx skills add Molinzzj/agent-co-evolution-skill
```

### Claude Code / WorkBuddy Code CLI 插件市场安装

```bash
# Claude Code
/plugin marketplace add Molinzzj/agent-co-evolution-skill
/plugin install agent-co-evolution@agent-co-evolution-skill

# WorkBuddy Code CLI（兼容 .claude-plugin/plugin.json 规范）
codebuddy plugin marketplace add Molinzzj/agent-co-evolution-skill
codebuddy plugin install agent-co-evolution@agent-co-evolution-skill
```

### 手动复制安装

将 `skills/agent-co-evolution/` 复制到你使用的 Agent 全局或项目技能目录即可生效（详细路径与可选 Hook 见 [跨平台适配指南](skills/agent-co-evolution/references/platform-adapters.md)，手动触发语法以各客户端实际版本为准）：

| Agent 平台 | 全局 Skills 路径 | 项目级 Skills 路径 | 手动触发方式 |
| :--- | :--- | :--- | :--- |
| **Antigravity** | `~/.gemini/config/skills/agent-co-evolution/` | `<repo>/.agents/skills/agent-co-evolution/` | `/agent-co-evolution` |
| **Claude Code** | `~/.claude/skills/agent-co-evolution/` | `<repo>/.claude/skills/agent-co-evolution/` | `/agent-co-evolution` |
| **OpenAI Codex** | `~/.codex/skills/agent-co-evolution/` | `<repo>/.agents/skills/agent-co-evolution/` | `$agent-co-evolution` |
| **Cursor** | `~/.cursor/skills/agent-co-evolution/` | `<repo>/.cursor/skills/agent-co-evolution/` | `/agent-co-evolution` |
| **Gemini CLI** | `~/.gemini/skills/agent-co-evolution/` | `<repo>/.gemini/skills/agent-co-evolution/` | `/agent-co-evolution` |
| **OpenCode** | `~/.config/opencode/skills/agent-co-evolution/` | `<repo>/.opencode/skills/agent-co-evolution/` | 自动匹配 / Skill 工具 |
| **WorkBuddy (Desktop / CLI)** | Desktop：`~/.workbuddy/skills/agent-co-evolution/`<br>CLI：`~/.codebuddy/skills/agent-co-evolution/` | Desktop：`<repo>/.workbuddy/skills/agent-co-evolution/`<br>CLI：`<repo>/.codebuddy/skills/agent-co-evolution/` | 自动匹配 / `/agent-co-evolution` |

### 手动克隆示例（以 Antigravity 全局为例）

```bash
git clone https://github.com/Molinzzj/agent-co-evolution-skill.git
mkdir -p ~/.gemini/config/skills
cp -r agent-co-evolution-skill/skills/agent-co-evolution ~/.gemini/config/skills/
```

## 常用唤起指令示例

- **从零建一套个人规则和项目索引**：「用 `agent-co-evolution` 逐个问我问题，帮我建好省 Token、安全的个人全局说明和项目索引。」
- **新项目启动引导与找现成工具**：「用 `agent-co-evolution` 启动这个新项目：先聊清目标与技术栈，再帮我搜集并安检可用的 Skill/MCP，最后建好目录。」
- **阶段收尾复盘与提炼经验**：「执行 `agent-co-evolution` 的里程碑复盘，更新 `project-memory/` 状态快照，并评估哪些实测经验值得写进全局。」
- **编写或盲审单个 Skill**：「按 `agent-co-evolution` 的四维度清单和盲审流程，帮我检查并精简 `<skill-path>`。」
- **安装第三方扩展前安检**：「先用 `agent-co-evolution` 的五步安全检查看下 `<仓库地址>`，确认无风险再让我批准安装。」

## 开源协议

[MIT License](LICENSE) © 2026 Molinzzj
