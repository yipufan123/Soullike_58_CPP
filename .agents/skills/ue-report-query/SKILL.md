---
name: ue-report-query
description: UE 项目查询文档、VibeUE 技能、控件、组件、输入、接口和图表，合并场景读取、按依赖批量修改蓝图、记录阶段耗时，处理编辑器互斥、失败取证、风险分级、覆盖缺口、场景选择、增量复查、分段回归、Token 统计和验收时使用。
---

<!-- template-sync: shared -->

按任务只读命中项，保留项目要求的依赖、前置检查与验收。简单查询直接用原入口。

从工程根目录运行 `python -B -X utf8 -m Tools.Unreal.Common.sections Docs/工程自动化.md --match 蓝图` 查标题。改用 `--title 蓝图检查` 读该节及子节。同名用 `--line`，有 next 时用 `--offset` 续读。

| 任务 | 按需读取 | 核对重点 |
| --- | --- | --- |
| 文档、案例与依赖 | [检索](references/lookup.md) | 通用与项目记录分开，标题和包引用回图核实 |
| 链接、技能与案例格式 | [健康检查](references/lookup.md#离线健康检查) | 优先项目专用入口 |
| 插件说明、焦点、控件、组件与输入预检 | [VibeUE](references/vibeue.md) | 核对清单，GetSkills 只取相关子文档 |
| 蓝图基线与交付 | [批量摘要与明细](references/brief.md) | 同阶段一次采集，含折叠图，逐图核对 |
| 多步骤处理与计时 | [批量流程](references/workflow.md) | 合并读取，先查依赖与重建，预演后逐包编译、保存、回读 |
| 写入、切图与 PIE | [互斥](references/guard.md) | 先查占用，同类失败第二次重新取证，第三次停止原方案 |
| 选测与复查 | [影响分析](references/impact.md) | 改前声明图、预检、场景和人工检查，保留必测项，缺覆盖扩大范围 |
| 重复查询 | [会话复用](references/session.md) | 只复用中间分析，高风险禁用，基线和交付重采 |
| 故障与验收 | [回归诊断](references/regression.md) | 先查整体 ID，失败、缺项或待复核不得判通过 |
| 比较开销 | [耗时与 Token](references/metrics.md) | 先核对验收，再按整体 ID 比较同范围耗时与返回量 |
