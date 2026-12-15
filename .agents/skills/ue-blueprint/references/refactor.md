# 蓝图重构检查

[只读采集](../../../../Tools/Unreal/Blueprint/audit.py)在编辑器运行。[连线比较](../../../../Tools/Unreal/Validation/connections.py)和[分组与批量验收](../../../../Tools/Unreal/Validation/refactor.py)可在编辑器外使用。先按工程自动化文档核对 Python 模块加载路径。

## 采集两次快照

```python
import unreal
from Tools.Unreal.Blueprint import audit
result = audit.audit("/Game/Example/BP_Example", ["EventGraph"], include_composites=True)
print(result["report"])
```

将示例替换为目标资产。编辑前和编译保存后各执行一次，记录不同的报告位置。返回值只含摘要，以下代码使用两个 JSON 文件。相同资产、图名、网格和封装函数参数才能直接对照。生成的报告只保存在本地。

## 分组与验收

```python
import json
from pathlib import Path
from Tools.Unreal.Validation import connections, refactor

def review(before_path, after_path):
    before, after = [json.loads(Path(p).read_text("utf-8")) for p in (before_path, after_path)]
    root = "EventGraph"
    event_graph = next(g for g in before["graphs"] if g["graph"] == root)
    proposal = refactor.plan(event_graph)
    changes = connections.compare(before, after, root)
    checks = refactor.verify_batch({"layout": dict(before=before, after=after, graph=root)})
    return proposal, changes, checks
```

只有事件图需要调用 plan。可传第二个参数 `{"初始化": ["入口GUID"], "交互": ["事件GUID1", "事件GUID2"]}`。不传时每个事件单独分组。groups 包含事件入口、候选成员和跨边界连线，outside 保留入口、共享节点和未纳入的逻辑。unassigned 列出未归属的连通分量，不能据此删除节点。

批量检查按名称传入多项，允许每项选择不同的图和报告。只比较所选根图及其引用的折叠图，其他函数单独列项。功能改动在对应项传入 expect。

```python
expect = {
    "removed": [["分支GUID", "then", "旧目标GUID", "execute"]],
    "added": [["分支GUID", "then", "新目标GUID", "execute"]],
    "required": [["分支GUID", "else", "失败目标GUID", "execute"]],
    "forbidden": [["分支GUID", "else", "新目标GUID", "execute"]],
    "structural_nodes": []
}
```

每条连接依次填写源节点 GUID、输出引脚、目标 GUID 和输入引脚。added 和 removed 必须精确匹配实际端点增删，保留重复次数。structural_nodes 精确列出新增、移除、换类型、改引脚或默认值摘要发生变化的业务节点。默认值按输入引脚文本计算摘要，旧快照缺失时需人工核实。标题变化和排版提示单独复核。

## 结果解释

- raw 保留原始变化。logical 穿透中转节点和折叠图的输入输出隧道，保留真实运算节点。只沿同一 GUID 和引脚名追踪。缺少子图、重复 GUID、悬空中转、歧义隧道或中转循环均停止该项验收。折叠节点标题首行默认对应子图名，名称不一致时先核对真实对应关系。
- passed 表示所有项的自动检查通过。编译状态必须为 UpToDate。新增执行线折返、分支排布异常、找不到引脚、非预期连接和结构变化都会阻断通过。review 及 existing 分别展示待复核项和已有问题，requires_review 为真时仍需核实。
- 默认不做自动改图、编译、保存或启动 PIE。通过结构检查不代表功能测试已完成。报告可能包含项目路径和节点标题，不要提交到模板。
