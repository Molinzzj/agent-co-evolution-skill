# `<项目名称>` — 工程工作规范

> 简述项目目标、核心运行环境与不可逾越的边界（保持全文 `≤ 100` 行）。

## 1. 会话启动与按需读取
1. 涉及本项目开发、排障或架构确认时，**先按需读取 `<project-skills-dir>/project-memory/SKILL.md`**（如 `.agents/skills/`、`.claude/skills/`、`.codebuddy/skills/` 或 `.workbuddy/skills/`）获取当前状态快照与模块索引表（若宿主打通了原生工作区记忆，如 WorkBuddy `.workbuddy/memory/MEMORY.md`，优先读原生位置）。
2. 严格按模块索引表**只读取本次任务命中的单个 `references/<module>.md`**，严禁一次性全量读取 `references/` 目录。
3. 核对需求边界时读取 `docs/spec.md`；遇到范围变化或里程碑收尾时，按 `agent-co-evolution` 的 Scope Guard / Context Compaction 规范执行。

## 2. 目录地图
- `src/`：核心源码
- `tests/`：离线单元测试与集成校验
- `scripts/`：自动化自检与工具脚本
- `<project-skills-dir>/project-memory/`：项目本地记忆（状态快照 + 按需模块档案，默认写入 `.gitignore` 仅本机留存）
- `docs/`：`spec.md`（验收标准）、`decisions.md`（ADR 决策）

## 3. 项目专属约束与安全红线
- **运行环境**：`<Conda / venv / Node 版本与隔离要求>`
- **安全/保密边界**：`<零明文凭证 / 只读归档目录 / 禁止自动执行的危险命令>`
- **事实核查**：所有外部参数与接口以实际读取或实测输出为准，存疑标 `[待确认]`。

## 4. 完成定义（DoD）
- 核心验收项全部满足 + 验证命令（如 `<测试/自检命令>`）实测通过。
- 凡涉及**实质改动**（新功能、架构/接口/配置变更或阶段收尾），顺手同步更新对应 `references/<module>.md` 与 `project-memory/SKILL.md` 状态快照（纯问答与微小改动不动文档）。
