# 编辑器互斥与重复失败

## 一次只允许一个写入方

先检查当前工程、地图、活动运行记录、编辑器进程和 PIE。其他会话正在操作时只做只读核查。检查结果与变更之间仍可能发生竞争，实际写入要在锁内再次核对目标。使用本项目的固定驱动 fixed.start 或分段驱动 adaptive.start，二者从入队前到恢复限帧和结束记录都持有同一工程锁。旧项目的 scenario.start 若未接入，先核实项目适配器，再按下方入口执行。

```python
from Tools.Unreal.Common import editor_guard, fixed, adaptive
with editor_guard.edit("blueprint", run_id):
    # 在同一次编辑器 Python 调用中复核目标、修改、编译、保存、回读
    apply_and_verify()
# 离开同步写入区后再启动回归
queued = fixed.start(suite)  # 同一关卡且适合分段时可用 adaptive.start(suite)
```

改图、切换关卡、调整设置共用 edit。锁定期为单个同步代码块。多次调用之间必须重查现场。异步操作须由持锁驱动负责至终态。编辑器锁只约束使用同一协议的入口，不能阻止用户手动操作或绕过入口的脚本。出现 Busy 时停止写入，保留当前任务，等待空闲再复查。锁由操作系统在进程退出时回收。文件仍在不表示占用，不要删除文件或抢占他人任务。

固定回归用 `fixed.status(queued["scenarioId"])`，分段用 adaptive.status。仅启动者保留 queued 中的 cancelPermit，不在日志、共享文件或回复中展示。取消时用 `fixed.cancel(queued["scenarioId"], permit=queued["cancelPermit"])` 或 `adaptive.status(queued["scenarioId"], cancel=True, permit=queued["cancelPermit"])`。单独用 ID 可以查询。终态核验见[回归诊断](regression.md)。

## 第二次重新取证，第三次停止原方案

驱动按工程、入口、场景名、可选 suite.retry_variant 和异常指纹统计。不同参数对应不同业务时设置稳定的 retry_variant。整轮只计一次，切换驱动不清零。取消、待复核和重复查询不累计，核实通过后结束同一范围内的失败序列。记录保存在项目报告目录的 retry-history.sqlite3。

1. 首次失败查异常、执行步骤和历史线索。旧案例只提供假设。
2. 相同问题再次失败时清除当前进程的复用记录，阻止直接重试。重新采集现场状态、直接上游与下游，记录可核验的图名、节点或报告 ID。
3. 第三次及以后停止原方案，补充根因分析与新方案。新一轮使用独立的尝试 ID。禁止照抄旧证据解锁。工具只检查填写、归属和重复方案，证据内容由执行者核实。

```python
from Tools.Unreal.Common import retries
h = retries.History()
# 使用异常 RetryBlocked.gate 或失败摘要 retry 中的最近一次 attempt
evidence = dict(current=state_report, upstream=caller_report, downstream=callee_report)
if gate["failures"] >= 3:
    evidence.update(cause=analysis, new_plan=alternative)
h.review(gate["attempt"], **evidence)
```

非 PIE 排障可用 `with retries.attempt(stable_scope, unique_attempt_id) as result:` 包裹一次诊断。未处理异常按指纹记录。只有完成复验后才填写 `result.update(verified=True, evidence=report_id)`。普通返回不会清零。需要写入时同时使用 edit。外部流程自行记录时先用 h.check(scope)，再用 h.record(scope, attempt_id, failure=稳定指纹)。不要对驱动已记录的失败再计一次。
