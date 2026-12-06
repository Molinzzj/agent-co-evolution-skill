# 模块六：白名单脱敏记忆备份与 Agent Git 归属规范

## 一、 为什么不能直接对 `~/.<agent>` 执行 `git init`

宿主全局配置目录（如 `~/.gemini`、`~/.claude`、`~/.codebuddy`、`~/.workbuddy`）通常混杂运行状态缓存、授权记录、第三方插件与系统密钥。直接把整个目录纳管进 Git 极易导致密钥误传或冲突；正确做法是采用**「独立镜像仓库 + 显式白名单同步 + 本地黑名单扫描」**：

1. **运行时保持原生路径**：规则与技能继续留在各 Agent 原生目录，确保 100% 稳定加载，不依赖容易受系统权限限制的跨盘软链接。
2. **独立镜像仓**：在独立文件夹维护 Git 仓库（镜像白名单中的核心规则、通用技能、项目索引与模板）。
3. **本地黑名单绝不上云**：把个人真实域名、设备 IP、保密项目代号等专属敏感词写入已被 `.gitignore` 忽略的 `.sync-denylist.local`，由同步脚本在本地动态读取校验。
4. **多维阻断扫描**：推送前自动运行 [memory_sync_template.py](../scripts/memory_sync_template.py) `scan`，覆盖常见 Token 前缀（含 `sk-proj-` / `sk-ant-` 等）、私钥头、私有网段 IP（`10/8`、`172.16/12`、`192.168/16`、Tailscale CGNAT 与本地 IPv6）、明文密码赋值及本地黑名单；输出**只报文件名与行号**，绝不回显敏感原文。
5. **推送前人工确认**：确认扫描零命中并查看脚本输出的 `git status --short` 与 `git diff --stat` 后，经用户确认才执行 `git push`（首次可用 `sync --dry-run` 预览）。

## 二、 不污染用户配置的 Agent Git 提交归属

为确保 GitHub 提交历史一眼能分清哪些提交由 AI Agent 代劳、同时**绝不修改用户自己的全局 `git config`**：

- **严禁**执行 `git config --global user.name` 或 `user.email` 将用户本机全局身份改为 Agent。
- 每次由 Agent 执行 `git commit` 时，通过命令行 `-c` 参数按次注入独立 Agent 署名，并在提交正文中通过 `Co-authored-by` 关联用户以保留审批溯源：

```bash
git -c user.name="<Agent-Display-Name>" \
    -c user.email="<agent-noreply@users.noreply.github.com>" \
    commit -m "<type>: <subject>" \
    -m "Co-authored-by: <User-Handle> <<github-id>+<User-Handle>@users.noreply.github.com>"
```

*(提示：若项目或组织要求纯 Agent 单作者不加协同作者，去掉第二个 `-m` 参数即可。)*
