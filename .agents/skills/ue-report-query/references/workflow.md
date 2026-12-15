# 批量读取、蓝图处理与计时

使用项目现有的资产编辑接口、预检、审批和验收规则。只读查询不切换关卡、不启动 PIE。批量工具适用于受信的项目回调，不能阻止回调自行写入，调用前先审查。一次性简单查询沿用原入口。

## 同一阶段只扫描一次

涉及多个查询或阶段时，在同一工程同一编辑器进程开始一次任务会话。先按[影响分析](impact.md)判断风险。高风险或影响尚未查明时用 `session.start(high_risk=True)` 禁用中间复用，风险升级时结束旧会话，用高风险模式重开。改前基线和交付用全新 `brief.batch`，包含折叠图。中间复查遵守[会话规则](session.md)。

将同一阶段的只读检查合并为一次 `execute_python_code`。下例用已核对的完整关卡包名替换示例路径，分别统计类和查找未挂接对象。回调共享本次的 Actor 元组，只返回必要的 JSON 行。不要保留 Actor 引用或在回调内改动场景。只查文档、接口或包时可用 `actors=False` 跳过遍历。

```python
from collections import Counter
from Tools.Unreal.Common import session, workflow
handle = session.start(high_risk=True)
level = "/Game/Example/Map"
readers = {
    "classes": lambda scene: Counter(a.get_class().get_name() for a in scene).most_common(),
    "unattached": lambda scene: [a.get_path_name() for a in scene if not a.get_attach_parent_actor()],
}
print(handle, workflow.read_batch(level, readers, limit=3))
```

结果含报告文件名、Actor 数、各项总行数及样本。完整 JSON 留在当前工程的 `runtime.output()`。优先返回差异行和计数，样本不能代替全量核查。地图或 PIE 状态改变即停止。新调用重新采集，不跨调用保留场景。经编辑器锁写入或进入 PIE 时，获取和释放锁均会清空旧的会话复用记录。外部修改或模块重载后主动清理，重启编辑器后重开会话。

## 按依赖处理已有蓝图

先核实父类、子组件、实例覆盖、构造脚本和运行时重建。批量同类修改有疑问时先选一个代表对象完成编译、回读和必要的运行验证，再扩展。按项目要求完成备份、基线和影响分析。仅对实际需要处理的包制定计划，将同一包内的变更合在一次回调中。

下例使用项目提供的函数。先执行预演并审阅顺序、目标字段和改动意图，后续在独立调用中传回原计划。签名均接收一个完整包名。不要重新生成计划来绕过不一致检查。

```python
from Tools.Unreal.Common import workflow
plan = workflow.preview(level, selected_paths, inspect_fields, after=extra_dependencies)
print(plan)
```

- `inspect_fields(path)` 只读，返回两个非空字典组成的映射，如 `{"before": {"enabled": False}, "intent": {"enabled": True}}`。覆盖全部相关字段及预期变更，图表改动包含结构摘要。字段值用稳定的 JSON 数据。计划只记录摘要。
- 注册表中的直接依赖及项目补充的 `extra_dependencies = {dependent_path: [base_path]}` 决定批次内顺序。外部依赖仍按项目做影响分析。选择集不会自动扩大。动态依赖不明、循环、已有未保存资产时先停下核实，保留未保存变更。
- 同一包只处理一次。修改回调原地更新，编译回调检查实际编译结果和错误，保存回调只写指定包，回读回调重新获取对象核对值。每步必须明确返回布尔值 `True`。涉及子对象重建时不要沿用编译前的对象引用。

```python
result = workflow.apply(plan, run_id, inspect_fields, after=extra_dependencies,
                        change=update_fields, compile_asset=compile_and_check,
                        save=save_package, verify=verify_fields)
print(result)
```

入口自带 `editor_guard.edit`，不再套一层编辑锁。锁内重新预演，前序资产可能影响后序字段时再核对。首次失败立即停下，在项目报告目录查 `edits-*.json` 中的当前步骤和已完成项。已保存的包不会自动回滚。核实现场再决定剩余工作，禁止整批盲重试。集中处理确有必要的重载，保留项目要求的逐项重载、蓝图检查、截图和全部回归。完成操作记录不能作验收结论。

## 减少重复查状态与取证

一次只启动一个项目场景。等待较长时，可在编辑器外执行下列命令等待整体报告写完。按项目替换整体 ID 和报告目录。固定和分段驱动均以完整任务 ID 为准。

```powershell
python -B -X utf8 -m Tools.Unreal.Common.diagnostics <整体ID> <自动化输出目录> --wait 60
```

参数为 1 至 600 秒。等待期间只看本地报告是否出现，禁止在编辑器线程睡眠。超时返回 `summary_pending`，不取消、不重跑、不释放锁。仍需按项目单独查询驱动终态，检查撤场、恢复和日志。按[回归诊断](regression.md)进行整轮验收。

固定与分段驱动在业务步骤抛出异常或未按时完成时，记录最近最多 5 个状态。项目可给套件提供只读的 `failure_probe(self)`，只在首次故障时抓取现场，返回最多 16 个数值或布尔字段，例如输入量、命中、移动性、预期与实测位移。仅用当前已确认的运行世界，禁止写入、查询编辑器资产或采集敏感数据。取证失败保留原异常，摘要中的 `incident` 只作诊断。启动失败等没有业务现场的情况仍看原生报告。按[重复失败升级](guard.md)核对上下游和复测条件。

## 计时及核验

已开启的会话自动记录批量读取、预演、编辑锁内操作、修改、编译、保存和回读。项目自有阶段可写 `with session.phase("reload"):` 并在其中执行原步骤。阶段名固定，不放路径或私有数据。完成所有阶段后用 `session.get(handle).timings()` 查看，任务结束用 `session.finish(handle)` 返回统计并清空。把统计随本地运行记录保存。

计时按单调时钟累计，嵌套阶段扣除子阶段耗时，同时记录调用次数及失败次数。`unclassified_ms` 含未计时工作、异步运行和调用间隔，不能直接算成空闲时间。PIE 另按[整体报告计时](metrics.md)，不要把重叠时间相加。比较速度前先核对验收范围和结果。离线可运行 `python -B -m unittest Tools.Unreal.Tests.test_workflow Tools.Unreal.Tests.test_metrics`，编辑器行为须在相应项目按原要求另验。
