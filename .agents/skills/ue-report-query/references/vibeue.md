# VibeUE 按需加载与只读预检

## 选择所需条目

遇到不熟悉的操作或需要核对接口时，先通过 MCP 的 `call_tool` 调用 `ToolsetRegistry.AgentSkillToolset.ListSkills`，同一会话复用清单。根据下表选择当前任务缺少的说明。已有足够上下文时直接使用。插件或编辑器变更后重新发现。

| 当前问题 | 参数 | 插件条目 |
| --- | --- | --- |
| 节点排版 | layout | blueprint-graphs/node-layout |
| 焦点、选区、图逻辑 | graph | blueprint-graphs |
| 父类、组件读取 | components | blueprints/introspection |
| 接口、组件和蓝图操作 | blueprint | blueprints |
| UMG 快照字段、插槽 | widget-fields | umg-widgets/reference |
| 面板结构与事件 | widget | umg-widgets |
| 动作、映射与规则 | input | enhanced-input |
| 运行与撤场 | pie | pie-testing |

从项目根目录运行 `python -B -X utf8 -m Tools.Unreal.Common.vibeue_skills layout`。多个任务可用空格分开，已读路径可重复传 `--loaded 完整路径`。将返回的 JSON 作为 MCP `call_tool` 的参数，核对请求的每条路径都在清单中，检查返回的 instructions。输出 null 则跳过。不要批量载入清单全文或将插件正文复制到项目。Python 也可调用 `vibeue_skills.request("layout", available=清单, loaded=已读路径列表)` 在生成请求前核验路径。若缺项，重新发现并核对当前版本，避免猜测方法名。

调用前通过 `discover_python_class` 或会话反射核对方法，尤其是标注其他引擎版本的文档。编辑器只在当前项目、约定地图且 PIE 空闲时读资产。按项目启动说明配置 Python 导入路径。模块更新后在空闲时重载。以下示例替换为完整资产包路径，按任务选择运行。

## 定位图与调用

```python
from Tools.Unreal.Common import preflight as pf
print(pf.focus())
print(pf.focus(asset="/Game/Example/BP_Demo", graph="Start", limit=3))
print(pf.call("/Game/Example/BP_Demo", "Start", "OpenDoor"))
```

仅 selected 表示焦点与选区一致。分页时复核当前范围和节点 ID。无焦点、非蓝图、选区变化、无选区或范围不匹配时，按明确资产和图名查询，禁止自动把范围扩大为整图编辑。direct_name_match 只核对给定图内的直接函数调用名。需要所属类、调用链或引脚时查[依赖索引](lookup.md)和图表。目标图不存在会报错。

## UI 和设备组件

```python
print(pf.widget("/Game/Example/W_Panel", {"Confirm": {
    "widget_class": "Button", "parent_widget": "Actions", "ClickMethod": "DownAndUp"}}))
print(pf.components("/Game/Example/BP_First", "Button", "/Game/Example/BP_Second",
                    "Button", fields=["Mobility", "bGenerateOverlapEvents"], overview=True))
```

控件检查总会验证层级，默认只取指定控件。预期字典可包含 widget_class、parent_widget、slot_type 和导出的属性名，属性值按原始文本比对。空字典可只查该控件是否存在。改动布局时加 full=True 读取全树，仍只输出目标控件和总数。另查事件绑定、游戏画面、真实输入和遮挡。

组件检查以左侧模板为参考，比较组件类、挂接父级、根组件标志和 fields 中明确指定的字段。overview=True 附加插件比较的其他属性名提示，最多显示前五项。插件可能截短原值，提示不影响 passed。需要验收的属性加入 fields，再独立核对场景实例。

## 输入检查

```python
print(pf.input_action("/Game/Example/IA_Click", "/Game/Example/IMC_Menu",
                      value_type="Boolean", keys=["LeftMouseButton"],
                      action_rules={"triggers": []},
                      key_rules={"LeftMouseButton": {"modifiers": []}}))
```

按完整动作路径匹配，每个上下文独立检查。keys 是必需键的子集。可选的 action_rules 和 key_rules 逐级检查 triggers 与 modifiers 的类名序列，空列表要求该项为空，省略则仅展示。相同键的每条映射都须满足预期。运行时上下文是否激活、设备是否触发和交互命中需单独验证。

上述检查的 passed 仅覆盖声明的规则。失败查看 issues 或 differences，异常表示证据不完整。禁止捕获异常后当作通过。先在编辑器内汇总，向对话只返回必要字段。预检不替代项目已有基线、编译、连线及运行验收。
