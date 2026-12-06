# `<运维工作区名称>` 运维工作区规则

## 1. 执行拓扑与边界
- **本地工作区操作**：规则文件及 `<project-skills-dir>/ops-guide/`（如 `.agents/skills/ops-guide/`）位于本地工作区，使用本地文件工具读写。
- **远端操作**：所有服务器查询与变更必须通过 `ssh <host-alias> "<命令>"` 执行（在 Windows PowerShell 下执行含 `$` 或多行命令时，改用 `Get-Content -Raw .\script.sh | ssh <host-alias> "tr -d '\r' | bash -s"` 传入）。
- **权限兜底**：需要提权前先用 `ssh <host-alias> "sudo -n true"` 探测，无免密则把完整 `sudo` 命令交给用户手动执行，严禁后台阻塞。

## 2. 技能路由（按需读取）
- 涉及系统运维、容器或存储变更时，**先激活 `ops-guide` Skill**，并严格按服务索引表**仅按需读取本次涉及的单个 `references/<服务名>.md`**。
- 套用本模板建项目时，请将 `skills/ops-guide/SKILL.md.tmpl` 复制到 `<project-skills-dir>/ops-guide/SKILL.md`，并将 `references/_template.md` 复制为具体 `<服务名>.md`。

## 3. 高危操作红线与文档同步更新
- **防误删与防失联**：修改系统、网络、防火墙或存储挂载前先备份、确认挂载点状态（如 `mountpoint`/非空目录）并展示 diff；网络/防火墙重载交由用户确认生效。
- **零明文原则**：本地文档与对话严禁写入密码、Token 或私钥，仅记录远端 `.env` 路径与变量名。
- **双向同步**：任何实际配置或端口变更完成后，同步更新对应 `references/<服务名>.md` 与总索引表。
