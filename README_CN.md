[English](README.md) | **简体中文**

# Agent Co-Evolution Skill (`agent-co-evolution` v2.0)

一套**跨 Agent 通用、主动感知上下文、省 Token、安全防泄露优先的「人机共同成长」技能组**，适用于 **Antigravity、Claude Code、OpenAI Codex、Cursor、Gemini CLI、OpenCode、WorkBuddy** 等支持开放 Agent Skills 规范的 AI 编程助手。

## v2.0 做了哪些关键升级

1. **从 1 个大手册拆成 5 个单一职责小 Skill**：每个 Skill 的 `description` 精确聚焦自己的触发场景，日常聊到对应场景时更容易被宿主自动命中，不再需要人每次手动点名。
2. **补齐实时环境感知层（`SessionStart` Hook）**：开新会话自动识别「空/近空目录待建档」或「已有 `project-memory/` / 原生记忆指针 + Git 摘要」，同时每 6 小时节流检查 GitHub 更新。
3. **机械动作交给确定性 Python 脚本**：建骨架、探测记忆入口、查规则健康度、扩展安全初扫、白名单脱敏同步全部提供零依赖 Python 3.10+ 脚本，减少模型手拼漏步。
4. **先探现状给默认方案 + 纠偏顺手记一笔**：初始化不再一轮一轮盘问，而是先探现状给推荐草案让你微调；平时纠正 Agent 一句习惯时，它会做完当前活后顺手问一句要不要记下来。

## 5 个技能一览

| Skill | 触发场景 | 内置脚本 / 模板 |
| :--- | :--- | :--- |
| [co-evo-init](skills/co-evo-init/SKILL.md) | 初建 `≤70` 行个人全局规则与项目索引，或新项目启动引导与建骨架 | [scaffold_project.py](skills/co-evo-init/scripts/scaffold_project.py)、项目骨架模板 |
| [co-evo-memory](skills/co-evo-memory/SKILL.md) | 需求跑偏防发散、方案多选收敛、老项目建档与实质改动后压缩状态 | [session_probe.py](skills/co-evo-memory/scripts/session_probe.py) |
| [co-evo-retro](skills/co-evo-retro/SKILL.md) | 被纠偏后顺手记规则、里程碑复盘、清理臃肿规则及单 Skill 盲审 | [rule_health_check.py](skills/co-evo-retro/scripts/rule_health_check.py) |
| [co-evo-audit](skills/co-evo-audit/SKILL.md) | 安装或更新第三方 Skill / MCP / Plugin / Hook 前的自动初扫与五步审查 | [audit_extension.py](skills/co-evo-audit/scripts/audit_extension.py) |
| [co-evo-sync](skills/co-evo-sync/SKILL.md) | 独立镜像仓白名单脱敏同步、换机还原、独立 Agent Git 署名与更新检查 | [memory_sync_template.py](skills/co-evo-sync/scripts/memory_sync_template.py)、[check_update.py](skills/co-evo-sync/scripts/check_update.py) |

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
│   ├── hooks.json                                    # SessionStart 统一钩子配置
│   └── session_start.py                              # 工作区/记忆探测 + 6h 节流更新检查
└── skills/
    ├── co-evo-init/                                  # 个人全局规则初始化 + 新项目脚手架
    ├── co-evo-memory/                                # 范围守卫 + 模块化项目记忆与状态探针
    ├── co-evo-retro/                                 # 纠偏微学习 + 复盘体检 + 单 Skill 盲审
    ├── co-evo-audit/                                 # 第三方扩展安全初扫与五步审查
    └── co-evo-sync/                                  # 白名单脱敏同步 + Agent Git 署名
```

## 跨 Agent 安装指南

### 一键标准安装（推荐，支持 Agent Skills 的客户端）

```bash
npx skills add Molinzzj/agent-co-evolution-skill
```

### Claude Code / WorkBuddy Code CLI 插件市场安装（自动带 Hook）

```bash
# Claude Code
/plugin marketplace add Molinzzj/agent-co-evolution-skill
/plugin install agent-co-evolution@agent-co-evolution-skill

# WorkBuddy Code CLI（兼容 .claude-plugin/plugin.json 规范）
codebuddy plugin marketplace add Molinzzj/agent-co-evolution-skill
codebuddy plugin install agent-co-evolution@agent-co-evolution-skill
```

### 手动复制安装

将 `skills/co-evo-*` 复制到对应客户端的全局或项目技能目录（完整路径表与手动接入 `hooks/session_start.py` 方法见 [跨平台适配指南](skills/co-evo-init/references/platform-adapters.md)）：

| Agent 平台 | 全局 Skills 路径 | 项目级 Skills 路径 |
| :--- | :--- | :--- |
| **Antigravity** | `~/.gemini/config/skills/co-evo-*/` | `<repo>/.agents/skills/co-evo-*/` |
| **Claude Code** | `~/.claude/skills/co-evo-*/` | `<repo>/.claude/skills/co-evo-*/` |
| **OpenAI Codex** | `~/.codex/skills/co-evo-*/` | `<repo>/.agents/skills/co-evo-*/` |
| **Cursor** | `~/.cursor/skills/co-evo-*/` | `<repo>/.cursor/skills/co-evo-*/` |
| **Gemini CLI** | `~/.gemini/skills/co-evo-*/` | `<repo>/.gemini/skills/co-evo-*/` |
| **OpenCode** | `~/.config/opencode/skills/co-evo-*/` | `<repo>/.opencode/skills/co-evo-*/` |
| **WorkBuddy (Desktop / CLI)** | Desktop：`~/.workbuddy/skills/co-evo-*/`<br>CLI：`~/.codebuddy/skills/co-evo-*/` | Desktop：`<repo>/.workbuddy/skills/co-evo-*/`<br>CLI：`<repo>/.codebuddy/skills/co-evo-*/` |

## 日常自然用法示例

- **建全局规则或新项目**：「帮我初始化这个新项目，先看现状给个默认方案，再用脚本建好骨架。」
- **开发中防跑偏 / 收尾更新记忆**：「先把范围外的新想法记进 Backlog；刚才那几个模块改完了，帮我刷新一下项目记忆。」
- **平时顺手记教训**：「以后跑测试都用项目里的 venv，别直接用系统 Python。」（做完活后会自动问要不要顺手记进规则）
- **装第三方工具前先安检**：「帮我先扫一遍 `<本地或仓库目录>` 看看有没有风险，确认安全再装。」
- **规则体检与脱敏备份**：「帮我体检下全局规则和这些 Skills 有没有太长或撞车，然后脱敏同步到备份仓。」

## 开源协议

[MIT License](LICENSE) © 2026 Molinzzj
