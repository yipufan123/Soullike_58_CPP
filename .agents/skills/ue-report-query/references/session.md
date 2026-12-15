# 会话内复用

在项目技能规定的工程和地图内操作。每个任务开始时新建一次会话。以下示例假定已按工程文档核实导入路径。更新工具后先在 PIE 空闲时重载依赖和会话模块。不要沿用其他任务的句柄。

```python
import unreal
from Tools.Unreal.Common import session
print(session.start())
```

后续同一编辑器进程的 Python 调用用上一步返回值替换示例里的句柄。只查询当前任务所需内容。文档用相对路径，反射查询传类名和公开方法名。

```python
import unreal
import json
from Tools.Unreal.Common import session
ctx = session.get("替换为本次句柄")
print(json.dumps(ctx.document("Docs/工程自动化.md", title="蓝图检查"), ensure_ascii=False, separators=(",", ":")))
print(json.dumps(ctx.api("BlueprintService", "get_graph_summary"), ensure_ascii=False, separators=(",", ":")))
```

- 返回 unchanged 时沿用同一查询上次的内容。缺少上文、需要确认原文时传 `refresh=True`。找不到签名时用 `discover_python_class` 查证。插件版本、地图、运行状态或签名改变时重新获取。项目不符时先核对导入路径。进程重启、句柄失效后重新开始并读取。
- 命令行可在章节查询后加 `--stamp`，再次查询同一章节改用 `--known 上次摘要值`。只有路径、选项和文件内容一致才会返回 unchanged。换任务后重新读取。无需保存缓存文件。
- 退出 PIE 后，中间复查用 `ctx.graph("/Game/Example/BP_Demo", ["EventGraph"])`。始终重新读取目标图和折叠图，指纹包括连线、引脚、默认值摘要、节点布局及编译状态。内容和参数相同、默认值采集完整且本地报告完好时复用分析结果，返回原报告文件名。报告可按 GUID 用 `brief.detail` 查看。需要单独处理业务语义和注释。
- 修改前基线及编译保存后的交付验收始终调用 `brief.batch` 生成新报告，禁止用中间复查代替。新建会话或 `ctx.clear()` 可清空复用记录。只在内存保留最近 64 项的指纹、索引和计数，原有图表检查报告照常保存在项目本机。

用 `ctx.stats()` 查看累计值。任务结束时调用 `session.finish(本次句柄)` 返回统计并关闭会话。full_bytes 和 returned_bytes 按每项紧凑 JSON 的 UTF-8 长度对比全部展开和实际返回值。可给 `session.start(count_tokens=本地计数函数)` 传入接收字符串、返回整数的分词器回调，才会统计对应 tokens。命令行、调用代码、MCP 包装及其他对话消耗均不计入。
