# 回归诊断与验收

## 单次查询

检查现有项目的回归驱动和技能。先取结构化结果，必要时按 ID 展开原始报告、截图或堆栈。从项目根目录执行，第二个参数是本工程的自动化输出目录。

```powershell
python -B -X utf8 -m Tools.Unreal.Common.diagnostics <任务ID> <自动化输出目录> --query "可选的资产名或现象"
```

普通场景按完整 ID 关联项目摘要和原生场景。仅有原生场景时仍可排查失败，缺失的业务证据不可算通过。分段任务传带 job- 前缀的整体 ID，工具会核对原生窗口的 ID、顺序、步骤数、断言和终态。退出码 0 表示当前证据通过，1 表示失败或待复核，2 表示参数或文件有误。仅对本工程可信报告执行。旧报告缺少原始限帧值时，restored 为 null，不能推定恢复成功。

失败先看状态、首个失败步骤、异常末行、最近两层调用和 fingerprint。similar 在同一输出目录最多检查前 60 份更早的任务摘要，返回最多 3 个同指纹失败 ID。忽略行号、内存地址及可变数字，仍须复核变量和实际资产。case_hints 查[已核验的案例](lookup.md)，最多返回 2 条带来源和行号的建议。按现象和最内层函数匹配，不依赖同名文件。案例是线索，先按 scope、复现条件与版本核实。定位到蓝图时补查调用方、函数和引脚。报告若有 lookup_warning，先修复案例格式。

保留失败证据，修复后按相同输入复查。只把有证据的修复写入对应文档和已审核案例。项目专属数据、报告和日志只在原项目保存。不能根据后续一次成功自动断言修复原因。

## 单关卡分段回归

需要 VibeUE 的 run_scenario、get_scenario、cancel_scenario 和 Python 回调。核实工程、关卡、PIE、编辑器占用，再创建原有业务套件。仅对固定关卡、由 suite.done 标记最终完成的检查使用。换图、长时间观察、需要连续采样或已有专用时间预算的任务沿用原驱动。首次使用先在安全的本项目场景验证。下例各次查询分开执行。

```python
from Tools.Unreal.Common import adaptive
queued = adaptive.start(suite)
# 在后续 MCP 调用查询
print(adaptive.status(queued["scenarioId"]))
# 仅需取消本任务时，调用 adaptive.status(queued["scenarioId"], cancel=True, permit=queued["cancelPermit"])
```

每个原生窗口最多 8 次 tick，间隔 0.2 秒，总计最多 120 次。首次启动 PIE 并等待就绪，中间保持当前游戏世界。业务完成后剩余 tick 不再操作，当前窗口结束后执行独立的 complete 断言和撤场。超时或取消不得当作通过。自动回调分次查询，不能阻塞编辑器等待。仅查 job- 整体 ID，单个窗口 passed 不能代替任务终态。不要手动关闭他人 PIE 或将 job- ID 传给原生取消接口。编辑器重启或回调中断时若没有整轮摘要，应先核对现场，不根据单段结果推断通过。

摘要保留 advances、scheduled、durationMs、segments、完整业务 results、teardown、previous 和 throttling。比较耗时要用相同业务场景、断言、输入和相近环境。分段会增加原生场景记录，节省的时间取决于业务何时完成。

## 统一验收

修改前声明需完成的检查。每个变更使用自身的实际资产、项目报告和范围，不得事后删除未通过项。下例变量替换为当前任务的实际证据。

```python
from Tools.Unreal.Common import diagnostics as d, runtime
run = d.read(job_id, runtime.output())
plan = {asset: "graph", "panel": "check", job_id: "scenario", "visual": "manual"}
evidence = {asset: batch[asset], "panel": widget_report, job_id: run}
# 人工或代理核对后再补 visual 项，包含 passed 布尔值和 evidence 观察记录
print(d.acceptance(plan, evidence))
```

- graph 使用本次 brief.batch 的单资产结果。核对报告和比较文件、编译、结构与连线。缺基线、新资产、采集不全或需审查的图留待复核。
- check 使用预检结果，逐项声明所需 UI、设备或输入检查，禁止用总括布尔值代替细节。
- scenario 键必须与只读诊断的任务 ID 一致。失败、取消或恢复异常不能通过。错误日志、证据不全和缺少限帧原值均应复核。
- manual 保留实际观察或证据位置，例如中文注释、游戏画面、设备命中和业务语义。不要预填通过。

返回 verdict、failures、review。失败优先，缺项标为 review，仅完整证据通过才输出 passed。汇总只覆盖声明范围，仍按项目规则检查截图、硬件、历史问题和需求。
