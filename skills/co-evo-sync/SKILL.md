---
name: co-evo-sync
description: "Back up sanitized personal rules/skills to a Git mirror repo, restore on a new machine, commit with separate Agent Git attribution, or check plugin updates. 个人规则白名单脱敏同步备份到 Git、换机还原、独立 Agent Git 提交署名及插件更新检查。"
license: MIT
compatibility: "Works with any Agent Skills client. Scripts require Python 3.10+ and Git."
metadata:
  author: Molinzzj
  version: "2.0.0"
---

# 脱敏备份同步与 Agent Git 署名 (`co-evo-sync`)

绝不在 `~/.<agent>` 原生配置目录里直接 `git init`；始终用「**独立镜像仓 + 显式白名单 + 本地黑名单扫描**」，并在代提交时使用独立 Agent 署名。

## 一、 白名单脱敏同步与换机还原
1. **首次初始化镜像仓配置**：
   ```bash
   python scripts/memory_sync_template.py init-config --dir <mirror-repo>
   ```
   把个人真实域名、设备 IP、保密项目代号写入已被 `.gitignore` 忽略的 `.sync-denylist.local`。
2. **日常同步与推仓前必扫**：
   - 预览：`python scripts/memory_sync_template.py sync --config <mirror-repo>/sync_config.json --dry-run`
   - 正式同步：`python scripts/memory_sync_template.py sync --config <mirror-repo>/sync_config.json`
   - 推送前安检（退出码必须为 `0`；只报文件与行号，不回显原文）：
     ```bash
     python scripts/memory_sync_template.py scan --config <mirror-repo>/sync_config.json
     ```
   - 展示 `git status --short` 与 `git diff --stat`，**等用户确认后再 `git push`**。
3. **换机还原**：`python scripts/memory_sync_template.py restore --config <mirror-repo>/sync_config.json`。

## 二、 不污染用户配置的 Agent Git 署名
严禁修改用户的全局 `git config user.name` / `user.email`。代提交时按次通过 `-c` 注入：
```bash
git -c user.name="<Agent-Display-Name>" \
    -c user.email="<agent-noreply@users.noreply.github.com>" \
    commit -m "<type>: <subject>" \
    -m "Co-authored-by: <User-Handle> <<github-id>+<User-Handle>@users.noreply.github.com>"
```

## 三、 手动检查更新
```bash
python scripts/check_update.py --force --format text
```
