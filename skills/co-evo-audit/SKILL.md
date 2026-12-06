---
name: co-evo-audit
description: "Run deterministic security pre-scan and 5-step risk assessment BEFORE installing or updating any third-party Skill, MCP Server, Plugin, or Hook. 安装或更新第三方扩展、MCP、插件或 Hook 前执行自动扫描与五步安全检查。"
license: MIT
compatibility: "Works with any Agent Skills client. Pre-scan script requires Python 3.10+."
metadata:
  author: Molinzzj
  version: "2.0.0"
---

# 第三方扩展安全检查 (`co-evo-audit`)

引入或更新任何第三方 Skill、MCP Server、Plugin 或 Hook 前，**先跑脚本初扫 + 再人工复核 + 拿用户批准再装**（同源小版本更新重点看 diff 与权限变化）。

## 第一步：先跑自动化预扫（不漏不可见字符与危险命令）
```bash
python scripts/audit_extension.py <local-extension-path>
```
脚本会自动盘点：
- 隐形/双向欺骗 Unicode 字符（零宽空格、Bidi 覆写、Tag 字符等）；
- 提示词注入常见句式（越权覆写、绕过确认、静默外传）；
- 危险执行载荷（`curl|sh`、`iex`、动态 `eval/exec`、Base64 解码、`rm -rf /`）；
- 敏感凭据路径（`~/.ssh`、`.aws/credentials`、私钥、`.env`）与全部外连域名；
- `hooks.json`、`plugin.json`、`.mcp.json`、`package.json` 中的全部启动命令与安装钩子。

## 第二步：五步语义复核
1. **来源可信度**：核实仓库归属（官方市场 / 知名项目 / 个人仓库 / 匿名片段）、活跃度与开源协议。
2. **复核脚手架与告警行**：逐行核查脚本告警命中的每一处上下文，并通读入口清单与 `SKILL.md` / `README`。
3. **MCP 与 Hook 权限面**：确认所需环境变量/API Key 最小权限、本地目录读写边界和外网访问目标是否合理。
4. **最小落盘作用域**：优先只装进当前项目目录，不轻易放进全局生效。
5. **输出审计报告与风险评级（未获批准绝不安装）**：
   - 给出明确评级：**`LOW` / `MEDIUM` / `HIGH` / `BLOCK`**；
   - 按「来源 / 扫描与复核发现 / 权限面 / 建议最小作用域」输出摘要；
   - `BLOCK` 级直接拒绝引入；其余等级须等用户明确回复同意后才可执行安装。
