# 影响分析与增量检查

## 风险分级与覆盖缺口

impact.plan 和 impact.live 自动返回 risk、gaps 和 required_suites。项目可通过 `from Tools.Unreal.Blueprint import coverage` 调用 `coverage.assess(plan, catalog, critical=critical_packages, risks=flags, behaviors=features, tests=feature_to_suites, unavailable=missing_entries)`。catalog 为全部场景键列表。项目将变更涉及的公共接口、计分、输入、发布等额外风险放入 flags。未声明的动态行为不能只靠包引用发现。

- low 对应单包、未改图且至多两项推荐场景。medium 对应改图、多包或较多场景。仍须保留所有强制检查。
- high 包括显式风险、关键资产、至少四个受影响包、动态调用或覆盖缺失。列出全部场景，复查用 max_age=0。手工核查 coverage。缺失映射、新行为无专项和未读到图另按 gap 键逐项给出证据。
- 计划阶段用 `coverage.audit(plan, jobs, checks)` 查缺少的场景与证据。impact.accept 会核验报告并返回 coverage，verified 只含通过核验的场景。缺少、失败或未完成的场景不会算作通过。有人工补验的缺口仍保留在 gaps，自动覆盖 complete 仍为假。报告反映已声明的需求、映射和证据，不代表运行时分支覆盖率。

## 变更分析

改前和改后分别生成计划，用 `impact.merge(before, after, mandatory=["input"])` 合并必测项、复核要求和起始时间。将返回值传给 impact.accept。mandatory 使用本地场景键，无额外专项时省略。

先核对工程、编辑器世界和 PIE 空闲状态。明确本次改动的完整包路径和图名。先检查实际调用、接口、继承和输入，再把项目规定的专项与推荐范围取并集。只生成计划，不自动换图或启动场景。

```python
from Tools.Unreal.Blueprint import impact
from Tools.Unreal.Common import session
a, b = "/Game/Example/Panel", "/Game/Example/Caller"
routes = {a: ["panel"], b: ["input"]}
plan = impact.live({a: ["Open"]}, routes, ["panel", "input", "login"],
                   callers={b: ["Show"]}, dynamic=False)
print(plan["suites"], plan["fallback"], plan["checks"])
```

- 项目提供完整场景目录和精确的包到场景映射。只改包属性时给空图列表。已知调用图放 callers，已核实无需继续追踪的引用末端放 terminals。动态分派、公共输入和无法穷举的影响用 dynamic=True。
- via 记录到达每个包的第一条路径。callers 区分声明类已确认的调用与候选。reasons 列出各专项命中的资产。仅在给定范围内沿引用反向扩展，默认最多跟进到 48 个包。初始请求始终读取。达到上限导致缺包、未知映射、名称歧义或漏图会保留全部场景并要求复核。读失败时停止缩减范围。已有快照可用 impact.plan(changes, index, routes, suites)。
- 改前与改后都重查影响，合并两次范围和原有必测项，保留较早计划的 since。逐次启动并查询完整任务 ID。用 impact.accept(plan, checks, jobs, names, folder) 复核。checks 以 plan["checks"] 为键，图表键是 graph: 加包名，使用新采集的批量对比结果。scope 写明业务断言与人工证据，coverage 记录范围补查。jobs 按场景键传整体 ID，names 给出本项目对应的场景全名。缺项待复核，重复、过期、错名或损坏的报告不能通过。质量条件见[回归诊断](regression.md)。
- 同一任务的中间复查可用 `ctx = session.Session()` 和 `ctx.graph(b, ["Show"], upstream={a: ["Open"]}, max_age=120)`。每次回读目标、显式上游及折叠图。只有内容、环境、规则和报告完整性一致才复用。期限从分析时算，命中不续期。上游不全时用 max_age=0。修改前基线和交付一律用全新的 brief.batch。参见[会话内复用](session.md)。
