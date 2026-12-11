[English](README.md) | **简体中文**

# Agent Co-Evolution（`agent-co-evolution` v3.0）

**让你的协作习惯、跨项目经验、个人成长笔记和项目记忆彻底脱离单一 AI 厂商——换任何 AI 都能直接接着干活；未来出现比 Skill、MCP 更强的新能力时，也能在不丢任何知识的前提下安全升级。**

原生支持 **Antigravity、Claude Code、OpenAI Codex、Cursor、DeepSeek Harness（DSH）、Gemini CLI、OpenCode、WorkBuddy（Desktop / CLI）**。纯 Python 3.10+ 零外部依赖、零后台常驻服务、默认不写明文凭据。

## 适用场景与边界

- **很适合用**：日常在 **2 个及以上 AI 编程工具**间切换、希望把个人习惯与跨项目经验安全投影到各宿主原生规则里，或者需要给多模块项目做跨会话记忆。
- **不建议硬上**：只固定用 1 个客户端做小项目的，直接用宿主自带记忆（或建项目时加 `--native-memory`）更轻快；团队协作仓请保留默认 `.gitignore`（不把 `.co-evo/state.md` 提进公共分支），避免多人频繁解合并冲突。
- **格式稳定承诺**：v3.x 整个大版本周期冻结 `schema_version: "3.0"` 目录与文件格式，后续只做向后兼容的修补与增强，见 [CHANGELOG.md](CHANGELOG.md)。

## v3.0 的 5 项根本升级

1. **把「知识本体」和「当前载体」彻底拆开（`~/.co-evo/` 与 `<repo>/.co-evo/`）**：个人习惯、跨项目解法、人类成长笔记和项目状态统一存在中立的纯文本目录里（带 `schema_version: "3.0"`），不再锁进单一厂商隐藏目录，也不再把项目记忆伪装成 `SKILL.md`。
2. **一键检测并投影到本机全部 AI 宿主**：`brain_engine.py project --hosts auto` 自动发现本机已装的 AI 工具，把精炼的 `profile.md`（`≤ 50` 行）编译进每个宿主的非破坏性托管块（`<!-- co-evo:managed:start v3.0 --> ... <!-- co-evo:managed:end -->`），不覆盖你原本写的规则，也不用 Windows 容易报错的符号链接。换一个 AI 打开，第一轮对话就已经认识你。
3. **真正的人机双向成长模型**：除了记录 AI 该怎么配合你，还新增带轻量索引的跨项目解法库（`patterns/`，按需检索不预加载）以及克制的人类成长指南（`growth/compass.md` + `growth/log.md`：记录你已掌握的思维模型、常踩的决策盲区和关注领域，干活时用熟悉概念类比，复盘时看得见进步）。
4. **面向未来新范式的进化机制（`co-evo-evolve`）**：在 `capabilities/registry.json` 里明确区分「长期不变的目标」和「当前阶段的权宜载体」。能力雷达按 14 天节流检查官方源和本地宿主新能力，遇到比 Skill / MCP 更强的新方案时，先走 `co-evo-audit` 安检再跑 5 维客观评估，通过后生成带自动回滚快照的迁移提案，经你拍板后只升级适配层、零损保留全部知识。
5. **两层渐进体验（新手开箱无感，进阶按需启用）**：新项目默认 `light` 档（只有 `.co-evo/` + 宿主薄指针，不塞多余文档）；需要严谨工程治理时再按需开启 `standard` 档（`docs/spec.md`、ADR、范围守卫、安全审计、Skill 盲审、私有 Git 备份）。

## 2 分钟上手

### 1. 安装
```bash
# 跨平台一键标准安装（推荐）
npx skills add Molinzzj/agent-co-evolution-skill
```

或通过插件市场安装（自动启用 `SessionStart` 钩子）：
```bash
# Claude Code
/plugin marketplace add Molinzzj/agent-co-evolution-skill
/plugin install agent-co-evolution@agent-co-evolution-skill

# WorkBuddy Code CLI
codebuddy plugin marketplace add Molinzzj/agent-co-evolution-skill
codebuddy plugin install agent-co-evolution@agent-co-evolution-skill
```

> **DeepSeek Harness（DSH）**：DSH 的用户级 skills 目录是 `~/.dsh/skills/`，项目级是 `<repo>/.dsh/skills/`。把 `skills/co-evo-*` 每个目录按 `<name>/SKILL.md` 平铺放进去（别把整个仓库嵌套进去）。之后 `project --hosts auto` 会把托管块写进 `$DSH_HOME/AGENTS.md`（默认 `~/.dsh/AGENTS.md`）。

### 2. 一次初始化，同步到本机全部 AI
直接跟你的 AI 说一句：
> 「帮我初始化 `~/.co-evo/` 个人大脑，检测本机装了哪些 AI 工具，并把我的协作习惯投影过去。」

也可以直接运行脚本（首次修改你原有的宿主规则文件前会自动保留原 CRLF/LF 行尾并在 `~/.co-evo/backups/` 留一份原样备份）：
```bash
python skills/co-evo-sync/scripts/brain_engine.py detect
python skills/co-evo-sync/scripts/brain_engine.py init --env "Windows 11 / PowerShell / Python"
python skills/co-evo-sync/scripts/brain_engine.py project --hosts auto
```
*（如果 `init` 没带 `--env`，请先编辑 `~/.co-evo/profile.md` 填掉 `<OS / Shell / primary tools or domains>` 占位符再投影，避免把空白模板写进全局规则；测试试用可加 `--allow-placeholders`。）*

### 3. 从 v2.0 无损升级（自带一键回滚）
旧版 v2.0 的 `project-memory/SKILL.md` 和 `docs/state.md` 依然开箱可读；想升级到跨 AI 通用的 `.co-evo/` 只需两行命令：
```bash
python skills/co-evo-evolve/scripts/migrate_brain.py migrate-project --workspace <repo> --dry-run
python skills/co-evo-evolve/scripts/migrate_brain.py migrate-project --workspace <repo>
```

### 4. 怎么看输出（预览 vs 真写）
所有脚本统一按「动词 + 固定列 + 细节」打印，`--dry-run` 只改前缀，不改措辞：

```text
CREATED  ~/.claude/CLAUDE.md (claude)
[DRY-RUN] CREATED  ~/.claude/CLAUDE.md (claude)
```

`--json` 返回同样的字符串但不带前缀，另有顶层 `dry_run` 字段——消费方读字段，不用去剥前缀。

**WorkBuddy Desktop 属于「只读引用」宿主**：它的 `MEMORY.md` 归宿主所有、宿主自己会重写，所以 `project` 只输出 `REFERENCE  ~/.co-evo/profile.md`，不往里写。个人画像照样能到 agent 手里——`SessionStart` hook 会把这份规范文件的路径说清楚，按需读取。

## 6 个核心技能一览

| Skill | 定位分层 | 职责范围 | 确定性脚本 |
| :--- | :--- | :--- | :--- |
| [co-evo-init](skills/co-evo-init/SKILL.md) | 核心开箱 | 初始化 `~/.co-evo/` 并自动投影多宿主，或用 `light`/`standard` 档建 `<repo>/.co-evo/` 骨架 | [scaffold_project.py](skills/co-evo-init/scripts/scaffold_project.py) |
| [co-evo-memory](skills/co-evo-memory/SKILL.md) | 核心 + 按需 | 探测与增量刷新 `.co-evo/` 项目记忆、按需查跨项目解法库，以及可选范围守卫 | [session_probe.py](skills/co-evo-memory/scripts/session_probe.py) |
| [co-evo-retro](skills/co-evo-retro/SKILL.md) | 核心 + 按需 | 做完活后 1 行轻量记录到 `~/.co-evo/`、人机双向复盘与健康体检、单 Skill 独立盲审 | [rule_health_check.py](skills/co-evo-retro/scripts/rule_health_check.py) |
| [co-evo-evolve](skills/co-evo-evolve/SKILL.md) | 自我进化 | 能力雷达探测、5 维客观评估超越 Skill/MCP 的新能力，及带自动回滚快照的无损迁移 | [capability_radar.py](skills/co-evo-evolve/scripts/capability_radar.py)、[migrate_brain.py](skills/co-evo-evolve/scripts/migrate_brain.py) |
| [co-evo-audit](skills/co-evo-audit/SKILL.md) | 安全防线 | 引入第三方 Skill / MCP / Plugin / Hook / 新适配器前的自动预扫与五步风险审查 | [audit_extension.py](skills/co-evo-audit/scripts/audit_extension.py) |
| [co-evo-sync](skills/co-evo-sync/SKILL.md) | 核心 + 按需 | 本机全宿主投影引擎、`~/.co-evo/` 脱敏私有 Git 备份与换机还原、独立 Agent Git 署名 | [brain_engine.py](skills/co-evo-sync/scripts/brain_engine.py)、[memory_sync_template.py](skills/co-evo-sync/scripts/memory_sync_template.py)、[check_update.py](skills/co-evo-sync/scripts/check_update.py) |

## 中立知识底座结构

```text
~/.co-evo/                                # 个人大脑（载体无关唯一源头）
├── manifest.json                         # Schema v3.0 元数据与投影哈希
├── profile.md                            # <= 50 行：自动编译进本机所有 AI 宿主托管块
├── patterns/
│   ├── index.json                        # 跨项目解法轻量索引（不预加载正文）
│   └── <pattern-id>.md                   # 按需读取的通用踩坑与解法
├── growth/
│   ├── compass.md                        # <= 50 行：思维模型、常见盲区、当前成长重点
│   └── log.md                            # 精简成长节点记录
├── projects/index.md                     # 脱敏跨项目索引表
├── capabilities/registry.json            # 长期意图 -> 当前载体 -> 淘汰升级条件
└── backups/<timestamp>/                  # 每次升级前自动生成的回滚快照
```

8 大 AI 宿主投影路径表与可选 `SessionStart` 钩子接入说明见：[跨 Agent 宿主投影指南](skills/co-evo-init/references/platform-adapters.md)。

## 离线自动化自检

```bash
python -m unittest discover -s tests -v
```

## 开源协议

[MIT License](LICENSE) © 2026 Molinzzj
