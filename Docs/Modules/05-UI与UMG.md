# 05 UI 与 UMG

> 122 个 `WidgetBlueprint` 的控件树规模、动画数量与结构摘要见[Widget 控件索引](../Widget控件索引.md)（2026-12-15 只读读回：共 2335 个控件组件，36 个控件含 Widget 动画，`W_Navigable`/`W_Navigable_InputReader` 为无控件树的基类）。

## 模块职责

玩家看到的全部界面：HUD（血条、状态条、货币、物品栏、交互提示、通知）、游戏菜单（状态/背包/装备/制作/设置）、主菜单（角色选择、读档、制作人员）、休息点菜单、商人与对话窗口、雷达与目标锁定指示。

不负责：数值计算（02）、存档读写实现（06，本模块只调用）。

## 核心文件

`/Game/SoulslikeFramework/Widgets` 共 373 个资产，其中真实控件约 **122** 个，其余 251 个是 UI 专用材质（62）与贴图（189）。

| 资产 | 类型 | 作用 |
| --- | --- | --- |
| `/Game/SoulslikeFramework/Widgets/HUD/W_HUD` | `WidgetBlueprint`（父类 `UserWidget`） | HUD 根控件，73 个函数、12 个图。含各菜单页的 `Show*` / `Close*` 开关与绑定初始化 |
| `/Game/SoulslikeFramework/Widgets/HUD/W_GameMenu` | `WidgetBlueprint`（父类 `W_Navigable_InputReader_C`） | 游戏内主菜单，12 个函数，4 个图。导航事件与菜单页请求委托 |
| `/Game/SoulslikeFramework/Widgets/HUD/W_Boss_Healthbar` | `WidgetBlueprint` | Boss 血条 |
| `/Game/SoulslikeFramework/Widgets/HUD/W_StatusEffectBar`、`W_Buff`、`W_StatusEffectNotification` | `WidgetBlueprint` | 状态效果与增益显示 |
| `/Game/SoulslikeFramework/Widgets/HUD/W_CurrencyContainer`、`W_Resources` | `WidgetBlueprint` | 货币与资源 |
| `/Game/SoulslikeFramework/Widgets/HUD/W_Interaction`、`W_InteractionError` | `WidgetBlueprint` | 交互提示与错误提示 |
| `/Game/SoulslikeFramework/Widgets/HUD/W_ItemWheelSlot`、`W_ItemWheel_NextSlot` | `WidgetBlueprint` | 道具轮盘 |
| `/Game/SoulslikeFramework/Widgets/HUD/W_AbilityDisplay`、`W_BigScreenMessage`、`W_LootNotification`、`W_FirstLootNotification` | `WidgetBlueprint` | 技能显示、大屏提示、掉落通知 |
| `/Game/SoulslikeFramework/Widgets/HUD/W_Dialog`、`W_SkipCinematic` | `WidgetBlueprint` | 对话与跳过演出 |
| `/Game/SoulslikeFramework/Widgets/HUD/W_LoadingScreen` | `WidgetBlueprint`（父类 `UserWidget`） | 加载界面，**同时是全工程唯一的关卡切换实现点**。2 个图，含 4 个 `OpenLevel*` 事件与淡出编排 |
| `/Game/SoulslikeFramework/Widgets/World/W_TargetLock`、`W_TargetExecutionIndicator`、`W_EnemyHealthbar` | `WidgetBlueprint` | 锁定指示、处决提示、敌人血条（`W_TargetExecutionIndicator` 实现/调用 `BPI_ExecutionIndicator`） |
| `/Game/SoulslikeFramework/Widgets/MainMenu/W_MainMenu`、`W_LoadGame`、`W_CharacterSelection`、`W_Credits` | `WidgetBlueprint` | 主菜单组（12 个） |
| `/Game/SoulslikeFramework/Widgets/RestMenu/W_RestMenu`、`W_LevelUp`、`W_TimePass` | `WidgetBlueprint` | 休息点菜单组（11 个） |
| `/Game/SoulslikeFramework/Widgets/SettingsMenu/W_Settings`、`W_Settings_KeyMapping`、`W_Settings_InputKeySelector` | `WidgetBlueprint` | 设置菜单组（12 个） |
| `/Game/SoulslikeFramework/Widgets/Inventory`（6 个）、`Equipment`（13 个）、`Crafting`（4 个）、`Stats`（5 个）、`Status`（3 个）、`Vendor`（4 个）、`World`（3 个）、`Radar`（3 个） | `WidgetBlueprint` | 各功能页 |
| `/Game/SoulslikeFramework/Blueprints/Components/AC_RadarManager`、`AC_RadarElement` | `ActorComponent` | 雷达数据源（原始 14 个函数入口）与可追踪目标组件（4 个函数、4 个变量） |
| `/Game/SoulslikeFramework/Widgets/_Generic/W_Navigable`、`W_Navigable_InputReader`、`W_GenericButton` | `WidgetBlueprint` | 手柄/键盘导航基础件 |
| `/Game/SoulslikeFramework/Widgets/_Debug/W_DebugWindow`、`W_Debug_HUD`、`W_Debug_ComponentSlot`、`W_Debug_ComponentTooltip` | `WidgetBlueprint` | 运行时调试面板（见[调试与编辑器工具](../调试与编辑器工具.md)） |
| `/Game/SoulslikeFramework/Widgets/Utility/W_Browser_*`（14 个）+ `W_Error`、`W_Utility_Asset`、`W_Utility_AssetTooltip`、`W_Utility_Component` | `WidgetBlueprint` | 仅编辑器工具使用，不参与运行时界面（见[调试与编辑器工具](../调试与编辑器工具.md)） |

输入侧：`Widgets` 的导航依赖 `Input/IMC_NavigableMenu`、`IMC_Settings`、`IA_NavigableMenu_*`（11 个）；`IA_RestMenu_*`（6 个）无引用，且不存在 `IMC_RestMenu`（详见[01 玩家角色与输入](01-玩家角色与输入.md)）。`W_RestMenu` 与 `W_GameMenu` 均继承 `W_Navigable_InputReader_C`，走通用导航输入。

### HUD 控件树（`WidgetService.list_components` 读回，38 个控件）

```
Overlay_0 (根)
├── ViewportSwitcher (WidgetSwitcher)  ← 三个视口态，对应 ToggleUiMode/SwitchViewport
│   ├── MainHUD (Overlay)
│   │   ├── ScreenTint (Border)
│   │   ├── HudElementsCanvas (CanvasPanel)
│   │   │   ├── ItemWheelGrid → ItemWheel_LeftHand / ItemWheel_Trinkets / ItemWheel_RightHand / ItemWheel_Tools（均 `W_ItemWheelSlot_C`）
│   │   │   ├── W_AbilityDisplay、W_CurrencyContainer、W_Resources
│   │   │   ├── ItemLootNotificationsBox、StatusEffectBox（VerticalBox 容器）
│   │   │   ├── W_Radar、W_GameMenu、W_Boss_Healthbar
│   │   │   ├── W_Interaction、W_InteractionError、W_Dialog、W_NPC_Window
│   │   │   ├── W_FirstLootNotification、W_StatusEffectNotification
│   │   │   └── W_BigScreenMessage
│   │   └── WindowsCanvas → WindowsOL (Overlay)
│   │       └── W_Inventory、W_Equipment、W_Status、W_Crafting、W_Settings
│   ├── RestMenu (W_RestMenu_C)
│   └── CinematicHUD (CanvasPanel) → W_SkipCinematic
├── FadeBorder (Border)
└── AutoSaveIcon (SizeBox) → SaveIconImg (Image)
```

结构上可确认两件事：`W_Radar` 与 `W_Boss_Healthbar` 都挂在 `HudElementsCanvas` 上，和 `W_GameMenu` 同级；背包/装备/状态/制作/设置五页共用 `WindowsOL` 容器，是「同一时刻只显示一页」的实现基础。

### 关键界面控件树摘要（`WidgetService.list_components` 读回）

| 控件 | 控件数 | 根/关键容器与入口 |
| --- | --- | --- |
| `W_MainMenu` | 26 | 根 `Overlay_0` → `MenuStuff(Overlay)` + `W_CharacterSelection`/`W_Credits`/`W_Settings`/`W_LoadGame` 子页；`ButtonsBox` 含 `BtnContinue`、`BtnLoadGame`、`BtnNewGame`、`BtnSettings`、`BtnCredits`、`BtnQuitGame` |
| `W_GameMenu` | 22 | `MainOverlay` → 左栏 `GameMenuButtonsBox`（`W_GMB_Inventory`、`W_GMB_Equipment`、`W_GMB_Crafting`、`W_GMB_Status`、`W_GMB_System`）+ `InputInfo`；右栏 `BorderRight`/`SizeBox_73` |
| `W_Inventory` | 152 | `CanvasPanel_0` → `Main(Overlay)`；含 `CategoriesBox`（`AllItemsCategoryEntry` 等 `W_Inventory_CategoryEntry_C`）、物品格与动作按钮 |
| `W_Equipment` | 158 | `Main(Overlay)` → `EquipmentSwitcher(WidgetSwitcher)` → `EquipmentSlotsOverlay`（`EquipmentSlotsUniformGrid`）与 `ItemsOverlay` |
| `W_Settings` | 83 | `SettingsSwitcher` → `Main(Overlay)` → `CategoriesBox`（Display/Camera/Gameplay/Keybinds/Sounds/Quit 六个 `W_Settings_CategoryEntry_C`）与设置项列表 |
| `W_RestMenu` | 46 | `RestMenu(CanvasPanel)` → 地点名 `RestingLocationNameText`、`TimeOfDayText`、`Switcher(WidgetSwitcher)`（主按钮/时间菜单）；主按钮 `W_RMB_Rest`、`W_RMB_Levelup`、`W_RMB_SortChest`、`W_RMB_Leave` |
| `W_NPC_Window` | 32 | `NpcWindow(CanvasPanel)` → 头像/名称 + 主按钮 `W_RMB_Buy`、`W_RMB_Sell`、`W_RMB_Talk`、`W_RMB_Leave`（复用 `W_RestMenu_Button_C`）+ 输入提示 |
| `W_Dialog` | 5 | `MainOverlay` → 背景图 + `BorderRight` → `DialogText` |
| `W_LoadingScreen` | 21 | `Overlay_0` → `LoadingImage`、`Fades`（`FadeLeft_0..2`、`FadeUp_0..2`、`FadeDown_0..2`）、`TipTitleText`、`TipDescription`、`Throbber` |
| `W_CharacterSelection` | 36 | `Main(Overlay)` → `ClassesScrollBox`（职业卡）+ `ButtonsBox` 的 OK/Back/Scroll 输入提示 |
| `W_LoadGame` | 36 | `Main(Overlay)` → `SaveSlotsScrollBox` + `EntryDescriptionText` + OK/Back/Scroll 输入提示 |

## 对外接口

| 接口 | 形式 | 证据 |
| --- | --- | --- |
| `CLI_InitializeHUD` | 函数（HUD 唯一初始化入口） | `PC_SoulslikeFramework > CLI_InitializeHUD` |
| `GetPlayerHUD` | 函数（取 HUD） | `PC_SoulslikeFramework`、`PC_Menu_SoulslikeFramework` |
| `SetActiveWidgetForNavigation` | 函数（导航焦点切换） | `PC_SoulslikeFramework` |
| `Event InitializeRadar` / `ToggleRadarUpdateState` | 事件 + 函数 | `PC_SoulslikeFramework` |
| `SendBigScreenMessage` | 函数（大屏提示） | `PC_SoulslikeFramework` |
| `ShowSavingVisual` | 函数（存档指示） | `PC_SoulslikeFramework`、`PC_Menu_SoulslikeFramework` |
| `StartTrackElement` / `StopTrackElement` / `RefreshTrackedElements` / `RefreshCardinals` / `ConvertToCircleDegrees` / `ConvertToTranslation` / `SetupCardinals` / `Event UpdateVisuals` | 函数 + 事件 | `AC_RadarManager` |
| `Handle Main Menu Request` | 函数（打开主菜单） | `PC_SoulslikeFramework > Handle Main Menu Request` |
| `TryGetHudForActor` | 函数（按 Actor 取 HUD，供其他模块查 UI） | `BFL_Helper > TryGetHudForActor` |
| `Event ShowGameMenu` / `Event CloseGameMenu` / `Event ShowInventory` / `Event CloseInventory` / `Event ShowEquipment` / `Event CloseEquipment` / `Event ShowStatus` / `Event CloseStatus` / `Event ShowSettings` / `Event CloseSettings` / `Event ShowCrafting` / `Event CloseCrafting` / `CloseAllMenus` | 自定义事件 + 函数（菜单页开关，**已证实游戏菜单含 状态/背包/装备/制作/设置 五页**） | `Widgets/HUD/W_HUD` |
| `Event CreateLoadingScreen` / `Event Fade` / `Event OnLoadingScreenFinished` | 自定义事件（加载界面生命周期） | `Widgets/HUD/W_HUD` |
| `Event OpenLevelByNameAndFadeOut` / `Event OpenLevelByReferenceAndFadeOut` / `Event FadeOutAndOpenLevelByName` / `Event FadeOutAndOpenLevelByRef` / `Event FadeOutAndNotifyListeners` / `Event OnLoadingScreenFinished` | 自定义事件（**关卡切换与淡入淡出**） | `Widgets/HUD/W_LoadingScreen`（图：`EventGraph`、`OnLoadingScreenFinished`） |
| `On Button Clicked (BtnNewGame)` / `(BtnContinue)` / `(BtnLoadGame)` / `(BtnSettings)` / `(BtnCredits)` / `(BtnQuitGame)` 与 `Get DefaultLevelToLoad`、`Get Saved Level Name` | 节点链（折叠图内） | `Widgets/MainMenu/W_MainMenu > LISTENED EVENTS` |
| `GetGameMenuVisibility` / `IsRestMenuHud?` / `GetDialogWindowVisibility` / `GetTargetWidgetVisibility` / `InitializeBindings` / `BindToStatUpdate` | 函数 | `Widgets/HUD/W_HUD` |
| `SerializeItemWheelData` / `InitializeLoadedItemWheelSlotData` | 函数（道具轮盘入档） | `Widgets/HUD/W_HUD` |
| `Event NavigateOk` / `Event NavigateCancel` / `Event NavigateUp` / `Event NavigateDown` / `Event OnMenuButtonPressed` / `Event OnMenuButtonSelected` / `Event OnInputDeviceChanged` | 自定义事件（导航与页签切换） | `Widgets/HUD/W_GameMenu` |
| `CanNavigate?` / `Event FadeInMenu` / `SEQ_LoadButtonAnimations` | 函数 + 事件 | `Widgets/MainMenu/W_MainMenu` |
| `Event OnSaveSlotSelected` / `Initialize Save Slots` / `Set Save Slot Selected` | 事件 + 图内节点 | `Widgets/MainMenu/W_LoadGame > EventGraph` |
| `BPI_StatEntry` / `BPI_EnemyHealthbar` / `BPI_ExecutionIndicator` / `BPI_GameInstance` / `BPI_MainMenu` | 蓝图接口 | `Blueprints/Interfaces/` |
| `GetInputUserSettings` | 函数（读玩家输入设置） | `BFL_Helper > GetInputUserSettings` |
| **菜单页宿主**：`Event ToggleUiMode`（`Set bShowMouseCursor`、`Set Input Mode Game And UI` / `Game Only`）、`Event ShowInventory` → `Get W_Inventory` → `Set Visibility`、`Event ShowGameMenu` → `Get W_GameMenu`、`Event ShowEquipment` → `Get W_Equipment` | 节点链（折叠图 `MENU RELATED`，131 节点） | `Widgets/HUD/W_HUD` |
| **交互提示宿主**：`Event ShowInteractableWidget` / `Event on Interactable Overlap` / `Event on Item Overlap` / `Event HideInteractionWidget` → `Get W_Interaction` → `Get InteractableDisplayName` / `Get InteractionText` / `格式化文本` | 节点链（折叠图 `INTERACTION RELATED`，62 节点） | `Widgets/HUD/W_HUD` |
| 休息点与对话宿主：`Event SetupRestingPointWidget` → `Get RestMenu`；`Event SetupDialog` → `Get W_Dialog` → `Event Initialize Dialog` | 节点链 | `Widgets/HUD/W_HUD` |
| `LoadingScreen` / `IsDialogActive?` / `OnDialogWindowClosed` / `CinematicMode?` | 变量 | `Widgets/HUD/W_HUD`（仅 4 个变量） |

## 依赖关系

| 方向 | 对象 | 说明 |
| --- | --- | --- |
| 依赖 | 01 输入 | 全部导航与菜单操作走 `IMC_NavigableMenu` 等映射上下文 |
| 依赖 | 02 战斗 | 血条、状态条、伤害反馈读取 `AC_StatManager` / `AC_StatusEffectManager` |
| 依赖 | 03 AI | `W_Boss_Healthbar`、`W_EnemyHealthbar` 经 `BPI_EnemyHealthbar` 取值 |
| 依赖 | 04 交互 | `W_Interaction` 由 `OnInteractableTraced` / `OnNpcTraced` 驱动 |
| 依赖 | 06 持久化 | `W_LoadGame`、`W_CharacterSelection` 经 `GI_SoulslikeFramework` 读写存档槽 |
| 依赖 | 07 演出 | `W_SkipCinematic` 与 `B_SequenceActor` 配对 |

## 已知限制

1. **控件树已完整读回**（`unreal.WidgetService.list_components`，38 个控件）：见上文树状图。`W_HUD` 只有 4 个用户变量，菜单页与提示控件是 WidgetTree 内的绑定控件（`is_variable: True`），不是普通变量——按「变量清单」判断控件数量会严重漏算。
2. **`W_Browser_*` 只服务编辑器工具**（2026-12-14 修正）：`Widgets/Utility` 共 18 个控件 = 14 个 `W_Browser_*` + `W_Error`、`W_Utility_Asset`、`W_Utility_AssetTooltip`、`W_Utility_Component`。它们不被任何运行时蓝图/控件引用，但被 `_Utility/Browsers` 的 5 个 `EUW_*Browser` 及 Tooltip 链引用，`W_Error` 被 13 个 EUW 工具共用；属于编辑器数据浏览/创建工具，不是运行时界面，也不应视为无引用垃圾资产。详见[调试与编辑器工具](../调试与编辑器工具.md)。
3. **「开始游戏」的关卡切换已定位**（2026-12-14）：`W_MainMenu > LISTENED EVENTS`（折叠图，142 个节点）里 `On Button Clicked (BtnNewGame)` → `Get DefaultLevelToLoad` → `Create W Loading Screen Widget`；`BtnContinue` → `Get Saved Level Name` → `Event Open Level by Name and Fade Out`。实际切图由 `W_LoadingScreen` 的 `Open Level (by Name)` / `Open Level (by Object Reference)` 完成。原先按事件图搜索得到零结果，原因是逻辑藏在折叠图里，`list_graphs` 不枚举折叠图。
4. **折叠图需按名二次读取**：`W_CharacterSelection` 的事件图实际只有 4 个折叠节点（`INITIALIZATION`、`LISTENED EVENTS`、`ON VISIBILITY CHANGED`、`NAVIGATION RELATED`），全部逻辑在里面。只查主图会误判为「没有逻辑」。
5. **控件数量的误导性**：`Widgets` 目录 373 个资产里过半数（251）是贴图与 UI 材质，按目录计数会高估 UI 工作量。
6. 手柄/键鼠两套导航共用 `W_Navigable`，键位差异来自 `Data/_Datatables/DT_KeyMappingCorrelation` 与 `Data/PDA_CustomSettings`，配置改动会影响全部菜单，属高风险面。
7. `W_HUD` 的 57 个非接口函数里有 5 个 `Finished_<GUID>` 序列回调桩，属异步加载占位，实际自定义逻辑少于函数计数。
8. **加载界面是跨模块的隐式枢纽**：`W_LoadingScreen` 名义上属于 UI，实际承担全工程唯一的关卡切换，且被 04（重生）、06（读档）两处调用。归到 UI 模块是资产位置决定，不是职责决定。
9. **调试面板属于 `_Debug` 子目录**：`W_Debug_HUD` 读取 `AC_DebugCentral.Components` 动态创建组件槽与 `W_DebugWindow`；`W_DebugWindow` 有 12 个按组件分类的折叠图 + 1 个 `INITIALIZE WINDOW TITLE`，不属于业务 HUD，详见[调试与编辑器工具](../调试与编辑器工具.md)。
10. **`IA_RestMenu_*` 未接入**：6 个休息点输入动作无任何包引用，也没有 `IMC_RestMenu`；`W_RestMenu` 继承 `W_Navigable_InputReader_C`，实际走 `IMC_NavigableMenu` 导航。若后续要做独立休息点键位，需要新建 IMC 并在 `W_RestMenu`/控制器切换上下文，不能只改 `IA_RestMenu_*`。
11. **`W_LevelUpCost` 无包引用**：122 个控件中唯一 `get_referencers` 为 0 的资产（`Widgets/RestMenu/LevelUpMenu/W_LevelUpCost`），可能由父控件运行时代码创建或为预留；清理前需确认。其余 121 个控件均被至少一个包引用。
