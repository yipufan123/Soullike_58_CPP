# 蓝图批量摘要与明细

按项目蓝图技能核实工程、地图和 PIE 状态。同一阶段的只读采集合并到一次 `execute_python_code`，每个资产一项，函数、宏另列图名。以下示例替换为实际路径和图名。

```python
import unreal
import json
from Tools.Unreal.Blueprint import brief
jobs = [dict(asset="/Game/Example/BP_Demo", graphs=["EventGraph"])]
print(json.dumps(brief.batch(jobs), ensure_ascii=False, separators=(",", ":")))
```

修改前记录 report 文件名。编译保存后用相同参数重建 jobs，每项传 `before=旧文件名`，按需传 `expect={图名: 修改前确定的预期}`。自动包含折叠图。完整快照和比较分别在项目自动化输出目录的 report 和 comparison 文件中。只打印摘要。无基线时 passed 为空或失败，须完整审核。failure、incomplete、编译异常及失败项先排查。existing 只计数，requires_review 仍须复核。

按需用 `brief.detail(文件名, 图名, 分组)` 展开。快照可查 nodes、findings 或指定 `node=GUID` 查引脚及邻接线。比较可查 errors、review、existing、changed_nodes、structural_nodes、logical.added、raw.removed 等。分页用 next 作为 offset。离线传已解析的 JSON 字典。摘要不替代编译、回读、注释和运行验证。
