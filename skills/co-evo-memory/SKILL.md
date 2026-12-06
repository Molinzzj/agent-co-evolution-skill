---
name: co-evo-memory
description: "Guard scope when new ideas or technical forks appear, and compact project-memory or session state after substantial changes. 开发中需求跑偏防发散、方案多选收敛，及实质改动或长对话后的项目记忆建档与状态压缩。"
license: MIT
compatibility: "Works with any Agent Skills client. Optional probe script requires Python 3.10+."
metadata:
  author: Molinzzj
  version: "2.0.0"
---

# 范围守卫与项目记忆 (`co-evo-memory`)

直接把边界控制和模块记忆维护写进日常操作，不跑偏、不丢状态、不塞满上下文。

## 一、 范围守卫（Scope Guard）
遇到新需求、顺手重构念头或技术路径分歧时立即执行：
1. **核对边界**：对照 `docs/spec.md` 的 `AC-n`（无 `docs/` 时核对当前记忆快照的目标小节）。
2. **范围外入 Backlog**：无法映射或超出本期的想法，按 `- [YYYY-MM-DD] <描述>（暂缓原因）` 追加到 `docs/spec.md` 的 `## Backlog`（或当前记忆快照的 Backlog 小节），**立即停止擅自实现**。
3. **分歧收敛（≤ 3 方案）**：存在多种实现路线时，列出最多 3 个方案对比表并标出 `★推荐`（改动范围 / 代价 / 风险 / 结论），等用户拍板后再改代码，并把决策追加进 `docs/decisions.md`。
4. **禁止项**：严禁未经许可 `pip/npm install` 新依赖，严禁顺手重构无关模块。

## 二、 项目记忆建档与状态压缩
仅在**老项目首次建档**、**完成实质改动**（新功能、架构/接口/配置变更）或**长会话收尾换窗前**触发（纯问答与微小改动不动文档）。
1. **先探测记忆位置**：不确定当前项目有没有记忆时，运行：
   ```bash
   python scripts/session_probe.py --workspace <repo> --format text
   ```
   - 已有记忆时按返回的入口按需读取，**只读命中的单个 `references/<module>.md`**，严禁全量读取 `references/`。
   - 若老项目还没有任何记忆，按需参考 [references/host-memory-guide.md](references/host-memory-guide.md) 选择原生记忆或用 `co-evo-init` 补建 `project-memory/`（记得把 `project-memory/` 加入 `.gitignore`）。
2. **增量更新（默认）**：
   - 汇总本次真实新建/修改的文件路径及最后一次验证命令的退出码与结果；
   - **只覆写受影响的 `references/<module>.md`** 为最新状态真相，删掉试错过程与作废方案；
   - 覆写 `project-memory/SKILL.md` 顶部快照（严格 **`≤ 40` 行**，兼容旧版 `docs/state.md` `≤ 60` 行），同步更新模块索引表和 `docs/decisions.md`（快照里只留 `ADR-xxx` 编号和一句话结论）。
3. **安全红线**：绝不写入密码、Token、API Key、私钥、真实个人域名、内网/VPN IP 或保密参数；只记 `.env` 路径和变量名。
