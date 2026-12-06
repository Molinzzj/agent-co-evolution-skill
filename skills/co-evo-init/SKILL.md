---
name: co-evo-init
description: "Bootstrap <=70-line personal global rules & project index, or initialize a new project workspace with rules, project-memory skeleton, and low-cost tool lookup. 初建极简个人全局说明与项目索引，或新项目目录启动引导与脚手架生成。"
license: MIT
compatibility: "Works with any Agent Skills client (Antigravity, Claude Code, Codex, Cursor, Gemini CLI, OpenCode, WorkBuddy). Optional scaffold script requires Python 3.10+."
metadata:
  author: Molinzzj
  version: "2.0.0"
---

# 初始化与项目脚手架 (`co-evo-init`)

用「先探现状 + 默认草案确认」替代冗长多轮问卷，快速建好个人全局说明或新项目工程骨架。

## 核心规则
1. **防打扰快速分流**：若用户明确说「只是临时测试 / 从简」，立即跳过引导直接干活，并提示可建 `.agent-no-init` 免打扰标记。
2. **先探后提，一轮拍板**：动手前先只读探测宿主全局配置或当前目录结构（环境、语言、宿主客户端），能看出来的绝不问；直接给出一套带 `★推荐` 默认值的精简方案，让用户只改不对的地方或直接确认。
3. **默认最小作用域**：项目专属规则、`project-memory/` 与 MCP 配置只装进当前项目目录，不污染全局。

## 模式 A：初始化个人全局规则与项目索引
1. 只读检查宿主全局配置目录，确认已有规则/技能，参考 [global-core.md](assets/templates/global-core.md) 生成定制化全局规则（严格 `≤ 70` 行）和脱敏的 [projects-index.md](assets/templates/projects-index.md)。
2. 展示拟建清单与规则摘要，经用户确认后再落盘。

## 模式 B：新项目启动引导与脚手架生成
1. **一轮对齐需求**：按现况预填默认值，确认 4 项关键信息——① 项目目标与交付形态；② 技术栈与虚拟环境；③ 是否涉及保密/NDA；④ 轻量（仅单规则或宿主原生记忆）还是标准工程（规则 + `project-memory/` + `docs/`）。
2. **低成本找现成工具（三步过滤）**：
   - 先查本地 `projects-index.md` 与已装但关闭的领域插件（0 成本）；
   - 再查当前宿主官方插件/技能目录（1 次检索）；
   - 如需搜开源社区，最多 2 次精准检索（优先放进轻量子代理），只带回 `≤ 30` 行候选表。
   - **安全红线**：用户勾选第三方扩展后，必须先转由 `co-evo-audit` 安检并获批准才可安装。
3. **确定性建骨架（用脚本，不手拼）**：
   - 先跑预览确认拟创建文件与 `.gitignore` 合并项：
     ```bash
     python scripts/scaffold_project.py --target <repo> --name <project> --host <host> --modules <m1,m2> --dry-run
     ```
   - 展示目录预览、规则要点（`≤ 100` 行）及候选工具表，用户拍板后去掉 `--dry-run`（可加 `--projects-index <path>` 顺手追加脱敏索引）。
   - 多平台路径或可选 `SessionStart` 钩子配置按需查看 [references/platform-adapters.md](references/platform-adapters.md)。

## 交付检查
- 个人全局说明 `≤ 70` 行、项目规则 `≤ 100` 行、零明文凭据；报告按「已实测通过 / 未验证项 / 风险与待确认」输出。
