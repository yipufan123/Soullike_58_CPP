# 回归耗时与 Token 统计

先按[回归诊断与验收](regression.md)确认整体任务和业务覆盖。以下命令从项目根目录运行，替换报告目录与 ID。可用 --native-dir 指定原生窗口目录。

```powershell
python -B -X utf8 -m Tools.Unreal.Common.metrics ReportFolder FixedID job-FirstID
```

- 只给完整任务 ID。重复 ID 只计一次，混传整体与子窗口会报错。默认显示 UTF-8 字节数。已有可信 Node 和 js-tiktoken 的环境可加 `--o200k`，使用本地 o200k_base，运行时不安装依赖。无编码器时不估算 Token。统计命令退出码 1 表示有失败或待复核项，2 表示参数、报告或依赖异常。
- 比较每项任务的原始报告数组（本地汇总和对应原生报告）与一份诊断摘要，均为去掉多余空白的 JSON。分别求和，保留负节省。不含指令、对话、工具包装、计费缓存和按需展开的后续内容。不能推断整轮对话费用。
- 每个完整任务只取一次 durationMs。分段采用整体计时，固定场景采用原生耗时。缺少耗时就留空。sum_duration_ms 是各任务耗时之和，不含任务间空档。scheduled 表示分段调度数或固定场景 wait 数，advances 是分段实际推进次数。只对比同关卡、同业务断言、环境相近且验收通过的任务。
- Python 用 `metrics.report(folder, ids, session=ctx)` 可附带[会话统计](session.md)。成功的 document、api、graph 查询用 elapsed_ms 累计实际调用耗时，包含指纹复核。分页、缓存复用与场景报告分列，避免重复相加。自带编码器可传 `counter=lambda texts: [len(enc.encode(s)) for s in texts], encoding=enc.name`。只在本地处理可信报告。
