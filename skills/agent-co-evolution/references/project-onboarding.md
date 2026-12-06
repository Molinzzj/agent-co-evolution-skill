# 模块二：新项目启动引导与低成本找现成工具

当用户在一个全新空目录（或刚建好的最小仓库）启动首次对话，或手动要求初始化/补齐某个项目文档时执行。

## 快速分流（防打扰）
- 若用户首句明确表示「只是临时测试 / 从简」，**停止深聊**：直接回答当前问题或只建极简规则，必要时提醒可创建 `.agent-no-init` 标记避免下次再弹窗提示。

## 阶段一：逐题聊清需求
每次只问一个问题（将推荐选项置顶并标 `★推荐`），逐一确认：
1. **项目目标与产出形式**：核心解决什么问题、最后交付什么（CLI / Web / 固件 / 库 / 运维知识库）？
2. **技术栈与环境隔离**：语言、虚拟环境（Conda / venv / Docker / Node）与目标运行平台？
3. **安全与保密边界**：是否涉及工作 NDA、硬件保密参数或敏感凭据？（决定是否启用严格防猜测与脱敏隔离）
4. **文档复杂度档位**：轻量工具（单规则文件或仅用宿主原生记忆）还是标准工程（规则 + `<project-skills-dir>/project-memory/` + `docs/{spec,decisions}.md` + 自检脚本）？（若宿主已有原生记忆且无跨客户端共读需求，见 [platform-adapters.md](platform-adapters.md)「宿主原生记忆优先」直接用原生位置）

## 阶段二：低成本找现成工具（三步过滤，不撑爆主上下文）

1. **第 1 步：查本地已有经验（0 成本）**
   - 读取用户的过往项目索引 `projects-index.md` 和已有专题文档，看看有没有可复用的架构或脚本；检查本机已装但默认关闭的领域插件/技能包（比如硬件项目提示开启对应 PCB/嵌入式技能）。
2. **第 2 步：查官方插件与平台机制**
   - 先查当前 Agent 宿主的官方插件/技能目录（1 次精准检索）；
   - 如果要看宿主平台有没有推出更省事的新原生能力，先看本地时间戳缓存（建议 **14 天冷却窗口**），过期或没有缓存才去拉官方索引页。
3. **第 3 步：开源社区 / GitHub 精简搜索（控制上下文开销）**
   - 最多只跑 **2 次**高精准搜索找匹配的开源 MCP Server 或社区 Skills；
   - 如果宿主支持轻量子代理（subagent），优先放进子代理里去搜；只允许向主对话带回 **≤ 30 行的简明候选表**（名称 / 来源 / 解决什么问题 / 建议安装位置），绝不把整篇 README 或大段源码贴回主上下文。

## 阶段三：方案预览 + 选定项安全检查
1. 一次性给用户看完整方案：拟建目录树 + 项目规则文件要点（≤ 100 行）+ 候选工具及建议安装位置对照表。
2. **先选再细查（省 Token 又安全）**：**只针对用户明确勾选的第三方/社区扩展**，再去读它的源码/清单并按 [extension-security-audit.md](extension-security-audit.md) 跑五步安全检查；没拿到用户最终批准绝不安装。

## 阶段四：最小作用域一键建好目录
1. **默认装进项目本地，别污染全局**：项目专属规则、Skills 与 MCP 配置默认放进当前项目目录（如 `.agents/`、`.claude/`、`.workbuddy/` 或 `.codebuddy/`，别的项目 **0 Token 消耗**）；只有多个项目都能用得上的大型领域工具库，才打包成默认关闭的全局包。WorkBuddy 下 `<project-skills-dir>` 对应 Desktop 的 `<repo>/.workbuddy/skills/` 或 CLI 的 `<repo>/.codebuddy/skills/`；单宿主且未要求建工程骨架时，记忆直接用原生位置，不套 `project-memory` 模板（判定见 [platform-adapters.md](platform-adapters.md)）。
2. 按项目类型套用 [standard-engineering](../assets/templates/standard-engineering/AGENT_RULES.md) 或 [remote-ops-kb](../assets/templates/remote-ops-kb/AGENT_RULES.md) 模板（`<project-skills-dir>` 对应路径见 [platform-adapters.md](platform-adapters.md)）：
   - 若套用 `standard-engineering` 且需跨客户端共享记忆，将 `skills/project-memory/SKILL.md.tmpl` 复制为 `<project-skills-dir>/project-memory/SKILL.md`，将 `references/_template.md` 保持原名复制并按实际模块复制为 `references/<module>.md`（同步更新索引表链接），再把 [gitignore.template](../assets/templates/standard-engineering/gitignore.template) 合并进目标项目 `.gitignore`（确保 `project-memory/` 及仅本机留存的原生工作区记忆默认不上库）；若仅在 WorkBuddy 单宿主内运行，也可仅合并 `.gitignore` 并直接写原生记忆，不必多建一套 `project-memory/`；
   - 若套用 `remote-ops-kb`，同样将 `skills/ops-guide/SKILL.md.tmpl` 复制为 `<project-skills-dir>/ops-guide/SKILL.md`，并复制 `references/_template.md` 按实际服务建档（同步更新索引表链接）。
3. 在用户的 `projects-index.md` 里追加一条**严格脱敏**的项目索引记录。
