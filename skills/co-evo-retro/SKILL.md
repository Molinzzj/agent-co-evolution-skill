---
name: co-evo-retro
description: "Capture a reusable lesson after user correction, run milestone retros and rule health checks, or author/blind-review a single Skill. 被纠偏后顺手记规则、阶段复盘清理冗余规则，或编写与独立盲审单个 Skill。"
license: MIT
compatibility: "Works with any Agent Skills client. Health-check script requires Python 3.10+."
metadata:
  author: Molinzzj
  version: "2.0.0"
---

# 纠偏积累、复盘与 Skill 质检 (`co-evo-retro`)

平时零消耗，只在「被纠正习惯」「阶段收尾复盘」「清理臃肿规则」或「写/审单个 Skill」时触发。

## 模式一：纠偏顺手记一句（日常微学习）
当用户明确纠正了可复用的工程习惯、环境坑点或表达偏好时：
1. **先做完手头任务**：别打断当前编码或排障节奏，更不许私自修改全局规则。
2. **结尾顺手附一句候选**：在回复末尾用 1 行问清楚，确认后再写入：
   `顺手记一条？[<目标文件>：<一句话规则>]（确认后再写）`

## 模式二：里程碑复盘与规则体检
1. **先跑客观体检脚本**：
   ```bash
   python scripts/rule_health_check.py --global-rules <path> --skills-dir <dir> --project <repo>
   ```
2. **经验按 3 档分流（只有实测有效的才往上提）**：
   - **第 1 档（项目内）**：项目专属路径/版本/踩坑写进 `project-memory/`，技术取舍写进 `docs/decisions.md`；
   - **第 2 档（跨项目索引）**：更新 `projects-index.md`；同类通用做法写进独立专题文档 `patterns/<topic>.md`（绝不预加载）；
   - **第 3 档（全局规则/Skill）**：必须同时满足 **① 真实任务跑通验证有效** 且 **② 跨 ≥2 个项目通用**；**改前必先给用户看摘要或 diff 确认**，改完提醒用 `co-evo-sync` 脱敏同步。
3. **定期清理老规则**：结合 `rule_health_check.py` 报告删减长期未触发、重复或超行数的规则；若需参考宿主官方更新日志，最多只检索最新 2~3 条判断是否能用原生能力替代老规则。

## 模式三：单 Skill 编写与上下文隔离盲审
只在该场景按需读取 [references/skill-blind-review.md](references/skill-blind-review.md)，按四维度清单整理后交给独立只读子代理（或新开空白会话）做 1 轮盲审，严禁传入主会话历史或作者自评。
