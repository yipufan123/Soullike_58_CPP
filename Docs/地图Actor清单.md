# 地图 Actor 清单

本页补齐地图与场景摆放盲区：通过 `EditorAssetLibrary.load_asset` 加载地图资产、读取 `WorldSettings`、`unreal.GameplayStatics.get_all_actors_of_class(world, Actor)` 与 `BlueprintService` 关卡蓝图节点读回，**未切换当前编辑器地图**（仍为 `L_Demo_Showcase`），未运行 PIE。核实日期 2026-12-15。

## 地图总览

| 地图 | Actor 数 | WorldSettings `default_game_mode` | 关卡蓝图 EventGraph | 依赖包数 |
| --- | --- | --- | --- | --- |
| `/Game/SoulslikeFramework/Maps/L_Demo_Menu` | 7 | `GM_Menu_SoulslikeFramework_C` | 2 个节点 | 8 |
| `/Game/SoulslikeFramework/Maps/L_Demo_Showcase` | 106 | `None（回退 GlobalDefaultGameMode=GM_SoulslikeFramework_C）` | 20 个节点 | 147 |

- `L_Demo_Menu` 的 `WorldSettings.default_game_mode` 明确覆盖为 `GM_Menu_SoulslikeFramework_C`；`L_Demo_Showcase` 未覆盖，回退到工程默认 `GM_SoulslikeFramework_C`。两图 `kill_z=-1048575`、`world_to_meters=100`。
- 两张地图的关卡蓝图都只有 `EventGraph`：`L_Demo_Menu` 只有 `事件BeginPlay`、`事件Tick` 两个空事件节点；`L_Demo_Showcase` 的 20 个节点负责 HUD 引用、`SwitchHUD` 自定义事件、`FirstTimeOnDemoLevel?` 判断、`W_HUD > Event Toggle Cinematic Mode`、生成 `B_SequenceActor` 并绑定 `On Sequence Finished`。
- 当前读回的 Actor 路径全部位于各自地图的 `PersistentLevel`，没有 `__ExternalActors__` 路径（`L_Demo_Showcase` 的编辑器 `EditorActorSubsystem` 98 个 Actor 与 GameplayStatics 106 个 Actor 的差值来自 `WorldSettings`、`Brush`、`DefaultPhysicsVolume`、`L_Demo_Showcase_C`、`AbstractNavData`、`BuoyancyManager`、`GameplayDebuggerPlayerManager` 等系统/关卡辅助 Actor）。
- **5 个 `__ExternalActors__` 遗留包已核实**：路径都在 `/Game/__ExternalActors__/SoulslikeFramework/Maps/L_Demo/...`，依赖旧地图 `/Game/SoulslikeFramework/Maps/L_Demo`（当前 `does_asset_exist=False`）及不存在的旧资产 `B_Door_Prison`、`B_AnimationDebugActor`、`B_EQS_TestPawn`、`EQS_Strafe`；`load_asset` 无法单独加载，也不被 `L_Demo_Menu` / `L_Demo_Showcase` 引用，属于旧投影/旧地图迁移遗留包，清理前仍需确认版本管理/重定向要求。

## `L_Demo_Menu`（7 个 Actor）

| 类 | Label | 位置 (X,Y,Z) | 关键属性/说明 |
| --- | --- | --- | --- |
| `Actor` | `Actor` | 0.0, 0.0, 0.0 | 引擎调试绘制 Actor |
| `AmbientSound` | `SW_MainMenu01` | 849.4, 598.9, -144.8 | 环境音 `SW_MainMenu01` |
| `Brush` | `Brush0` | 0.0, 0.0, 0.0 | 默认画刷 |
| `DefaultPhysicsVolume` | `DefaultPhysicsVolume0` | 0.0, 0.0, 0.0 | 默认物理体积 |
| `L_Demo_Menu_C` | `L_Demo_Menu0` | 0.0, 0.0, 0.0 | 关卡蓝图对象 |
| `NiagaraActor` | `NS_FireParticles` | 0.0, 0.0, 0.0 | 火焰粒子 `NS_FireParticles` |
| `WorldSettings` | `WorldSettings` | 0.0, 0.0, 0.0 | `default_game_mode=GM_Menu_SoulslikeFramework_C` |

## `L_Demo_Showcase`（106 个 Actor）

### 类分布

| 类 | 数量 | 类 | 数量 |
| --- | --- | --- | --- |
| `B_PickupItem_C` | 16 | `B_DemoDisplay_C` | 15 |
| `B_Torch_C` | 8 | `B_StatusEffectArea_C` | 7 |
| `B_StatusEffectOneShot_C` | 7 | `B_Destructible_C` | 6 |
| `BlockingVolume` | 3 | `B_Container_C` | 2 |
| `B_Item_AI_Weapon_BossMace_C` | 2 | `StaticMeshActor` | 2 |
| `AbstractNavData` | 1 | `Actor` | 1 |
| `B_BossDoor_C` | 1 | `B_DeathTrigger_C` | 1 |
| `B_DemoRoom_C` | 1 | `B_Demo_TimeSlider_C` | 1 |
| `B_Door_Demo_C` | 1 | `B_Item_AI_Weapon_Greatsword_C` | 1 |
| `B_Item_AI_Weapon_Sword_C` | 1 | `B_Item_Lantern_C` | 1 |
| `B_Item_Weapon_Greatsword_C` | 1 | `B_Item_Weapon_Katana_C` | 1 |
| `B_Item_Weapon_PoisonSword_C` | 1 | `B_Item_Weapon_Shield_C` | 1 |
| `B_Item_Weapon_SwordExample01_C` | 1 | `B_Item_Weapon_SwordExample02_C` | 1 |
| `B_Ladder_C` | 1 | `B_LocationActor_C` | 1 |
| `B_RestingPoint_C` | 1 | `B_ShowcaseEnemy_ExitCombat_C` | 1 |
| `B_ShowcaseEnemy_StatDisplay_C` | 1 | `B_SkyManager_C` | 1 |
| `B_Soulslike_Boss_Malgareth_C` | 1 | `B_Soulslike_Enemy_Guard_C` | 1 |
| `B_Soulslike_Enemy_Showcase_C` | 1 | `B_Soulslike_NPC_ShowcaseGuide_C` | 1 |
| `B_Soulslike_NPC_ShowcaseVendor_C` | 1 | `Brush` | 1 |
| `BuoyancyManager` | 1 | `CineCameraActor` | 1 |
| `DefaultPhysicsVolume` | 1 | `GameplayDebuggerPlayerManager` | 1 |
| `L_Demo_Showcase_C` | 1 | `NavMeshBoundsVolume` | 1 |
| `PlayerStart` | 1 | `PostProcessVolume` | 1 |
| `RecastNavMesh` | 1 | `WorldSettings` | 1 |

### 关键实例摘要

- **交互物/门**：`B_Door_Boss`（`B_BossDoor_C`，`locked=False`、无钥匙需求、`OpenForwards?=False`）；`B_DoorDemo`（`B_Door_Demo_C`，`locked=True`、需要 `DA_PrisonKey x1`、`OpenForwards?=False`）；`B_RestingPoint`（`LocationName=Demo Resting Point`、`InteractionText=Rest at`）；`B_Ladder`（`Climb`）；`B_Container` / `B_Container2`（`Open`）；`B_Demo_TimeSlider`（`Grab`）。
- **位置标记**：`B_LocationActor` 的 `LocationTag=SoulslikeFramework.GameplayLocations.DemoEnd`。
- **拾取物（16 个 `B_PickupItem_C`）**：`B_PickupItem`→`DA_Lantern`×1；`B_PickupItem2`→`DA_ExampleHat`×1；`B_PickupItem4`→`DA_ExampleArmor02`×1；`B_PickupItem5`→`DA_ExampleBracers`×1；`B_PickupItem6`→`DA_ExampleGreaves`×1；`B_PickupItem7`→`DA_ExampleHelmet`×1；`B_PickupItem8`→`DA_ExampleTalisman`×1；`B_PickupItem9`→`DA_Greatsword`×1；`B_PickupItem10`→`DA_PrisonKey`×1；`B_PickupItem11`→`DA_Katana`×1；`B_PickupItem12`→`DA_PoisonSword`×1；`B_PickupItem13`→`DA_Sword02`×1；`B_PickupItem14`→`DA_Sword01`×1；`B_PickupItem15`→`DA_Shield01`×1；`B_PickupItem16`→`DA_ThrowingKnife`×20；`B_PickupItem19`→`DA_ExampleArmor`×1。
- **状态效果展示（7 个 `B_StatusEffectArea_C` + 7 个 `B_StatusEffectOneShot_C`）**：区域 Actor 依次为 `Bleed`、`Poison`、`Frostbite`、`Corruption`、`Burn`、`Madness`、`Plague`（`rank=1`）；一次性 Actor `B_StatusEffectArea8..14` 按同样顺序为 `Bleed`、`Poison`、`Frostbite`、`Corruption`、`Burn`、`Madness`、`Plague`（`rank=1`、`amount=25`）。
- **敌人与武器**：`B_Soulslike_Boss_Malgareth`、`B_Soulslike_Enemy_Guard`、`B_Soulslike_Enemy_Showcase`、展示敌人 `B_ShowcaseEnemy_ExitCombat` / `B_ShowcaseEnemy_StatDisplay`；场景中放置 AI 武器 `B_Item_AI_Weapon_BossMace`×2（`item_data=DA_BossMace`）、`B_Item_AI_Weapon_Greatsword`（`DA_Greatsword`）、`B_Item_AI_Weapon_Sword`（`DA_Sword02`）；玩家武器 6 把（Greatsword/Katana/PoisonSword/Shield/SwordExample01/SwordExample02，`ItemInfo` 为默认空值）+ 灯笼 `B_Item_Lantern`。
- **NPC 与展示**：`B_Soulslike_NPC_ShowcaseGuide`、`B_Soulslike_NPC_ShowcaseVendor`；`B_DemoRoom`、`B_DemoDisplay`×15、`B_Demo_TimeSlider`、`B_Destructible`×6、`B_Torch`×8、`B_DeathTrigger`、`B_SkyManager`。

### 全部 Actor（按类分组，共 106 个）

#### `AbstractNavData`（1 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `AbstractNavData-Default` | 0.0, 0.0, 0.0 | — |

#### `Actor`（1 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `Actor` | 0.0, 0.0, 0.0 | — |

#### `B_BossDoor_C`（1 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `B_Door_Boss` | 20250.0, 0.0, 0.0 | interaction_text="Go through"; open_forwards=False; locked=False; required_items=none |

#### `B_Container_C`（2 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `B_Container` | 5841.5, -662.7, 10.0 | interaction_text="Open" |
| `B_Container2` | 6159.1, -562.3, 10.0 | interaction_text="Open" |

#### `B_DeathTrigger_C`（1 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `B_DeathTrigger` | 12550.0, -620.0, -7050.0 | — |

#### `B_DemoDisplay_C`（15 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `BP_DemoDisplay31` | 1460.0, -900.0, 0.0 | — |
| `BP_DemoDisplay32` | 2460.0, -900.0, 0.0 | — |
| `BP_DemoDisplay33` | 2480.0, 800.0, 0.0 | — |
| `BP_DemoDisplay34` | 4960.0, -900.0, 0.0 | — |
| `BP_DemoDisplay35` | 3470.0, -900.0, 0.0 | — |
| `BP_DemoDisplay36` | 6970.0, -900.0, 0.0 | — |
| `BP_DemoDisplay37` | 5960.0, -900.0, 0.0 | — |
| `BP_DemoDisplay38` | 7970.0, -900.0, 0.0 | — |
| `BP_DemoDisplay41` | 10980.0, 800.0, 0.0 | — |
| `BP_DemoDisplay42` | 10980.0, -800.0, 0.0 | — |
| `BP_DemoDisplay43` | 7970.0, 900.0, 0.0 | — |
| `BP_DemoDisplay44` | 14520.0, 1700.0, 0.0 | — |
| `BP_DemoDisplay45` | 14520.0, -1700.0, 0.0 | — |
| `BP_DemoDisplay46` | 5480.0, 800.0, 0.0 | — |
| `BP_DemoDisplay47` | 6970.0, 900.0, 0.0 | — |

#### `B_DemoRoom_C`（1 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `BP_DemoRoom4` | 0.0, 0.0, 0.0 | tags=World |

#### `B_Demo_TimeSlider_C`（1 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `B_Demo_TimeSlider` | 13915.5, -1505.1, 10.0 | interaction_text="Grab" |

#### `B_Destructible_C`（6 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `B_Destructible` | 6000.0, 562.3, 9.1 | — |
| `B_Destructible2` | 5800.0, 562.3, 9.1 | — |
| `B_Destructible3` | 5600.0, 562.3, 9.1 | — |
| `B_Destructible4` | 5400.0, 562.3, 9.1 | — |
| `B_Destructible5` | 5200.0, 562.3, 9.1 | — |
| `B_Destructible6` | 5000.0, 562.3, 9.1 | — |

#### `B_Door_Demo_C`（1 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `B_DoorDemo` | 6878.6, -641.5, 10.0 | interaction_text="Open"; open_forwards=False; locked=True; required_items=DA_PrisonKey x1 |

#### `B_Item_AI_Weapon_BossMace_C`（2 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `B_Item_AI_Weapon_BossMace1149` | 23450.1, 31.6, 89.4 | item_data=DA_BossMace |
| `B_Item_AI_Weapon_BossMace1150` | 23610.8, -64.6, 83.9 | item_data=DA_BossMace |

#### `B_Item_AI_Weapon_Greatsword_C`（1 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `B_Item_AI_Weapon_Greatsword384` | 17217.2, -42.8, 110.7 | item_data=DA_Greatsword |

#### `B_Item_AI_Weapon_Sword_C`（1 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `B_Item_AI_Weapon_Sword194` | 7020.4, 561.1, 119.3 | item_data=DA_Sword02 |

#### `B_Item_Lantern_C`（1 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `B_Item_Lantern` | 2450.0, -640.0, 80.0 | — |

#### `B_Item_Weapon_Greatsword_C`（1 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `B_Item_Weapon_Greatsword` | 3320.0, -630.0, 40.0 | — |

#### `B_Item_Weapon_Katana_C`（1 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `B_Item_Weapon_Katana` | 3400.0, -630.0, 40.0 | — |

#### `B_Item_Weapon_PoisonSword_C`（1 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `B_Item_Weapon_PoisonSword` | 3450.0, -630.0, 40.0 | — |

#### `B_Item_Weapon_Shield_C`（1 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `B_Item_Weapon_SwordExample2` | 3625.0, -630.0, 67.8 | — |

#### `B_Item_Weapon_SwordExample01_C`（1 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `B_Item_Weapon_SwordExample01` | 3550.0, -630.0, 40.0 | — |

#### `B_Item_Weapon_SwordExample02_C`（1 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `B_Item_Weapon_SwordExample02` | 3500.0, -630.0, 40.0 | — |

#### `B_Ladder_C`（1 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `B_Ladder` | 7966.1, -756.3, -1.0 | interaction_text="Climb" |

#### `B_LocationActor_C`（1 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `B_LocationActor` | 20758.9, 662.0, 5.3 | location_tag=SoulslikeFramework.GameplayLocations.DemoEnd |

#### `B_PickupItem_C`（16 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `B_PickupItem` | 1360.0, -660.0, 150.0 | item=DA_Lantern; count=1 |
| `B_PickupItem10` | 7104.5, -645.1, 31.2 | item=DA_PrisonKey; count=1 |
| `B_PickupItem11` | 3324.0, -541.2, 48.0 | item=DA_Katana; count=1 |
| `B_PickupItem12` | 3424.0, -511.2, 48.0 | item=DA_PoisonSword; count=1 |
| `B_PickupItem13` | 3524.0, -511.2, 48.0 | item=DA_Sword02; count=1 |
| `B_PickupItem14` | 3624.0, -511.2, 48.0 | item=DA_Sword01; count=1 |
| `B_PickupItem15` | 3724.0, -511.2, 48.0 | item=DA_Shield01; count=1 |
| `B_PickupItem16` | 2624.0, -661.2, 48.0 | item=DA_ThrowingKnife; count=20 |
| `B_PickupItem19` | 1980.0, 580.0, 150.0 | item=DA_ExampleArmor; count=1 |
| `B_PickupItem2` | 1550.0, -660.0, 150.0 | item=DA_ExampleHat; count=1 |
| `B_PickupItem4` | 2180.0, 580.0, 150.0 | item=DA_ExampleArmor02; count=1 |
| `B_PickupItem5` | 2380.0, 580.0, 150.0 | item=DA_ExampleBracers; count=1 |
| `B_PickupItem6` | 2580.0, 580.0, 150.0 | item=DA_ExampleGreaves; count=1 |
| `B_PickupItem7` | 2780.0, 580.0, 150.0 | item=DA_ExampleHelmet; count=1 |
| `B_PickupItem8` | 2980.0, 580.0, 150.0 | item=DA_ExampleTalisman; count=1 |
| `B_PickupItem9` | 3224.0, -511.2, 48.0 | item=DA_Greatsword; count=1 |

#### `B_RestingPoint_C`（1 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `B_RestingPoint` | 4949.6, -633.7, 11.9 | location_name=Demo Resting Point; interaction_text="Rest at" |

#### `B_ShowcaseEnemy_ExitCombat_C`（1 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `B_ShowcaseEnemy_ExitCombat` | 6974.3, 569.8, 311.4 | — |

#### `B_ShowcaseEnemy_StatDisplay_C`（1 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `B_ShowcaseEnemy_StatDisplay` | 7216.1, 817.2, 115.7 | — |

#### `B_SkyManager_C`（1 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `B_SkyManager` | 14534.0, 1512.8, 100.0 | — |

#### `B_Soulslike_Boss_Malgareth_C`（1 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `B_Soulslike_Boss_Malgareth2` | 23550.0, 0.0, 128.8 | tags=Enemy |

#### `B_Soulslike_Enemy_Guard_C`（1 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `B_Soulslike_Enemy_Guard2` | 17227.4, 0.0, 90.0 | tags=Enemy |

#### `B_Soulslike_Enemy_Showcase_C`（1 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `B_Soulslike_Enemy_Demo` | 6982.4, 560.0, 100.0 | tags=Enemy |

#### `B_Soulslike_NPC_ShowcaseGuide_C`（1 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `B_Soulslike_NPC_ShowcaseGuide` | 8116.6, 600.0, 104.7 | — |

#### `B_Soulslike_NPC_ShowcaseVendor_C`（1 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `B_Soulslike_NPC_ShowcaseVendor` | 7845.0, 600.0, 100.0 | — |

#### `B_StatusEffectArea_C`（7 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `B_StatusEffectArea` | 10091.4, 563.0, 38.1 | effect=DA_StatusEffect_Bleed; rank=1 |
| `B_StatusEffectArea2` | 10391.4, 563.0, 38.1 | effect=DA_StatusEffect_Poison; rank=1 |
| `B_StatusEffectArea3` | 10691.4, 563.0, 38.1 | effect=DA_StatusEffect_Frostbite; rank=1 |
| `B_StatusEffectArea4` | 10991.4, 563.0, 38.1 | effect=DA_StatusEffect_Corruption; rank=1 |
| `B_StatusEffectArea5` | 11291.4, 563.0, 38.1 | effect=DA_StatusEffect_Burn; rank=1 |
| `B_StatusEffectArea6` | 11591.4, 563.0, 38.1 | effect=DA_StatusEffect_Madness; rank=1 |
| `B_StatusEffectArea7` | 11891.4, 563.0, 38.1 | effect=DA_StatusEffect_Plague; rank=1 |

#### `B_StatusEffectOneShot_C`（7 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `B_StatusEffectArea10` | 10691.4, -537.0, 38.1 | effect=DA_StatusEffect_Frostbite; rank=1; amount=25.0 |
| `B_StatusEffectArea11` | 10991.4, -537.0, 38.1 | effect=DA_StatusEffect_Corruption; rank=1; amount=25.0 |
| `B_StatusEffectArea12` | 11291.4, -537.0, 38.1 | effect=DA_StatusEffect_Burn; rank=1; amount=25.0 |
| `B_StatusEffectArea13` | 11591.4, -537.0, 38.1 | effect=DA_StatusEffect_Madness; rank=1; amount=25.0 |
| `B_StatusEffectArea14` | 11891.4, -537.0, 38.1 | effect=DA_StatusEffect_Plague; rank=1; amount=25.0 |
| `B_StatusEffectArea8` | 10091.4, -537.0, 38.1 | effect=DA_StatusEffect_Bleed; rank=1; amount=25.0 |
| `B_StatusEffectArea9` | 10391.4, -537.0, 38.1 | effect=DA_StatusEffect_Poison; rank=1; amount=25.0 |

#### `B_Torch_C`（8 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `B_Torch` | 4250.0, 523.3, 237.8 | — |
| `B_Torch2` | 4250.0, -527.8, 237.8 | — |
| `B_Torch3` | 8750.0, 523.3, 237.8 | — |
| `B_Torch4` | 8750.0, -527.8, 237.8 | — |
| `B_Torch5` | 13250.0, 523.3, 237.8 | — |
| `B_Torch6` | 13250.0, -527.8, 237.8 | — |
| `B_Torch7` | 15750.0, 523.3, 237.8 | — |
| `B_Torch8` | 15750.0, -527.8, 237.8 | — |

#### `BlockingVolume`（3 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `BlockingVolume` | 6970.4, 761.9, 187.3 | — |
| `BlockingVolume2` | 7245.3, 559.4, 187.3 | — |
| `BlockingVolume3` | 6651.0, 559.4, 187.3 | — |

#### `Brush`（1 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `Brush` | 0.0, 0.0, 0.0 | — |

#### `BuoyancyManager`（1 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `BuoyancyManager0` | 0.0, 0.0, 0.0 | — |

#### `CineCameraActor`（1 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `CineCameraActor` | 36.8, -0.0, 234.2 | — |

#### `DefaultPhysicsVolume`（1 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `DefaultPhysicsVolume0` | 0.0, 0.0, 0.0 | — |

#### `GameplayDebuggerPlayerManager`（1 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `GameplayDebuggerPlayerManager0` | 0.0, 0.0, 0.0 | — |

#### `L_Demo_Showcase_C`（1 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `L_Demo_Showcase0` | 0.0, 0.0, 0.0 | — |

#### `NavMeshBoundsVolume`（1 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `NavMeshBoundsVolume` | 21099.3, -107.2, 58.3 | — |

#### `PlayerStart`（1 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `PlayerStart` | 740.0, 0.0, 92.0 | — |

#### `PostProcessVolume`（1 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `PostProcessVolume` | 0.0, 0.0, -283.6 | — |

#### `RecastNavMesh`（1 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `RecastNavMesh-Default` | 0.0, 0.0, 0.0 | — |

#### `StaticMeshActor`（2 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `SM_Splitter_Wall` | 20250.0, -375.0, 0.0 | — |
| `SM_Splitter_Wall2` | 20250.0, 375.0, 0.0 | — |

#### `WorldSettings`（1 个）

| Label | 位置 (X,Y,Z) | 标签/关键属性 |
| --- | --- | --- |
| `WorldSettings-1` | 0.0, 0.0, 0.0 | — |

[返回模块索引](Modules/README.md) · [核心流程总览](核心流程总览.md) · [行为树与黑板索引](行为树与黑板索引.md)
