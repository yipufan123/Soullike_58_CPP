# Widget 控件索引

本页补齐 `Widgets/` 下 122 个 `WidgetBlueprint` 的控件树规模与关键结构，供[05 UI 与 UMG](Modules/05-UI与UMG.md)和[资产覆盖清单](资产覆盖清单.md)配合使用。数据来自 `unreal.WidgetService.list_components` / `list_animations` 与 `BlueprintService.get_blueprint_info`，日期 2026-12-15；未做 PIE/布局/焦点/命中验证。

## 概览

- 控件资产：**122** 个；控件总数：**2335** 个（`list_components` 读回）。
- 无控件树（抽象/行为基类）：2 个：`W_Navigable`、`W_Navigable_InputReader`。
- 含 Widget 动画的控件：**36** 个（动画数量分布 1–5 个）；无动画 86 个。
- 父类分布：`UserWidget` 101 个、`W_Navigable_InputReader_C` 16 个、`W_Navigable_C` 5 个。
- 包引用为 0 的控件：1 个：`W_LevelUpCost`（`W_LevelUpCost` 可能在运行时由父控件动态创建或为预留，清理前确认）。
- 表格列：「控件/动画」= 控件组件数/Widget 动画数；「函数/变量/图」为 `BlueprintService` 原始计数（含桩）；「引用」为 `AssetRegistry` 包引用数；「结构摘要」列根控件、直接子控件（最多列 6 个）及按钮/滑块/输入框/滚轮槽等交互控件（最多列 8 个）。

## Widgets/Crafting（4 个）

| 控件 | 父类 | 控件/动画 | 函数/变量/图 | 引用 | 结构摘要 |
| --- | --- | ---: | --- | ---: | --- |
| `W_Crafting` | `W_Navigable_InputReader_C` | 108/2 | 26/8/7 | 2 | `CanvasPanel_0`[CanvasPanel] → Main[Overlay], MainBlur[BackgroundBlur], CraftingActionPopup[Overlay] |
| `W_CraftingAction` | `UserWidget` | 57/0 | 16/5/5 | 1 | `SizeBox_38`[SizeBox] → Overlay_1[Overlay]；交互：IncreaseButton(Button)，DecreaseButton(Button)，W_GB_OK(W_GenericButton_C)，W_GB_Cancel(W_GenericButton_C) |
| `W_CraftingEntry` | `UserWidget` | 13/0 | 4/3/2 | 1 | `SizeBox_132`[SizeBox] → VerticalBox_95[VerticalBox] |
| `W_CraftingEntrySimple` | `UserWidget` | 8/0 | 5/3/2 | 1 | `SizeBox_132`[SizeBox] → VerticalBox_95[VerticalBox] |

## Widgets/Equipment（13 个）

| 控件 | 父类 | 控件/动画 | 函数/变量/图 | 引用 | 结构摘要 |
| --- | --- | ---: | --- | ---: | --- |
| `W_Equipment` | `W_Navigable_InputReader_C` | 158/2 | 31/11/7 | 2 | `CanvasPanel_0`[CanvasPanel] → Main[Overlay], MainBlur[BackgroundBlur], ErrorBorder[Border] |
| `W_EquipmentSlot` | `UserWidget` | 10/1 | 12/7/3 | 2 | `SlotSizer`[SizeBox] → MainOverlay[Overlay]；交互：SlotButton(Button) |
| `W_Equipment_Item_AttackPower` | `UserWidget` | 9/0 | 2/0/1 | 1 | `RequiredStatsBox`[Overlay] → VerticalBox_7[VerticalBox], AttackPowerEntriesBox[VerticalBox] |
| `W_Equipment_Item_DamageNegation` | `UserWidget` | 9/0 | 2/0/1 | 1 | `RequiredStatsBox`[Overlay] → VerticalBox_7[VerticalBox], DamageNegationEntriesBox[VerticalBox] |
| `W_Equipment_Item_ItemEffect` | `UserWidget` | 9/0 | 2/0/1 | 1 | `Box`[Overlay] → VerticalBox_7[VerticalBox], ItemEffectText[TextBlock] |
| `W_Equipment_Item_OnUseEffect` | `UserWidget` | 9/0 | 2/0/1 | 1 | `Box`[Overlay] → VerticalBox_7[VerticalBox], OnUseText[TextBlock] |
| `W_Equipment_Item_RequiredStats` | `UserWidget` | 9/0 | 2/0/1 | 1 | `RequiredStatsBox`[Overlay] → VerticalBox_7[VerticalBox], RequiredStatEntriesBox[UniformGridPanel] |
| `W_Equipment_Item_Resistance` | `UserWidget` | 9/0 | 2/0/1 | 1 | `RequiredStatsBox`[Overlay] → VerticalBox_7[VerticalBox], ResistanceEntriesBox[VerticalBox] |
| `W_Equipment_Item_StatScaling` | `UserWidget` | 9/0 | 2/0/1 | 1 | `StatScalingBox`[Overlay] → VerticalBox_7[VerticalBox], StatScalingEntriesBox[UniformGridPanel] |
| `W_Equipment_Item_StatsGranted` | `UserWidget` | 9/0 | 2/0/1 | 1 | `StatScalingBox`[Overlay] → VerticalBox_7[VerticalBox], StatScalingEntriesBox[VerticalBox] |
| `W_ItemInfoEntry` | `UserWidget` | 3/0 | 2/4/1 | 4 | `InfoBox`[HorizontalBox] → EntryText[TextBlock], ValueText[TextBlock] |
| `W_ItemInfoEntry_RequiredStats` | `UserWidget` | 4/0 | 2/3/1 | 1 | `SizeBox_0`[SizeBox] → InfoBox[HorizontalBox] |
| `W_ItemInfoEntry_StatScaling` | `UserWidget` | 4/0 | 2/2/1 | 1 | `SizeBox_0`[SizeBox] → InfoBox[HorizontalBox] |

## Widgets/HUD（20 个）

| 控件 | 父类 | 控件/动画 | 函数/变量/图 | 引用 | 结构摘要 |
| --- | --- | ---: | --- | ---: | --- |
| `W_AbilityDisplay` | `UserWidget` | 10/0 | 4/2/2 | 1 | `SizeBox_37`[SizeBox] → Overlay_31[Overlay] |
| `W_BigScreenMessage` | `UserWidget` | 5/1 | 3/0/1 | 1 | `SizeBox_47`[SizeBox] → Border_70[Border] |
| `W_Boss_Healthbar` | `UserWidget` | 16/2 | 10/4/1 | 1 | `SizeBox_1`[SizeBox] → VerticalBox_0[VerticalBox]；交互：HealthSlider(Slider) |
| `W_Buff` | `UserWidget` | 7/0 | 2/1/1 | 1 | `SizeBox_75`[SizeBox] → Overlay_0[Overlay] |
| `W_CurrencyContainer` | `UserWidget` | 16/1 | 5/1/1 | 2 | `SizeBox_37`[SizeBox] → Overlay_31[Overlay] |
| `W_Dialog` | `UserWidget` | 5/1 | 8/5/6 | 1 | `MainOverlay`[Overlay] → Image_63[Image], RightSideSizer[SizeBox] |
| `W_FirstLootNotification` | `UserWidget` | 13/1 | 5/0/1 | 1 | `SizeBox_27`[SizeBox] → VerticalBox_113[VerticalBox] |
| `W_GameMenu` | `W_Navigable_InputReader_C` | 22/1 | 12/4/4 | 2 | `MainOverlay`[Overlay] → LeftSideSizer[SizeBox], RightSideSizer[SizeBox], SizeBox_73[SizeBox]；交互：W_GMB_Inventory(W_GameMenu_Button_C)，W_GMB_Equipment(W_GameMenu_Button_C)，W_GMB_Crafting(W_GameMenu_Button_C)，W_GMB_Status(W_GameMenu_Button_C)，W_GMB_System(W_GameMenu_Button_C) |
| `W_GameMenu_Button` | `UserWidget` | 11/0 | 8/11/4 | 1 | `OL`[Overlay] → SelectedBorder[Border], EscMenuButton[Button], HorizontalBox_41[HorizontalBox]；交互：EscMenuButton(Button) |
| `W_HUD` | `UserWidget` | 38/5 | 73/4/12 | 17 | `Overlay_0`[Overlay] → ViewportSwitcher[WidgetSwitcher], FadeBorder[Border], AutoSaveIcon[SizeBox]；交互：ItemWheel_LeftHand(W_ItemWheelSlot_C)，ItemWheel_Trinkets(W_ItemWheelSlot_C)，ItemWheel_RightHand(W_ItemWheelSlot_C)，ItemWheel_Tools(W_ItemWheelSlot_C) |
| `W_Interaction` | `W_Navigable_InputReader_C` | 9/1 | 9/2/2 | 2 | `SizeBox_0`[SizeBox] → Overlay_0[Overlay] |
| `W_InteractionError` | `UserWidget` | 6/1 | 5/1/1 | 1 | `SizeBox_0`[SizeBox] → Overlay_0[Overlay] |
| `W_ItemWheelSlot` | `UserWidget` | 13/3 | 18/16/7 | 6 | `WheelOL`[Overlay] → Size[SizeBox] |
| `W_ItemWheel_NextSlot` | `UserWidget` | 11/3 | 6/3/3 | 1 | `SizeBox_0`[SizeBox] → Size[SizeBox] |
| `W_LoadingScreen` | `UserWidget` | 21/2 | 11/4/2 | 4 | `Overlay_0`[Overlay] → Border_0[Border], Overlay_32[Overlay] |
| `W_LootNotification` | `UserWidget` | 9/1 | 5/5/1 | 1 | `SizeBox_30`[SizeBox] → SizeBox_27[SizeBox] |
| `W_Resources` | `UserWidget` | 42/0 | 11/11/2 | 1 | `VerticalBox_1`[VerticalBox] → MainHorizontal[HorizontalBox], BuffsBox[WrapBox]；交互：HealthSlider(Slider)，FocusSlider(Slider)，StaminaSlider(Slider) |
| `W_SkipCinematic` | `W_Navigable_InputReader_C` | 11/0 | 5/3/2 | 1 | `Sizer`[SizeBox] → Overlay[Overlay] |
| `W_StatusEffectBar` | `UserWidget` | 15/1 | 6/1/1 | 1 | `MainOL`[Overlay] → HB[HorizontalBox]；交互：Slider(Slider) |
| `W_StatusEffectNotification` | `UserWidget` | 5/2 | 6/1/1 | 1 | `SizeBox_47`[SizeBox] → Overlay_2[Overlay] |

## Widgets/Inventory（6 个）

| 控件 | 父类 | 控件/动画 | 函数/变量/图 | 引用 | 结构摘要 |
| --- | --- | ---: | --- | ---: | --- |
| `W_Inventory` | `W_Navigable_InputReader_C` | 152/2 | 36/12/12 | 12 | `CanvasPanel_0`[CanvasPanel] → Main[Overlay], W_InventoryAction[W_InventoryAction_C], W_StorageAction[W_InventoryAction_C], MainBlur[BackgroundBlur], ErrorBorder[Border] |
| `W_InventoryAction` | `UserWidget` | 24/0 | 20/3/2 | 1 | `Switcher`[WidgetSwitcher] → MainPanel[SizeBox], AmountActionPanel[W_InventoryActionAmount_C]；交互：W_IAB_Use(W_Inventory_ActionButton_C)，W_IAB_Leave(W_Inventory_ActionButton_C)，W_IAB_Discard(W_Inventory_ActionButton_C)，W_IAB_LeaveAmount(W_Inventory_ActionButton_C)，W_IAB_DiscardAmount(W_Inventory_ActionButton_C) |
| `W_InventoryActionAmount` | `UserWidget` | 32/0 | 14/7/3 | 1 | `SizeBox_28`[SizeBox] → Overlay_0[Overlay]；交互：BtnUp(Button)，BtnDown(Button)，W_GB_YES(W_GenericButton_C)，W_GB_NO(W_GenericButton_C) |
| `W_InventorySlot` | `UserWidget` | 10/1 | 18/12/6 | 8 | `SlotSizer`[SizeBox] → MainOverlay[Overlay]；交互：SlotButton(Button) |
| `W_Inventory_ActionButton` | `UserWidget` | 5/0 | 8/6/4 | 1 | `Overlay_0`[Overlay] → Btn[Border], UseButton[Button]；交互：UseButton(Button) |
| `W_Inventory_CategoryEntry` | `UserWidget` | 6/0 | 8/4/3 | 2 | `Overlay_36`[Overlay] → SizeBox_48[SizeBox], Button[Button]；交互：Button(Button) |

## Widgets/MainMenu（12 个）

| 控件 | 父类 | 控件/动画 | 函数/变量/图 | 引用 | 结构摘要 |
| --- | --- | ---: | --- | ---: | --- |
| `W_CharacterSelection` | `W_Navigable_InputReader_C` | 36/1 | 13/6/5 | 2 | `CanvasPanel_0`[CanvasPanel] → Main[Overlay], MainBlur[BackgroundBlur] |
| `W_CharacterSelectionCard` | `UserWidget` | 26/0 | 9/4/5 | 1 | `SizeBox_149`[SizeBox] → Overlay_0[Overlay]；交互：CardBtn(Button) |
| `W_CharacterSelection_StatEntry` | `UserWidget` | 4/0 | 2/2/1 | 1 | `Overlay_0`[Overlay] → HorizontalBox[HorizontalBox] |
| `W_CreditEntry` | `UserWidget` | 4/0 | 3/1/1 | 1 | `SizeBox_0`[SizeBox] → VerticalBox_21[VerticalBox] |
| `W_CreditEntry_Extra` | `UserWidget` | 5/0 | 2/1/1 | 1 | `SizeBox_0`[SizeBox] → VerticalBox_21[VerticalBox] |
| `W_CreditEntry_Sub` | `UserWidget` | 4/0 | 3/1/1 | 1 | `SizeBox_0`[SizeBox] → HorizontalBox_0[HorizontalBox] |
| `W_CreditEntry_Sub_NameEntry` | `UserWidget` | 1/0 | 3/1/1 | 1 | `CreditName`[TextBlock] |
| `W_Credits` | `W_Navigable_C` | 4/1 | 15/6/5 | 2 | `MainScroll`[ScrollBox] → ExtraBefore[VerticalBox], CreditEntries[VerticalBox], ExtraEnd[VerticalBox] |
| `W_LoadGame` | `W_Navigable_InputReader_C` | 36/1 | 11/3/4 | 2 | `CanvasPanel_0`[CanvasPanel] → Main[Overlay], MainBlur[BackgroundBlur] |
| `W_LoadGame_Entry` | `UserWidget` | 27/0 | 8/6/3 | 1 | `SizeBox_149`[SizeBox] → Overlay_0[Overlay]；交互：EntryBtn(Button) |
| `W_MainMenu` | `W_Navigable_C` | 26/2 | 32/6/4 | 1 | `Overlay_0`[Overlay] → MenuStuff[Overlay], W_CharacterSelection[W_CharacterSelection_C], W_Credits[W_Credits_C], W_Settings[W_Settings_C], W_LoadGame[W_LoadGame_C]；交互：BtnContinue(W_MainMenu_Button_C)，BtnLoadGame(W_MainMenu_Button_C)，BtnNewGame(W_MainMenu_Button_C)，BtnSettings(W_MainMenu_Button_C)，BtnCredits(W_MainMenu_Button_C)，BtnQuitGame(W_MainMenu_Button_C) |
| `W_MainMenu_Button` | `UserWidget` | 5/1 | 10/4/3 | 1 | `Sizer`[SizeBox] → Overlay_0[Overlay]；交互：Button(Button) |

## Widgets/Radar（3 个）

| 控件 | 父类 | 控件/动画 | 函数/变量/图 | 引用 | 结构摘要 |
| --- | --- | ---: | --- | ---: | --- |
| `W_Radar` | `UserWidget` | 8/0 | 4/2/5 | 3 | `SizeBox_22`[SizeBox] → Overlay_1[Overlay] |
| `W_Radar_Cardinal` | `UserWidget` | 7/0 | 2/2/1 | 2 | `VerticalBox_0`[VerticalBox] → SizeBox_28[SizeBox], SizeBox[SizeBox] |
| `W_Radar_TrackedElement` | `UserWidget` | 5/0 | 3/3/1 | 3 | `VerticalBox_0`[VerticalBox] → SizeBox_28[SizeBox], Sizer[SizeBox] |

## Widgets/RestMenu（4 个）

| 控件 | 父类 | 控件/动画 | 函数/变量/图 | 引用 | 结构摘要 |
| --- | --- | ---: | --- | ---: | --- |
| `W_RestMenu` | `W_Navigable_InputReader_C` | 46/5 | 27/7/6 | 2 | `Overlay_0`[Overlay] → RestMenu[CanvasPanel], W_LevelUp[W_LevelUp_C]；交互：W_RMB_Rest(W_RestMenu_Button_C)，W_RMB_Levelup(W_RestMenu_Button_C)，W_RMB_SortChest(W_RestMenu_Button_C)，W_RMB_Leave(W_RestMenu_Button_C)，BackButton(Button) |
| `W_RestMenu_Button` | `UserWidget` | 4/0 | 8/5/4 | 2 | `OL`[Overlay] → BtnBorder[Border], Txt[TextBlock], Btn[Button]；交互：Btn(Button) |
| `W_RestMenu_TimeEntry` | `UserWidget` | 6/0 | 9/5/4 | 1 | `VerticalBox_0`[VerticalBox] → Overlay[Overlay], Border_7[Border]；交互：Btn(Button) |
| `W_TimePass` | `UserWidget` | 6/0 | 4/6/3 | 1 | `Border_17`[Border] → CanvasPanel_33[CanvasPanel] |

## Widgets/RestMenu/LevelUpMenu（7 个）

| 控件 | 父类 | 控件/动画 | 函数/变量/图 | 引用 | 结构摘要 |
| --- | --- | ---: | --- | ---: | --- |
| `W_CurrencyEntry` | `UserWidget` | 8/0 | 3/1/1 | 4 | `CurrencyBox`[HorizontalBox] → Name[W_StatEntry_StatName_C], Spacer_377[Spacer], ButtonDecrease[Button], Value[TextBlock], ButtonIncrease[Button]；交互：ButtonDecrease(Button)，ButtonIncrease(Button) |
| `W_LevelCurrencyBlock_LevelUp` | `UserWidget` | 25/0 | 7/3/2 | 1 | `SizeBox_33`[SizeBox] → Overlay_42[Overlay] |
| `W_LevelEntry` | `UserWidget` | 8/0 | 3/1/1 | 4 | `CurrencyBox`[HorizontalBox] → Name[W_StatEntry_StatName_C], Spacer_377[Spacer], ButtonDecrease[Button], Value[TextBlock], ButtonIncrease[Button]；交互：ButtonDecrease(Button)，ButtonIncrease(Button) |
| `W_LevelUp` | `W_Navigable_InputReader_C` | 102/1 | 26/10/6 | 2 | `CanvasPanel_0`[CanvasPanel] → Main[Overlay], MainBlur[BackgroundBlur]；交互：ConfirmButton(Button) |
| `W_LevelUpCost` | `UserWidget` | 8/0 | 2/1/1 | 0 | `CurrencyBox`[HorizontalBox] → Name[W_StatEntry_StatName_C], Spacer_377[Spacer], ButtonDecrease[Button], Value[TextBlock], ButtonIncrease[Button]；交互：ButtonDecrease(Button)，ButtonIncrease(Button) |
| `W_StatBlock_LevelUp` | `UserWidget` | 5/0 | 6/5/3 | 1 | `SizeBox_33`[SizeBox] → Overlay_42[Overlay] |
| `W_StatEntry_LevelUp` | `UserWidget` | 17/0 | 18/11/5 | 2 | `Overlay_0`[Overlay] → SizeBox_0[SizeBox]；交互：ButtonDecrease(Button)，ButtonIncrease(Button) |

## Widgets/SettingsMenu（12 个）

| 控件 | 父类 | 控件/动画 | 函数/变量/图 | 引用 | 结构摘要 |
| --- | --- | ---: | --- | ---: | --- |
| `W_Settings` | `W_Navigable_InputReader_C` | 83/2 | 32/9/7 | 5 | `CanvasPanel_0`[CanvasPanel] → SettingsSwitcher[WidgetSwitcher], MainBlur[BackgroundBlur]；交互：W_GB_Quit(W_GenericButton_C)，W_GB_Desktop(W_GenericButton_C) |
| `W_Settings_CategoryEntry` | `UserWidget` | 6/0 | 7/8/3 | 1 | `Overlay_36`[Overlay] → SizeBox_48[SizeBox], Button[Button]；交互：Button(Button) |
| `W_Settings_CenteredText` | `UserWidget` | 2/0 | 2/0/1 | 1 | `ScaleBox_45`[ScaleBox] → Text[TextBlock] |
| `W_Settings_ControlEntry` | `W_Navigable_InputReader_C` | 7/0 | 3/2/2 | 1 | `HeightScaler`[SizeBox] → BackgroundBorder[Border] |
| `W_Settings_ControlsDisplay` | `UserWidget` | 22/0 | 2/2/1 | 1 | `Scaler`[ScaleBox] → CanvasPanel_0[CanvasPanel] |
| `W_Settings_Entry` | `UserWidget` | 22/0 | 32/16/15 | 1 | `HeightScaler`[SizeBox] → BackgroundBorder[Border]；交互：W_GB_Btn(W_GenericButton_C)，DecreaseButton(Button)，IncreaseButton(Button)，IKS_KBM(InputKeySelector)，IKS_Gamepad(InputKeySelector)，Slider(Slider) |
| `W_Settings_InputKeySelector` | `W_Navigable_C` | 7/0 | 8/11/6 | 1 | `Overlay_1`[Overlay] → KeySelectorBorder[Border], ErrorBorder[Border] |
| `W_Settings_KeyMapping` | `W_Navigable_InputReader_C` | 64/2 | 5/5/2 | 1 | `CanvasPanel_0`[CanvasPanel] → Main[Overlay], MainBlur[BackgroundBlur] |
| `W_Settings_KeyMapping_Category` | `UserWidget` | 4/0 | 2/1/1 | 1 | `VerticalBox_0`[VerticalBox] → CategoryText[TextBlock], SizeBox_0[SizeBox] |
| `W_Settings_KeyMapping_Entry` | `W_Navigable_C` | 15/0 | 14/12/6 | 1 | `HeightScaler`[SizeBox] → BackgroundBorder[Border]；交互：ResetBtn(Button)，IKS_KBM_Visual(W_Settings_InputKeySelector_C)，IKS_KBM(InputKeySelector)，IKS_Gamepad_Visual(W_Settings_InputKeySelector_C)，IKS_Gamepad(InputKeySelector) |
| `W_Settings_PlayerCard` | `UserWidget` | 23/0 | 4/1/1 | 1 | `PlayerCardSizer`[SizeBox] → Border_250[Border] |
| `W_Settings_QuitConfirmation` | `UserWidget` | 12/0 | 7/3/3 | 2 | `SizeBox_79`[SizeBox] → Overlay_247[Overlay]；交互：W_GB_YES(W_GenericButton_C)，W_GB_NO(W_GenericButton_C) |

## Widgets/Stats（5 个）

| 控件 | 父类 | 控件/动画 | 函数/变量/图 | 引用 | 结构摘要 |
| --- | --- | ---: | --- | ---: | --- |
| `W_CategoryEntry` | `UserWidget` | 3/0 | 2/1/1 | 3 | `CategoryEntryExpandable`[ExpandableArea] |
| `W_StatBlock` | `UserWidget` | 5/0 | 6/3/3 | 4 | `SizeBox_33`[SizeBox] → Overlay_42[Overlay] |
| `W_StatEntry` | `UserWidget` | 10/0 | 6/5/3 | 6 | `Overlay_0`[Overlay] → SizeBox_0[SizeBox]；交互：ButtonDecrease(Button)，ButtonIncrease(Button) |
| `W_StatEntry_StatName` | `UserWidget` | 1/0 | 2/2/1 | 8 | `StatName`[TextBlock] |
| `W_StatEntry_Status` | `UserWidget` | 6/0 | 6/3/3 | 1 | `Overlay_0`[Overlay] → SizeBox_0[SizeBox] |

## Widgets/Status（3 个）

| 控件 | 父类 | 控件/动画 | 函数/变量/图 | 引用 | 结构摘要 |
| --- | --- | ---: | --- | ---: | --- |
| `W_Status` | `W_Navigable_InputReader_C` | 91/1 | 8/5/3 | 2 | `CanvasPanel_0`[CanvasPanel] → Main[Overlay], MainBlur[BackgroundBlur] |
| `W_Status_LevelCurrencyBlock` | `UserWidget` | 15/0 | 2/3/1 | 1 | `SizeBox_33`[SizeBox] → Overlay_42[Overlay] |
| `W_Status_StatBlock` | `UserWidget` | 5/0 | 6/3/3 | 1 | `SizeBox_33`[SizeBox] → Overlay_42[Overlay] |

## Widgets/Utility（18 个）

| 控件 | 父类 | 控件/动画 | 函数/变量/图 | 引用 | 结构摘要 |
| --- | --- | ---: | --- | ---: | --- |
| `W_BrowserFilterEntry` | `UserWidget` | 3/0 | 4/1/2 | 1 | `SizeBox_0`[SizeBox] → Button_182[Button]；交互：Button_182(Button) |
| `W_Browser_Action` | `UserWidget` | 18/0 | 9/5/5 | 1 | `SizeBox_44`[SizeBox] → Overlay_38[Overlay] |
| `W_Browser_Action_Tooltip` | `UserWidget` | 19/0 | 2/2/1 | 1 | `SizeBox_23`[SizeBox] → Overlay_55[Overlay] |
| `W_Browser_Animset` | `UserWidget` | 18/0 | 10/5/6 | 1 | `SizeBox_44`[SizeBox] → Overlay_38[Overlay] |
| `W_Browser_AnimsetTooltip` | `UserWidget` | 19/0 | 2/2/1 | 1 | `SizeBox_23`[SizeBox] → Overlay_55[Overlay] |
| `W_Browser_Animset_OwnerEntry` | `UserWidget` | 1/0 | 2/1/1 | 1 | `OwnerItemAsset`[TextBlock] |
| `W_Browser_Categories` | `UserWidget` | 9/0 | 4/3/2 | 1 | `SizeBox_44`[SizeBox] → Overlay_38[Overlay] |
| `W_Browser_CategoryEntry` | `UserWidget` | 3/0 | 4/2/2 | 1 | `SizeBox_0`[SizeBox] → Button_19[Button]；交互：Button_19(Button) |
| `W_Browser_Item` | `UserWidget` | 17/0 | 9/4/5 | 1 | `SizeBox_44`[SizeBox] → Overlay_38[Overlay] |
| `W_Browser_StatusEffect` | `UserWidget` | 18/0 | 9/5/5 | 1 | `SizeBox_44`[SizeBox] → Overlay_38[Overlay] |
| `W_Browser_StatusEffect_Tooltip` | `UserWidget` | 19/0 | 2/2/1 | 1 | `SizeBox_23`[SizeBox] → Overlay_55[Overlay] |
| `W_Browser_Tooltip` | `UserWidget` | 28/0 | 2/1/1 | 1 | `SizeBox_23`[SizeBox] → Overlay_55[Overlay] |
| `W_Browser_WeaponAbility` | `UserWidget` | 18/0 | 9/4/5 | 1 | `SizeBox_44`[SizeBox] → Overlay_38[Overlay] |
| `W_Browser_WeaponAbility_Tooltip` | `UserWidget` | 19/0 | 2/1/1 | 1 | `SizeBox_23`[SizeBox] → Overlay_55[Overlay] |
| `W_Error` | `UserWidget` | 9/1 | 5/9/2 | 13 | `Sizer`[SizeBox] → Overlay_30[Overlay]；交互：OkButton(Button) |
| `W_Utility_Asset` | `UserWidget` | 18/0 | 10/4/5 | 1 | `SizeBox_44`[SizeBox] → Overlay_38[Overlay] |
| `W_Utility_AssetTooltip` | `UserWidget` | 16/0 | 2/2/1 | 2 | `SizeBox_23`[SizeBox] → Overlay_55[Overlay] |
| `W_Utility_Component` | `UserWidget` | 17/0 | 9/4/6 | 1 | `SizeBox_44`[SizeBox] → Overlay_38[Overlay] |

## Widgets/Vendor（4 个）

| 控件 | 父类 | 控件/动画 | 函数/变量/图 | 引用 | 结构摘要 |
| --- | --- | ---: | --- | ---: | --- |
| `W_NPC_Window` | `W_Navigable_InputReader_C` | 32/1 | 20/8/5 | 2 | `Overlay_0`[Overlay] → NpcWindow[CanvasPanel], W_Vendor[W_NPC_Window_Vendor_C]；交互：W_RMB_Buy(W_RestMenu_Button_C)，W_RMB_Sell(W_RestMenu_Button_C)，W_RMB_Talk(W_RestMenu_Button_C)，W_RMB_Leave(W_RestMenu_Button_C) |
| `W_NPC_Window_Vendor` | `W_Navigable_InputReader_C` | 120/2 | 27/10/8 | 2 | `CanvasPanel_0`[CanvasPanel] → Main[Overlay], MainBlur[BackgroundBlur], VendorActionPopup[Overlay] |
| `W_VendorAction` | `UserWidget` | 42/0 | 18/10/7 | 1 | `SizeBox_38`[SizeBox] → Overlay_1[Overlay]；交互：IncreaseButton(Button)，DecreaseButton(Button)，W_GB_OK(W_GenericButton_C)，W_GB_Cancel(W_GenericButton_C) |
| `W_VendorSlot` | `UserWidget` | 14/1 | 17/13/6 | 2 | `VerticalBox_0`[VerticalBox] → SlotSizer[SizeBox], PriceBox[HorizontalBox]；交互：SlotButton(Button) |

## Widgets/World（3 个）

| 控件 | 父类 | 控件/动画 | 函数/变量/图 | 引用 | 结构摘要 |
| --- | --- | ---: | --- | ---: | --- |
| `W_EnemyHealthbar` | `UserWidget` | 15/1 | 7/4/1 | 1 | `SizeBox_1`[SizeBox] → VerticalBox_0[VerticalBox]；交互：HealthSlider(Slider) |
| `W_TargetExecutionIndicator` | `UserWidget` | 3/1 | 3/0/1 | 1 | `SizeBox_31`[SizeBox] → Overlay_2[Overlay] |
| `W_TargetLock` | `UserWidget` | 3/0 | 0/0/1 | 1 | `SizeBox_31`[SizeBox] → Overlay_2[Overlay] |

## Widgets/_Debug（4 个）

| 控件 | 父类 | 控件/动画 | 函数/变量/图 | 引用 | 结构摘要 |
| --- | --- | ---: | --- | ---: | --- |
| `W_DebugWindow` | `UserWidget` | 18/0 | 38/7/24 | 1 | `CanvasPanel_27`[CanvasPanel] → Overlay_0[Overlay]；交互：BorderBtn(Button)，ScaleBtnRight(Button)，ScaleBtnLeft(Button)，ScaleBtnDown(Button)，ScaleBtnCornerRight(Button)，ScaleBtnCornerLeft(Button) |
| `W_Debug_ComponentSlot` | `UserWidget` | 4/0 | 4/2/2 | 1 | `SizeBox_0`[SizeBox] → SizeBox_98[SizeBox]；交互：ComponentBtn(Button) |
| `W_Debug_ComponentTooltip` | `UserWidget` | 7/0 | 2/1/1 | 1 | `SizeBox_23`[SizeBox] → Overlay_55[Overlay] |
| `W_Debug_HUD` | `UserWidget` | 8/0 | 5/2/2 | 1 | `CanvasPanel_37`[CanvasPanel] → CanvasPanel_0[CanvasPanel], Border_0[Border], ControlPanel[Border] |

## Widgets/_Generic（4 个）

| 控件 | 父类 | 控件/动画 | 函数/变量/图 | 引用 | 结构摘要 |
| --- | --- | ---: | --- | ---: | --- |
| `W_GenericButton` | `UserWidget` | 4/0 | 9/12/4 | 7 | `Overlay_0`[Overlay] → ButtonBorder[Border], Button[Button]；交互：Button(Button) |
| `W_GenericError` | `UserWidget` | 9/0 | 6/2/2 | 2 | `SizeBox_79`[SizeBox] → Overlay_247[Overlay]；交互：W_GB_OK(W_GenericButton_C) |
| `W_Navigable` | `UserWidget` | 0/0 | 1/2/2 | 17 | —（无控件树） |
| `W_Navigable_InputReader` | `W_Navigable_C` | 0/0 | 6/2/3 | 16 | —（无控件树） |

## 使用备注

- 顶层页面（`W_HUD`、`W_MainMenu`、`W_GameMenu`、`W_Inventory`、`W_Equipment`、`W_Settings`、`W_RestMenu`、`W_NPC_Window` 等）的完整控件树/关键容器已在[05 UI 与 UMG](Modules/05-UI与UMG.md)展开；本页覆盖其余条目控件、弹窗、通知与子组件。
- 多数条目控件（`W_Settings_Entry`、`W_Equipment_Item_*`、`W_StatEntry_*`、`W_InventorySlot`、`W_RestMenu_Button` 等）由父页面动态创建并绑定数据，单独看控件树只能确认布局组件，事件绑定与显示逻辑仍需回到对应蓝图/父控件读图。
- 控件树不含运行时可见性、输入模式、焦点和命中测试结果；这些需要 PIE/截图验证。

[返回模块索引](Modules/README.md) · [05 UI 与 UMG](Modules/05-UI与UMG.md) · [资产覆盖清单](资产覆盖清单.md)
