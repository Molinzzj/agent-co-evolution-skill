# 宿主原生记忆与老项目建档选型

按项目规模与协作方式选一种主落点，避免维护双份正文：

## 1. 轻量 / 单宿主项目（直接复用宿主原生记忆）
仅在单一客户端开发且不需要按模块拆文档时，直接写宿主内置记忆：
- **Claude Code**：沿用 `CLAUDE.md` 与内置 Auto Memory（`~/.claude/projects/<project>/memory/MEMORY.md`）。
- **WorkBuddy Desktop**：常驻快照覆写 `<repo>/.workbuddy/memory/MEMORY.md`（`≤ 3000` 字符），过程记录追加写入同日 `<repo>/.workbuddy/memory/YYYY-MM-DD.md`。
- **WorkBuddy Code CLI**：沿用 `CODEBUDDY.md`（或 `.codebuddy/CODEBUDDY.md`）与内置 Auto Memory（`~/.codebuddy/memories/<project-id>/MEMORY.md`）。

## 2. 中大型多模块工程 / 跨客户端协作
采用 `<project-skills-dir>/project-memory/SKILL.md`（`≤ 40` 行快照）+ 按模块拆分的 `references/<module>.md`。若同时使用宿主原生记忆，只在原生入口放 1 行指针指向主记忆，正文只保留一份。

## 3. 老项目首次补建流程
1. **只扫描顶层骨架**：只看顶层目录、入口文件、现有项目规则或 `docs/`（严禁通读全仓源码）。
2. **确认模块拆分**：列出拟建模块清单（通常 2~5 个）经用户确认后落盘，并把 `<project-skills-dir>/project-memory/` 加入 `.gitignore`。
3. **旧版迁移**：若已有 `docs/state.md` 且用户同意迁移，合入 `project-memory/SKILL.md` 后归档或删除旧文件。
4. **极简原则**：未铺设 `docs/` 的项目，Backlog 与关键决策直接记入当前生效的记忆快照对应小节，不强行新建额外目录。
