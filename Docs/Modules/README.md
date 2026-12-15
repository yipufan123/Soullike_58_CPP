# 业务模块知识库

> 参考说明：以下模块文档描述参考工程 `SoulslikeFramework 5.8` 的纯蓝图实现，已随文档迁移到 `Soullike_58_CPP` 作行为参考。文中提到的蓝图/Widget/Data/地图资产未迁移到新 C++ 工程；新工程只复用了非蓝图运行时资产，见[资产迁移记录](../资产迁移记录.md)。

SoulslikeFramework 蓝图工程的业务域索引。每个模块文档固定五节：模块职责、核心文件、对外接口、依赖关系、已知限制，可按需追加专题补充。

横向文档：[核心流程总览](../核心流程总览.md)、[数据资产与配置索引](../数据资产与配置索引.md)、[公共库与接口索引](../公共库与接口索引.md)、[调试与编辑器工具](../调试与编辑器工具.md)、[行为树与黑板索引](../行为树与黑板索引.md)、[结构体与枚举字段](../结构体与枚举字段.md)、[地图 Actor 清单](../地图Actor清单.md)、[Widget 控件索引](../Widget控件索引.md)、[资产覆盖清单](../资产覆盖清单.md)。

- 工程：`SoulslikeFramework.uproject`（引擎 5.8.4）
- 业务根目录：`/Game/SoulslikeFramework`
- 资产总量：2106（其中 Widgets 373、Data 213、Blueprints 158、Demo 769）
- 核实方式：编辑器 MCP 只读读回（`unreal.BlueprintService.get_blueprint_info` / `get_nodes_in_graph`），2026-12-14
- 证据口径：资产绝对路径 + 函数名或事件图名，不记节点 GUID

## 模块划分

| # | 模块 | 职责 | 核心入口 | 资产量级 |
| --- | --- | --- | --- | --- |
| 01 | [玩家角色与输入](01-玩家角色与输入.md) | 角色移动、动作调度、输入映射、镜头跟随 | `B_Soulslike_Character`、`IMC_Gameplay` | Input 40 + 角色 3 |
| 02 | [战斗系统](02-战斗系统.md) | 伤害结算、防御、状态与增益、武器与投射物 | `AC_CombatManager`、`AC_StatManager` | 战斗组件 6 + 武器 12（含基类） |
| 03 | [敌人与 AI](03-敌人与AI.md) | 行为树、感知、AI 战斗、Boss 阶段 | `BT_Enemy`、`AC_AI_BehaviorManager` | 行为树 1 + 子树 8 + 任务 13 + 服务 5 |
| 04 | [交互与关卡流程](04-交互与关卡流程.md) | 可交互物、门、篝火、容器、关卡与重生流程 | `B_Interactable`、`B_RestingPoint` | 交互物 8 + 世界 6 |
| 05 | [UI 与 UMG](05-UI与UMG.md) | HUD、菜单、装备与背包界面、雷达 | `W_HUD`、`PC_SoulslikeFramework` | Widget 122（另 251 美术资源）|
| 06 | [系统框架与持久化](06-系统框架与持久化.md) | GameMode/控制器/存档槽/进度/类型层 | `GI_SoulslikeFramework`、`AC_SaveLoadManager` | 全局 7 + 存档 2 + 类型 128 |
| 07 | [音频演出与氛围](07-音频演出与氛围.md) | 昼夜光照、镜头震动、演出序列 | `B_SkyManager`、`CS_*` | 镜头震动 6 + 演出 4 |

第 07 模块是备选升格项：唯一因为「有独立入口 + ≥3 个可核实功能点」而取得独立席位，业务体量最小。

## 不在模块内的资产

| 范围 | 资产数 | 处理 |
| --- | --- | --- |
| `Demo/ParagonGrux`、`Demo/ParagonCascadeToNiagara`、`Demo/SKM/*`、`Demo/Retargeted*`、`Demo/LevelPrototyping` | 约 540 | 第三方与引擎示例内容，不计入模块归属 |
| `Demo/ShowcaseRoom`（58）、`Demo/_Animations`（171） | 229 | `ShowcaseRoom` 为项目自有展示内容，计入 04 备注；`_Animations` 含 8 个 AnimBlueprint，其中 `ABP_SoulslikeCharacter_Additive`、`ABP_SoulslikeNPC`、`ABP_SoulslikeEnemy`、`ABP_SoulslikeBossNew` 分别被玩家/NPC/敌人/Boss 引用，是运行时依赖，不能按纯演示资源清理；其余为 `AM_SLF_*` 动画蒙太奇/序列 |
| `Widgets/_Materials`、`Widgets/_Textures` | 251 | UI 美术资源，非控件 |
| `Structures` 91 + `Enums` 37 | 128 | 类型层，不单独成模块，见 06 模块类型清单 |

## 折叠图分布（36 个蓝图）

全工程 280 个蓝图/控件中，36 个把主要逻辑收进折叠图。改这些资产前先看折叠图，不要只看主图。

> 280 的构成为：`Blueprints/` 下 145 个 `Blueprint` + `Widgets/` 下 122 个 `WidgetBlueprint` + `_Utility/` 下 13 个 `EditorUtilityWidgetBlueprint`（不含 `Data/` 下的数据资产蓝图、`Demo/` 展示蓝图和 `EUO_Hook`）。模块文档中的函数数通常按剔除自动生成桩后的有效自定义函数统计；`BlueprintService.list_functions` 的原始计数还包含 `OnLoaded_*`、`OnNotify*`、`InpActEvt_*`、`OnInterrupted_*`、`OnBlendOut_*`、`OnCompleted_*`、`ExecuteUbergraph_*`、`UserConstructionScript` 与委托签名等，会更高。

| 资产 | 折叠图 |
| --- | --- |
| `PC_SoulslikeFramework` | INITIALIZATION、INPUT、GAMEPLAY RELATED、GAMEPAD NAVIGATION、SAVING RELATED、RESPAWNING |
| `B_Soulslike_Character` | BEGIN PLAY - INITIALIZATION、MOVEMENT & CAMERA、INTERACTION、TARGET LOCKING、TICK FUNCTION - TARGET LOCK、INPUT & BUFFERING、EQUIPMENT - MODULAR MESH、EXECUTING/BACKSTABBING、IK HIT REACTION、ON DATA LOADED FROM SAVE |
| `AC_CombatManager` | INITIALIZATION、UNARMED TRACING、COMBO SYSTEM、ON ANY DAMAGE、POISE BREAK、ON DEATH |
| `AC_AI_CombatManager` | UNARMED TRACING、INCOMING DAMAGE & POISE HANDLING、INITIALIZATION、DEATH HANDLING |
| `AC_AI_Boss` | TRY PLAY PHASE SEQUENCE、TRY PLAY PHASE MONTAGE、TRY PLAY DEATH SEQUENCE、TRY PLAY PHASE MUSIC |
| `AC_SaveLoadManager` | SERIALIZATION、SAVE & LOAD DATA、INITIALIZATION |
| `AC_StatManager` | INITIALIZATION、ON STAT UPDATE / ON LEVEL UPDATE |
| `AC_InteractionManager` | RESTING、INTERACTABLE DETECTION & INTERACTION、TARGET LOCKING |
| `B_Soulslike_Enemy` | SAVE & LOAD RELATED、PERCEPTION HANDLING、WORLD WIDGETS、COMBAT & DEATH EVENTS、EXECUTED/BACKSTABBED、INITIALIZATION |
| `B_BaseCharacter` | SPAWNING / DESTROYING RELATED、MONTAGE RELATED、NIAGARA RELATED、GAMEPLAY RELATED |
| `B_Soulslike_NPC` | SAVE/LOAD RELATED、INITIALIZATION、INTERACTION & SIMPLE LOOK AT IMPLEMENTATION |
| `PC_Menu_SoulslikeFramework` | MAIN MENU NAVIGATION、INITIALIZATION |
| `W_HUD` | MENU RELATED、LISTENED EVENTS、INTERACTION RELATED、GENERIC、INITIALIZATION |
| `W_Inventory` | CATEGORIZATION、INITIALIZATION、DISPLAYING ITEM DATA、SLOT RELATED、ERROR HANDLING、ON VISIBILITY CHANGED、NAVIGATION RELATED |
| `W_Equipment` | INITIALIZATION、OUTER/INNER EQUIPMENT SLOT、DISPLAYING ITEM DATA、HANDLING ERRORS、ON EQUIP / UNEQUIP、NAVIGATION RELATED |
| 其余 21 个 | 主要是菜单类控件（`W_Settings`、`W_RestMenu`、`W_LevelUp`、`W_Crafting`、`W_NPC_Window*`、`W_MainMenu`、`W_CharacterSelection`、`W_LoadGame`、`W_Credits`、`W_ItemWheelSlot`、`W_GameMenu`）与 `W_DebugWindow`（13 个折叠图，按组件分类）、`W_Resources` / `W_Boss_Healthbar` / `W_EnemyHealthbar`（血条分段） |

`W_DebugWindow` 的折叠图直接以组件命名（`AC_ActionManager`、`AC_CombatManager`、`AC_StatManager` 等），可作为各组件调试入口的索引。

## 使用约定

1. 改功能前先查对应模块的【对外接口】，确认不破坏跨模块契约。
2. 【已知限制】里标「待确认」的条目，未经编辑器读回不要当成事实使用。
3. 模块文档与 `Docs/项目功能模块.md` 的分工：后者记录工程级入口和地图，前者记录业务域内部结构。
4. **路径陷阱**：`Widgets`、`Data`、`Structures`、`Enums`、`Input`、`Demo`、`Saving` 等是 `Blueprints` 的**平级目录**，不在 `Blueprints/` 之下。`unreal.BlueprintService.get_blueprint_info` 找不到资产时返回 `None`、`list_graphs` 返回空数组，**都不报错**，极易误判成「该蓝图没有图」或「Widget 蓝图不可读」。查询前先确认路径完整。
5. **折叠图陷阱**：`list_graphs` **不枚举折叠图（Collapsed Graph）**。`W_MainMenu > EventGraph` 只有 7 个节点、`PC_SoulslikeFramework > EventGraph` 同理，真实逻辑全在 `LISTENED EVENTS`、`RESPAWNING` 这类折叠图里，必须按名字二次调用 `get_nodes_in_graph`。按主图做关键词搜索得到零结果，**不能据此判定功能不存在**。
6. **关卡蓝图可读**：`get_blueprint_info("/Game/SoulslikeFramework/Maps/L_Demo_Showcase")` 能返回 `LevelScriptActor` 的图，不需要切图。但只能读**当前已加载**的地图，读另一张图需要先切换，属于排他操作。
7. **控件树用 `WidgetService`，别靠图表推断**：`unreal.WidgetService.list_components(控件路径)` 返回每个控件的 `widget_name` / `widget_class` / `parent_widget` / `children` / `is_variable`，可还原完整挂载树与容器关系。`get_root_widget` 取根节点，`list_animations` 列动画。仅读蓝图函数看不到这些。
8. **结构体字段可读（2026-12-15 更新）**：插件提供 `unreal.EnumStructService.get_struct_info` / `get_enum_info`，可读回 `F*` 结构体字段名/类型/默认值/大小与枚举值；不再需要只靠编辑器手查。完整字段与值见[结构体与枚举字段](../结构体与枚举字段.md)。`export_text()` 仍可用于观察具体实例值，但字段名带 GUID 后缀，不适合作为脚本契约。
9. **横向补充**：端到端链路见[核心流程总览](../核心流程总览.md)；动作/属性/状态效果/存档数据契约与 GameplayTags 见[数据资产与配置索引](../数据资产与配置索引.md)；`BFL_Helper`、宏库、21 个组件、18 个接口、25 个动画通知见[公共库与接口索引](../公共库与接口索引.md)；行为树内部结构见[行为树与黑板索引](../行为树与黑板索引.md)；地图 Actor 摆放见[地图 Actor 清单](../地图Actor清单.md)；全量 Blueprint/Widget 资产覆盖见[资产覆盖清单](../资产覆盖清单.md)；调试面板与 `_Utility` 编辑器工具见[调试与编辑器工具](../调试与编辑器工具.md)。
