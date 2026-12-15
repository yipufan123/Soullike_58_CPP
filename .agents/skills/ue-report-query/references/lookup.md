# 文档、排障与蓝图依赖

在本工程根目录运行。先按任务约束选择范围，已知文档时直接查章节。输出只列匹配位置、案例或节点证据。next 用作后续 offset，默认只取第一页。需要测量时加 `--stats`。

## 文档与案例

```powershell
python -B -X utf8 -m Tools.Unreal.Common.lookup docs 蓝图 检查 --limit 3
python -B -X utf8 -m Tools.Unreal.Common.lookup cases 折叠图 --scope shared
python -B -X utf8 -m Tools.Unreal.Common.lookup cases PIE --scope project
```

- docs 在工程 Docs 目录的 Markdown 中按文件名、标题和本节正文定位，多个词须在同一节匹配。将 path、line 交给 `python -B -X utf8 -m Tools.Unreal.Common.sections 路径 --line 标题行`。不要拿 match_line 当标题行。重复检索可保留 `lookup.Docs()` 实例调用 `find`。每次核对内容，仅重建变更文件的章节索引。单次命令结束时释放索引。
- cases 默认检索两类记录，结果带 scope。shared 只读[通用排障记录](troubleshooting.md)，project 只读可选的 `Docs/排障记录.md`。按环境、日期、验证和依据判断能否复用，不能把排障经验当作执行修改的授权。
- 新案例先在本项目子系统记录，再写进项目排障记录。使用二级标题，每个字段单列一行，格式与通用记录一致。六个必填项为环境、现象、处理、验证、依据、日期。日期写复核日。没有本地记录时项目查询为空。不得将本地案例文件或查询结果放入共享技能目录。只有经独立复现、去除项目内容并审核后，才可将通用方法单独写进通用记录。

## 离线健康检查

优先使用项目规定的检查入口。没有专用入口时，在工程根目录运行 `python -B -X utf8 -m Tools.Unreal.Common.health`。只读 AGENTS.md、Docs、项目技能，检查单行内联链接、Markdown 标题锚点、技能元数据和两类案例。项目案例文件可选。缺失的 Saved 证据列为告警。Docs 中标为「参考项目」的上级工程链接单列计数，需人工核实。不联网，不启动编辑器。按 JSON 中的 issues 定位文件、行号和原因。退出码 1 表示有错误，修正后复查，另用 cases 查询变更记录。健康检查不能证明案例描述属实或业务验证已通过。

## 蓝图关系

确认导入来源、工程与地图，PIE 退出后再读资产。替换下例的包路径、图名和目标函数。一次读取同阶段需要的图。只查包引用时传空图名列表，只查调用时传 `packages=False`。

```python
import unreal
import json
from Tools.Unreal.Blueprint import dependencies
from Tools.Unreal.Common import session
ctx = session.Session()
index = dependencies.live({"/Game/Example/BP_Demo": ["EventGraph"]})
print(index.coverage())
print(json.dumps(index.callers("OpenDoor", meter=ctx), ensure_ascii=False, separators=(",", ":")))
print(index.find(relation="depends_on", limit=3, meter=ctx))
print(ctx.summary())
```

- `callers` 按反射函数名精确反查，重名时用返回的 owner 筛选。用 `find(graph="EventGraph", relation="call")` 查调用目标，按 asset、graph 和 node 回读原节点。`dependencies.from_reports(报告字典)` 只能按显示标题找 hint，例如 `index.find("OpenDoor", relation="hint")`。标题、折叠图和宏线索必须回读核实。
- depends_on 表示本包引用的已保存包，referenced_by 表示引用本包的已保存包。结果来自资产注册表，合并软硬引用，未保存变化可能缺失。引用本身不能证明函数调用。只覆盖明确列出的图和直接关系，不自动展开子图、跨包调用、委托或运行时分派。按候选逐步扩大范围。改图、换图或重启后重新建索引。最终检查仍用 `brief.batch` 重新采集。
- 用 `ctx.stats()` 分项查看，`ctx.summary()` 分别汇总会话复用和分页返回量。分页基准是同一次查询的全部匹配项。翻完所有页会重复计算这些基准，不能折算为整次任务的净节省。计量不含命令和统计自身，配置本地分词器后才返回 Token 计数。
