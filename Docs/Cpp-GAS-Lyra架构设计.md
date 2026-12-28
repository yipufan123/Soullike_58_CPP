# C++ + GAS + Lyra 架构设计

| 项目 | 内容 |
| --- | --- |
| 文档状态 | 目标架构设计（部分实施：M1 已完成，M2 进行中） |
| 适用工程 | `Soullike_58_CPP.uproject`（UE 5.8，C++ 模块 `Soullike_58_CPP`） |
| 设计对象 | 将参考工程 `SoulslikeFramework` 的纯蓝图实现重构为 C++ + GameplayAbilitySystem（GAS）+ Lyra 精简架构 |
| 现状依据 | 迁移前基线：[项目功能模块](项目功能模块.md)、[模块索引](Modules/README.md)、[公共库与接口索引](公共库与接口索引.md)、[数据资产与配置索引](数据资产与配置索引.md)、[核心流程总览](核心流程总览.md)、[结构体与枚举字段](结构体与枚举字段.md)、[行为树与黑板索引](行为树与黑板索引.md)、[地图 Actor 清单](地图Actor清单.md)、[Widget 控件索引](Widget控件索引.md)（2026-12-14 至 2026-12-15 只读读回）；当前进度：[M1 实现记录](M1基础框架与GAS输入链路实现记录.md)、[M2 实现记录](M2攻击与伤害实现记录.md) |
| 约束 | 本文描述目标架构、迁移方式与工期；旧工程只读保留，当前工程已完成与未完成项以各阶段实现记录和编辑器读回为准；决策点当前状态见第 14 节说明 |

## 1. 背景与目标

### 1.1 迁移前基线（参考工程 `SoulslikeFramework`，2026-12-14 至 15 读回）

迁移前参考工程是纯蓝图类魂框架（2.6 GB，2106 个资产），没有 `Source/` 目录，也没有 C++ 模块；迁移后新工程已建立 C++ 模块并完成 M1、部分完成 M2。与重构直接相关的体量如下：

| 类别 | 数量 | 说明 |
| --- | --- | --- |
| 蓝图/控件蓝图 | 280 | 145 个 Blueprint + 122 个 WidgetBlueprint + 13 个 EditorUtilityWidgetBlueprint；36 个大量使用折叠图 |
| ActorComponent | 21 | 玩家战斗与 AI 战斗为两套平行实现，无共同父类 |
| 蓝图接口 | 18 | `BPI_Controller` 被 37 个包引用，`BPI_GenericCharacter` 被 45 个包引用 |
| 动画通知 | 25 | 攻击窗口、无敌帧、霸体、输入缓冲、格挡判定等由动画驱动 |
| 数据资产 | 213 | 23 个 `PDA_*` 基类，覆盖物品、动作、属性、状态效果、AI 招式、动画集等 |
| 类型层 | 91 结构体（254 字段）+ 37 枚举（210 值） | 字段已由 `EnumStructService` 脚本读回（见[结构体与枚举字段](结构体与枚举字段.md)）；混有 `FInt`/`FBool`/`FString` 等包装结构 |
| DataTable | 14 | 键位映射、动作/属性/装备槽示例、处决动画、对话、富文本 |
| GameplayTag | 226 | 15 条重定向；`Saving.*` 17 个标签对应存档块 |
| 运行时 UI 控件 | 122 | `Widgets` 目录 373 个资产中其余 251 个为 UI 材质/贴图 |
| 地图 | 2 | `L_Demo_Menu`（默认地图）、`L_Demo_Showcase`（编辑器启动地图），均为演示地图 |
| 运行时 AnimBlueprint | 4 | `ABP_SoulslikeCharacter_Additive`、`ABP_SoulslikeNPC`、`ABP_SoulslikeEnemy`、`ABP_SoulslikeBossNew`，位于 `Demo/_Animations` 但属于运行时依赖 |

现状主要痛点：

1. **逻辑不可检索、难协作**：核心逻辑集中在折叠图（`AC_CombatManager` 6 个、`B_Soulslike_Character` 11 个、`PC_SoulslikeFramework` 6 个、`W_HUD` 5 个等），`list_graphs` 不枚举折叠图，审查与回归成本高。
2. **职责集中且重复**：业务压在 `PC_SoulslikeFramework`（44 个函数）、`W_HUD`（73 个函数）；玩家/AI 战斗组件平行实现；存档入口分布在控制器、`AC_SaveLoadManager`、菜单控制器三处。
3. **数据契约脆弱**：`FSaveData` 依赖 `InstancedStruct` + `BML_StructConversion` 27 个宏；`DefaultGame.ini` 手写 23 条 `PDA_*_C` 主资产类型；包装结构体与引擎类型同名。
4. **表现与玩法耦合**：`W_LoadingScreen` 承担全工程唯一的关卡切换；`B_SequenceActor`、`B_SkyManager` 与 Boss 阶段逻辑分散。
5. **缺乏版本控制**：当前工程目录不是 Git 仓库，重构前必须先建立版本控制与备份。

### 1.2 目标

- 玩法逻辑迁移到 C++：角色、战斗、AI、交互、背包/装备、存档、UI 逻辑均不再依赖业务蓝图。
- 属性、伤害、状态、Buff、技能（动作）统一由 GAS 承载，消除两套战斗组件与独立 Stat 对象。
- 复用 Lyra 的成熟基础设施：ASC 接入链路、Experience、AbilitySet、Enhanced Input、CommonUI/CommonGame、消息路由。
- 保留现有美术、动画、音频、输入资产与数值内容，不重做内容生产。
- 建立可验证的分阶段交付路径，先垂直切片再全量对齐。

### 1.3 非目标

- 不迁移 Lyra 的射击玩法、多人队伍/淘汰/记分板、回放与遥测。
- 不在首期重写 `_Utility` 编辑器工具与 `W_DebugWindow`（`AC_DebugCentral` 后置）。
- 不重做 4 个运行时 AnimBlueprint 的动画图逻辑，只替换其引用的动画通知类。
- 不在本阶段新增游戏内容（关卡、Boss、武器数值）。

## 2. 前提假设

1. **Lyra 取精简版**：只引入 GAS、Experience、AbilitySet、CommonUI/CommonGame、输入/设置、消息路由，不整体搬运 Lyra 示例游戏。
2. **单人优先**：旧工程虽含复制相关节点，但玩法为单人类魂；GAS 的多人预测与网络复制路径可以裁剪，ASC 归属仍按 Lyra 习惯布置以便后续扩展。
3. **目标为功能对齐旧工程**：以七个业务模块的对外接口与核心流程为验收基准，Demo/Showcase 内容是否保留待确认。
4. **UI 路线默认 A**：保留现有 UMG 控件外观与布局，逻辑 C++/ViewModel 化；菜单框架逐步迁 CommonUI（路线 B 为全量 CommonUI 重写，作为备选）。
5. **引擎环境**：需准备与 UE 5.8 兼容的 Lyra 源码或可移植版本；若不可用，先做 1–2 周兼容性验证再排期。

## 3. 总体架构

### 3.1 模块划分

```
Source/Soulslike/
├── Core/            框架层：GameMode / PlayerController / GameInstance / Experience / 存档子系统 / 关卡流转
├── Character/       角色基类、玩家、组件（输入缓冲、交互、攀爬等）
├── AbilitySystem/   ASC 子类、AttributeSet、GameplayAbility、GameplayEffect、ExecutionCalculation、AbilityTask
├── Combat/          战斗组件、武器扫掠、状态效果累积、掉落
├── AI/              AIController、行为树任务/服务、Boss 阶段组件
├── World/           交互物、门/篝火/容器/梯子、道具与武器、投射物、演出、天空
├── Inventory/       背包、装备、进度/升级
├── UI/              ViewModel、Widget 基类、HUD 与菜单
├── Data/            DataAsset 基类、USTRUCT、UENUM、DataTable 行结构
└── AnimNotifies/    C++ 动画通知
```

依赖规则：

- `Core → Data`；`Character / Combat / AI / World / Inventory → AbilitySystem → Data`。
- `UI → 只读 ViewModel 与子系统`，业务模块不得反向依赖 UI。
- 首期不拆 GameFeature 插件；出现多套玩法模式或独立玩法包时再按 Lyra Experience 拆分。

### 3.2 旧组件到新类的映射

| 旧蓝图资产 | 新设计 | 说明 |
| --- | --- | --- |
| `AC_StatManager` + 33 个 `B_Stat_*` | `USoulslikeVitalAttributeSet` + `USoulslikePrimaryAttributeSet` + `USoulslikeCombatAttributeSet` | 属性全部进 GAS AttributeSet，不再有独立 Stat 对象 |
| `AC_ActionManager` + 26 个 `B_Action_*` | GameplayAbility + 数据驱动动作资产 | 多数动作共用 `UGA_MontageAction` |
| `AC_InputBuffer` | `USoulslikeInputBufferComponent` | 只负责记录与消费待执行输入，激活走 ASC |
| `AC_CombatManager` / `AC_AI_CombatManager` | 统一 `USoulslikeCombatComponent` + 伤害 GE/Execution | 消除两套平行实现与同名函数漂移 |
| `AC_CollisionManager` | `USoulslikeWeaponTraceComponent` | 子步进扫掠、多段命中去重 |
| `AC_StatusEffectManager` + 7 个 `B_StatusEffect_*` | `USoulslikeStatusEffectComponent` + 状态 GE | 累积/衰减在组件，触发效果走 GAS |
| `AC_BuffManager` | GAS GameplayEffect + Tag 查询 | 不设独立组件，必要时留薄封装 |
| `AC_LootDropManager` | `USoulslikeLootDropComponent` | 掉落表数据资产 |
| `AC_InventoryManager` | `USoulslikeInventoryComponent` | C++ 强类型槽位 |
| `AC_EquipmentManager` | `USoulslikeEquipmentComponent` + AbilitySet | 装备授予技能/属性 GE、切换武器与动画层 |
| `AC_ProgressManager` | `USoulslikeProgressionComponent` | 等级、货币、游玩时长 |
| `AC_SaveLoadManager` | `USoulslikeSaveSubsystem` + `USaveGame` | GameInstanceSubsystem + 可存档接口 |
| `AC_InteractionManager` | `USoulslikeInteractionComponent` | 视线探测、锁定、休息 |
| `AC_LadderManager` | `USoulslikeLadderComponent`（或攀爬 Ability） | 首期组件化，后续评估并入 Ability |
| `AC_AI_BehaviorManager` | 黑板 + `USoulslikeAIStateComponent` | 黑板仍是唯一数据源 |
| `AC_AI_Boss` | `USoulslikeBossPhaseComponent` | 阶段数据资产驱动 |
| `AC_AI_InteractionManager` | `USoulslikeAIInteractionComponent` | 对话索引 |
| `AC_RadarManager` / `AC_RadarElement` | `USoulslikeRadarComponent` / `USoulslikeRadarElementComponent` | 向 UI 提供数据 |
| `AC_DebugCentral` | `USoulslikeDebugSubsystem`（可选） | 首期不纳入 |
| `BFL_Helper` | 拆分为 `USoulslikeCombatLibrary`、`USoulslikeSaveLibrary` 等小函数库 | 避免上帝类 |
| 18 个 `BPI_*` | C++ `UINTERFACE`，能删除的删除 | 如 `BPI_EnemyHealthbar` 改由 UI ViewModel 提供数据 |
| 25 个动画通知 | C++ `UAnimNotify` / `UAnimNotifyState` | 蒙太奇引用由脚本批量替换 |

## 4. 框架层（Lyra 精简接入）

### 4.1 Lyra 采用边界

| 采用 | 不采用 |
| --- | --- |
| `ULyraAbilitySystemComponent`、`ULyraPawnExtensionComponent`、`ULyraHeroComponent` 初始化链路 | 射击武器、弹药、后坐力、准星 |
| `ULyraExperience` / `ULyraExperienceManagerComponent` 管理 GameMode 与默认 Pawn/技能集 | 队伍、淘汰、复活、记分板 |
| `ULyraAbilitySet`（授予 Ability/GE/AttributeSet） | 回放、遥测、反作弊 |
| CommonUI + CommonGame 的菜单栈、设置、加载界面框架 | 复杂网络预测（单人可裁剪） |
| `ULyraInputConfig`（InputAction → InputTag）与 Enhanced Input | Lyra ShooterTests 等示例测试资产 |
| `UGameplayMessageRouter` 作为跨模块事件总线 | — |

### 4.2 启动与初始化流程

```
Experience 加载
 → GameMode / PlayerController / GameState 就绪
 → PlayerState 创建 ASC（AI 则在 Pawn 上）
 → PawnExtensionComponent 绑定 PlayerState 的 ASC
 → HeroComponent 绑定输入（保留 IMC_Gameplay 等 6 个 IMC 与 34 个 IA 资产）
 → AbilitySet 授予初始 Ability、GE、AttributeSet 初始化
 → AttributeSet 初始化（GE_InitAttributes，按职业数据填基础值）
 → HUD 由 PlayerController 创建并绑定 ViewModel
```

- `GM_SoulslikeFramework`、`PC_SoulslikeFramework`、`GI_SoulslikeFramework` 全部 C++ 化；`PS/GS` 不再做空壳，PlayerState 持有 ASC。
- `W_LoadingScreen` 承担的切图职责迁入 `USoulslikeTravelSubsystem`（或复用 Lyra LoadingScreenSubsystem），切图与重生只保留一个入口。
- 旧 `GI_SoulslikeFramework` 的存档槽与职业选择拆到 `USoulslikeSaveSubsystem` 与 `USoulslikeCharacterClassData`。
- 职业选择保持数据驱动：读取 `USoulslikeCharacterClassData`（对应旧 `PDA_BaseCharacterInfo`，如 `DA_Manny`、`DA_Quinn`），不在 GameMode 里按职业切 Pawn 类。

## 5. GAS 设计

### 5.1 AttributeSet 划分

| AttributeSet | 属性 | 对应旧内容 |
| --- | --- | --- |
| `USoulslikeVitalAttributeSet` | Health / MaxHealth、Mana / MaxMana、Stamina / MaxStamina、Poise / MaxPoise | `B_HP`、`B_FP`、`B_Stamina`、`B_Poise`、`B_Stance` |
| `USoulslikePrimaryAttributeSet` | Vigor、Mind、Endurance、Strength、Dexterity、Intelligence、Faith、Arcane | 8 个 Primary 属性 |
| `USoulslikeCombatAttributeSet` | 6 种 AttackPower、6 种 Defense Negation、4 种 Resistance、Discovery、Weight、IncantationPower、StatusBuildupResist | 攻击/防御/抗性/杂项/Backend |
| `USoulslikeMetaAttributeSet` | IncomingDamage、IncomingPoiseDamage、Healing | 仅作伤害管道中转，不持久化 |

约定：

- 所有属性使用 `FGameplayAttributeData` + `ATTRIBUTE_ACCESSORS`，BaseValue 存持久值，CurrentValue 存生效值。
- 伤害/治疗先写入 Meta 属性，在 `PostGameplayEffectExecute` 中钳制并触发死亡、破韧、受击事件。
- 主属性变化后由 `UExecCalc_RecalculateDerived` 重算派生属性（武器缩放、负重等），由 `Event.Stats.Recalculate` 触发。
- 旧 `PDA_Calculations` / `DA_Multiply` 改为 `UGameplayEffectExecutionCalculation` 或自定义 `FGameplayModMagnitudeCalculation`。
- 旧属性标签 `Stat.*`（35 个）继续作为属性标识与 UI/数据表索引，不重新命名。

### 5.2 GameplayTag 规范

沿用旧工程 `Config/DefaultGameplayTags.ini` 的 226 个标签名，避免数据迁移时重新映射；只新增三类：

| 命名空间 | 示例 | 用途 |
| --- | --- | --- |
| `State.*` | `State.Dead`、`State.Guarding`、`State.Guard.Perfect`、`State.Invincible`、`State.HyperArmor`、`State.PoiseBroken`、`State.Attacking`、`State.Rest`、`State.Climbing`、`State.Stamina.Lock` | 角色状态与伤害结算判定 |
| `Ability.*` | 每个 Ability 的标识标签 | ASC 激活、阻止与互斥 |
| `Event.*` | `Event.Combo.Window`、`Event.InputBuffer.Open/Close/Consume`、`Event.Hit.Received`、`Event.Boss.PhaseChanged` | 动画通知、跨组件事件 |

### 5.3 Ability 体系

26 个旧动作（`Data/Actions` 的 26 个 `PDA_Action` + 26 个 `B_Action`）分三类处理：

| 类型 | 旧动作 | 新实现 |
| --- | --- | --- |
| 状态/切换类 | Crouch、StartSprinting、StopSprinting、GuardStart/End/Cancel、TwoHandedStance_L/R、ScrollWheel_* | 轻量 Ability（加/减 Tag、切 IMC 或改移动速度），或由组件处理并挂 Tag |
| 通用蒙太奇类 | ComboLight_L/R、ComboHeavy、DualWieldAttack、JumpAttack、SprintAttack、Jump、Dodge、DrinkFlask_HP、UseEquippedTool、PickupItemMontage | 数据驱动 `UGA_MontageAction`：Montage 来源=武器 Animset、体力消耗、无敌帧、标签、连招表 |
| 特殊逻辑类 | WeaponAbility、Projectile、Execute、Backstab | 独立 C++ Ability 子类 |

统一基类 `USoulslikeGameplayAbility` 提供：获取武器/装备/属性组件、读取动作数据、蒙太奇播放与中断、消耗/恢复体力 GE、输入缓冲查询。

**输入缓冲与连招**：

1. 按键 → Lyra 输入标签 → `ASC->AbilityInputTagPressed`。
2. 若当前处于动作锁定且缓冲窗口打开（`ANS_InputBuffer` 发 `Event.InputBuffer.Open`），`USoulslikeInputBufferComponent` 记录 `{InputTag, 时间戳}`。
3. 连招窗口打开（`ANS_RegisterAttackSequence` 发 `Event.Combo.Window`）或当前蒙太奇即将结束时，缓冲组件尝试激活队列中输入标签对应的 Ability。
4. 连招关系由 `USoulslikeComboData` 描述：当前动作 → 允许的下一动作 → 目标 Montage Section；`ANS_RegisterAttackSequence` 的 `QueuedSection` 迁移保留。
5. 格挡与完美格挡窗口用 Tag + GE 时长实现，不新增独立 parry Ability。

### 5.4 伤害与战斗结算

```
攻击 Ability → 蒙太奇 → ANS_WeaponTrace（C++）
 → USoulslikeWeaponTraceComponent 子步进扫掠、多段命中去重
 → 命中目标：构造 GE_Damage（SetByCaller：基础伤害、缩放、修正）
 → UExecCalc_Damage 捕获：
     来源：AttackPower、ScalingFactor、武器数据
     目标：Defense、State.Invincible、State.Guarding、State.Guard.Perfect
     公式：(calcDamage * modifier) / (1 + defense / 100)
     输出：Meta.IncomingDamage、Meta.IncomingPoiseDamage
 → AttributeSet PostGameplayEffectExecute：
     扣血/死亡（HandleDeath 走 GE + 事件）、削韧破防、受击反馈
```

- **无敌帧**：`ANS_InvincibilityFrame` 加/减 `State.Invincible`，Execution 检查后伤害归零。
- **霸体**：`State.HyperArmor` 只抑制受击硬直，不减免伤害。
- **格挡/弹反**：`State.Guarding` + `State.Guard.Perfect`（由格挡开始时间 + 完美窗口 GE 时长维护），Execution 区分普通格挡（减伤/扣体力）与弹反（反削韧）。
- **削韧**：Poise 属性 + `Meta.IncomingPoiseDamage`，归零触发破防事件与破防蒙太奇。
- **状态效果**：`USoulslikeStatusEffectComponent` 维护每个状态 Tag 的累积值（`USoulslikeStatusEffectData`：累积/衰减速率、延迟、抗性曲线、触发 GE、图标、文字），触发时对自身施加持续 GE；冰霜/腐败的额外逻辑用 GE + 事件监听实现，不再建效果蓝图类。
- **Buff**：`USoulslikeBuffData` 生成对应 GE，按 Tag 移除。
- **体力**：Ability Cost GE 扣体力；常驻回复 GE（Periodic）在 `State.Stamina.Lock` 期间移除或抑制。
- **武器**：`ASoulslikeItemWeapon` 不再承载伤害结算（旧 `TryApplyDamage` 逻辑并入 Ability + Execution），只保留武器数据、Socket、音效与外观；玩家与 AI 共用同一伤害入口。

### 5.5 角色类

| 类 | 职责 |
| --- | --- |
| `ASoulslikeCharacterBase : ACharacter` | 持有 PawnExtension、ASC、属性组件及战斗/状态/交互/输入缓冲等通用组件；动画实例访问；移动能力 |
| `ASoulslikePlayerCharacter` | 玩家专用：镜头、锁定、装备外观、处决/背刺、UI 事件 |
| `ASoulslikeEnemy` | 敌人：AI 初始化、掉落、血条数据、可处决接口 |
| `ASoulslikeBoss` | Boss：阶段组件、门禁、演出与音乐 |
| `ASoulslikeNPC` | NPC 对话/商人接口 |

`B_BaseCharacter` 的 76 个函数按职责拆入基类与组件，不再将移动、生成、蒙太奇、开门集中在一个类。

## 6. AI 设计

- `ASoulslikeAIController : AAIController`，AI 的 ASC 放在 Pawn 上。
- 行为树：现有 9 棵 BT 资产（`BT_Enemy` + 8 棵子树）保留，13 个 Task / 5 个 Service 用 C++ `UBTTaskNode` / `UBTService` 重写：
  - `UBTTask_TryExecuteAbility`：调用 AI 战斗组件按 `USoulslikeAIAbilityData`（Montage、Score、Cooldown、AiRules）打分，再 `TryActivateAbilityByTag`。
  - `UBTTask_SwitchState` / `SetKey` / `ClearKey`：继续写黑板；状态枚举保留为 C++ `enum class` 或评估改用 Tag。
  - 移动、巡逻、朝向类任务复用旧逻辑并 C++ 化。
- `USoulslikeAICombatComponent` 取代 `AC_AI_CombatManager`，与玩家共用 `USoulslikeCombatComponent` 的伤害/削韧/死亡路径，只保留招式选择差异。
- Boss：`USoulslikeBossPhaseComponent` 读取 `USoulslikeBossPhaseData`（血量阈值、阶段 Tag、演出 Sequence、阶段音乐、门禁条件），监听 ASC 属性变化触发阶段切换。
- 旧 `AC_AI_Boss` 的四个折叠图（阶段演出/阶段蒙太奇/阶段音乐/死亡演出）逻辑全部进入组件与数据资产；旧 `Data/AI_Abilities` 14 个实例迁移为 `USoulslikeAIAbilityData`。

## 7. 交互与关卡流程

- `ISoulslikeInteractable` 接口 + `ASoulslikeInteractable` 基类：`OnInteract`、`OnTraced`、`GetInteractionInfo`、存档状态读写。
- 子类：`ASoulslikeRestingPoint`（发现、休息、补给、重生点）、`ASoulslikeDoor`、`ASoulslikeBossDoor`、`ASoulslikeContainer`、`ASoulslikeLadder`、`ASoulslikeDeathCurrency`、`ASoulslikePickupItem`、`ASoulslikeItem`、`ASoulslikeItemWeapon`。
- 玩家侧 `USoulslikeInteractionComponent` 负责视线探测、锁定切换与休息流程；`AC_LadderManager` 首期按组件迁移。
- 切图统一走 `USoulslikeTravelSubsystem`：主菜单新游戏、继续游戏、读档、篝火重生全部调用它；重生保持“加载界面 + 重载关卡 + 篝火位置生成”的旧行为。
- 演出：`ASoulslikeSequenceActor`、`ASoulslikeSkyManager` C++ 化；LevelSequence、6 个 CameraShake、雾曲线等资产保留。
- 交互物状态与存档：实现 `ISoulslikeSaveable`，替代旧 `AddInteractableStateToSaveData` / `SerializeInteractableStates` 的 Tag 驱动方式。

## 8. UI 设计

两条路线，默认路线 A，菜单框架逐步迁 CommonUI：

- **路线 A（默认，首期采用）**：保留现有 122 个控件的外观与布局，将 Widget Blueprint 重新挂到 C++ 基类/ViewModel，逻辑从 `W_HUD`、`W_Inventory`、`W_Equipment` 等折叠图搬入 C++。
- **路线 B（备选）**：全部改 CommonUI（`UCommonActivatableWidget`、CommonUI 导航/输入、CommonGame 菜单栈），最接近 Lyra 但工作量最大。

设计要点：

- `USoulslikeHUDViewModel`：聚合生命/体力/货币/状态/Boss 血条/交互提示数据，通过 MVVM 或委托绑定控件。
- `USoulslikeInventoryViewModel`、`USoulslikeEquipmentViewModel`、`USoulslikeSettingsViewModel`：背包、装备、设置页逻辑 C++ 化。
- 菜单导航：`W_Navigable_InputReader` 一系逐步替换为 `UCommonActivatableWidget` + CommonUI 输入动作；保留 6 个 IMC 与 34 个 IA 资产，`IA_RestMenu_*` 的未接入状态维持或清理需单独确认。
- 加载界面：`USoulslikeLoadingScreenSubsystem` + 保留 `W_LoadingScreen` 视觉控件；`W_LoadingScreen` 不再承担切图实现。
- 雷达、世界空间血条、处决提示：数据从组件/ViewModel 读取，不再走蓝图接口轮询。
- 调试面板 `W_DebugWindow` 首期不迁，保留旧工具或后置处理。

## 9. 数据层与迁移

### 9.1 C++ 类型替代

| 旧资产 | 新类型 |
| --- | --- |
| 23 个 `PDA_*` 基类 | `USoulslikeItemData`、`USoulslikeWeaponAnimsetData`、`USoulslikeStatusEffectData`、`USoulslikeBuffData`、`USoulslikeAIAbilityData`、`USoulslikeCharacterClassData`、`USoulslikeWeaponAbilityData`、`USoulslikeDialogData`、`USoulslikeVendorData`、`USoulslikeDayNightData`、`USoulslikeLoadingScreenData`、`USoulslikeMainMenuData`、`USoulslikeCreditsData`、`USoulslikeCustomSettingsData` 等 `UPrimaryDataAsset` 子类 |
| 91 个 `UserDefinedStruct` | `USTRUCT`；删除 `FBool`/`FInt`/`FString`/`FVector` 等包装结构，强类型直接替代 `InstancedStruct` 存档 |
| 37 个 `UserDefinedEnum` | `enum class` + `UENUM`；AI 状态类枚举可评估改用 Tag |
| 14 个 DataTable | 保留 DataTable，行结构改为 C++ `FTableRowBase` |
| 226 个 GameplayTag | 名称保持不变，新增 `State.*` / `Ability.*` / `Event.*` |

### 9.2 数据资产清单（迁移目标）

| 目录 | 数量 | 目标类型 |
| --- | --- | --- |
| `Data/Items` | 21 | `USoulslikeItemData` |
| `Data/Actions` | 54 | 动作数据并入 Ability 配置或 `USoulslikeActionData`（26 动作） |
| `Data/Stats` | 34 | AttributeSet 属性定义 + 标签，不再保留 Stat 蓝图类 |
| `Data/StatusEffects` | 19 | `USoulslikeStatusEffectData`（7 实例）+ 状态 GE |
| `Data/Buffs` | 4 | `USoulslikeBuffData`（1 实例）+ Buff GE |
| `Data/AI_Abilities` | 15 | `USoulslikeAIAbilityData`（14 实例） |
| `Data/WeaponAnimsets` | 6 | `USoulslikeWeaponAnimsetData`（5 实例） |
| `Data/WeaponAbilities` | 3 | `USoulslikeWeaponAbilityData`（1 实例） |
| `Data/BaseCharacters` | 4 | `USoulslikeCharacterClassData`（2 实例 + 2 默认外观） |
| 其余 `Data/` | 约 53 | 各自对应数据资产或 DataTable |

### 9.3 迁移步骤

1. 编写 Editor Python / Commandlet：读取旧 `PDA_*` 实例属性 → 生成新 C++ DataAsset → 输出字段差异报告。
2. 先迁类型层（结构体/枚举/Tag），再迁数据资产，最后迁引用（武器 Animset、物品、AI 招式、对话表）。
3. 美术、动画、音频、地图资产直接拷入新工程；4 个运行时 AnimBP 保留，只改动画通知类引用（脚本批量替换 25 个通知的类）。
4. 每迁完一个模块，以旧工程只读对照做功能验收，结果记录到对应模块文档。

## 10. 存档设计

```cpp
USTRUCT()
struct FSoulslikeSaveGameData
{
    GENERATED_BODY()

    UPROPERTY() int32 Version = 1;
    UPROPERTY() FSoulslikeWorldSaveInfo World;
    UPROPERTY() FSoulslikeClassSaveInfo Class;
    UPROPERTY() TArray<FSoulslikeStatSaveInfo> Stats;
    UPROPERTY() FSoulslikeInventorySaveInfo Inventory;
    UPROPERTY() FSoulslikeEquipmentSaveInfo Equipment;
    UPROPERTY() FSoulslikeProgressSaveInfo Progress;
    UPROPERTY() TArray<FSoulslikeInteractableSaveInfo> Interactables;
    UPROPERTY() TArray<FSoulslikeSpawnedActorSaveInfo> SpawnedActors;
    UPROPERTY() TArray<FSoulslikeNpcSaveInfo> Npcs;
    UPROPERTY() TArray<FSoulslikeVendorSaveInfo> Vendors;
    UPROPERTY() FSoulslikeItemWheelSaveInfo ItemWheel;
};
```

- `USoulslikeSaveGame : USaveGame` 只装 `FSoulslikeSaveGameData`；`USoulslikeSaveSlots : USaveGame` 保留槽位列表与最后槽位（对应旧 `SG_SaveSlots` 的 `Slots`、`LastSavedSlot`）。
- 存档块与旧 9 步序列化一一对应：背包/仓库/货币、关卡、职业、道具轮盘、交互物状态、属性、装备、进度、商人。
- `Version` 字段支持后续字段升级；旧 `SoulslikeFramework.Saving.*` 标签可保留作为数据块标识或诊断用。
- 可存档 Actor 实现 `ISoulslikeSaveable`（`WriteSave` / `ReadSave`），替代 Tag 驱动 + `BML_StructConversion` 27 个宏。
- 自动存档计时器放入 `USoulslikeSaveSubsystem`；读档完成通过消息路由广播 `Event.Save.Loaded`，各组件恢复自身数据。

## 11. 动画通知迁移清单

25 个蓝图通知改为 C++ 类，语义与旧通知保持一致：

| 类别 | 旧通知 | 新类（示例） |
| --- | --- | --- |
| 攻击窗口 | `ANS_WeaponTrace`、`ANS_AI_WeaponTrace`、`ANS_FistTrace`、`ANS_AI_FistTrace` | `UANS_WeaponTrace`（参数区分玩家/AI/武器/拳脚） |
| 状态窗口 | `ANS_HyperArmor`、`ANS_InvincibilityFrame`、`ANS_InputBuffer`、`ANS_RegisterAttackSequence`、`AN_TryGuard`、`AN_InterruptMontage` | `UANS_HyperArmor`、`UANS_InvincibilityFrame`、`UANS_InputBuffer`、`UANS_RegisterAttackSequence`、`UAN_TryGuard`、`UAN_InterruptMontage` |
| AI/移动 | `ANS_AI_RotateTowardsTarget`、`AN_SetAiState`、`AN_SetMovementMode` | 对应 C++ 通知 |
| 表现 | `AN_CameraShake`、`AN_WorldCameraShake`、`AN_PlayCameraSequence`、`AN_FootstepTrace`、`ANS_Trail`、`ANS_AI_Trail` | 对应 C++ 通知，资产引用保留 |
| 战斗扩展 | `ANS_ToggleChaosField`、`AN_LaunchField`、`AN_AoeDamage`、`AN_AdjustStat`、`AN_SpawnProjectile`、`AN_AI_SpawnProjectile` | 对应 C++ 通知；无引用的预留项在迁移时评估保留或删除 |

## 12. 里程碑与工期

按 1 名熟练 UE C++/GAS 开发者全职估算（人周）：

| 阶段 | 内容 | 人周 |
| --- | --- | --- |
| 0. 准备 | Git + LFS（当前无版本控制）、备份旧工程作为行为对照、确认 UE 5.8 可用的 Lyra 基线、确定目录/命名/Tag/数据契约 | 1–2 |
| 1. Lyra + GAS 骨架 | C++ 模块、GameMode/PlayerController/GameInstance/Experience、ASC 初始化、输入与设置底座、构建/打包管线 | 2–3 |
| 2. 角色与属性 | 角色基类与玩家类、移动/冲刺/闪避/蹲伏/休息、AttributeSet、动作→Ability、输入缓冲、动画通知 C++ 化 | 4–6 |
| 3. 战斗 | 伤害 GE/Execution、武器扫掠、连招、格挡/弹反、削韧、无敌/霸体、状态效果、Buff、武器/投射物、掉落、死亡、镜头震动 | 5–8 |
| 4. 敌人与 AI | Enemy/Boss C++ + GAS、BT 任务/服务迁移、感知、Boss 阶段/门禁/演出/对话 | 3–4 |
| 5. 交互与关卡流程 | 交互物、篝火、门/Boss 门、容器、梯子、死亡货币、NPC、重生与切图/加载 | 2–3 |
| 6. 背包/装备/进度/存档 | 背包（49 函数）、装备（57 函数）、进度、9 块存档序列化、存档槽 | 3–5 |
| 7. UI | HUD/菜单/背包/装备/设置/主菜单/加载/雷达；路线 A 取下限，路线 B 取上限 | 5–9 |
| 8. 数据迁移 | 213 个数据资产、91 结构/37 枚举、226 Tag、DataTable、AnimBP 引用、蒙太奇通知、地图重挂 | 2–4 |
| 9. 集成回归 | 对照旧工程逐模块验证、PIE 回归、性能、打包、清理 | 3–5 |

汇总：

| 场景 | 单人全职（熟练） | 2–3 人并行 |
| --- | --- | --- |
| 只做可玩垂直切片 | 2.5–4 个月（10–16 周） | 约 2 个月 |
| 完整对齐全部功能 | 7–11 个月（30–49 人周） | 4–6 个月 |
| 只换玩法骨架、UI 路线 A、Lyra 精简 | 约 6–8 个月 | 约 3.5–5 个月 |
| 边学 C++/GAS/Lyra 边做 | 上表 ×1.5–2 | — |

## 13. 垂直切片计划（先验证架构）

| 周 | 交付 |
| --- | --- |
| 第 1 周 | Git + LFS、新工程接入 Lyra 精简模块、Experience/GameMode/PlayerController、复用 `IMC_Gameplay`、角色 + ASC + 生命/体力 AttributeSet |
| 第 2 周 | 轻攻击 Ability + 蒙太奇 + `ANS_WeaponTrace` C++ + 伤害 Execution + 受击/死亡；木桩敌人（带 ASC） |
| 第 3 周 | 体力消耗/回复、闪避无敌帧、输入缓冲 + 两段连招、格挡/弹反窗口、HUD 血条/体力条（ViewModel 绑定） |
| 第 4 周 | 1 个带行为树的敌人、篝火休息与重生（重载关卡）、核心属性存读档、对照旧工程验收并校准后续工期 |

切片验收标准：能走完“主菜单/直接进图 → 移动 → 连招打敌人 → 闪避/格挡 → 敌人 AI 攻击 → 死亡/重生 → 存档读回”闭环，HUD 数值正确，且代码中不新增业务蓝图。

## 14. 决策点

当前已确认（见[单人首期垂直切片技术方案](单人首期垂直切片技术方案.md)）：单人优先；Lyra 精简采用；UI 路线 A（允许 Widget Blueprint 做表现层、逻辑在 C++）；首期不纳入 Demo/Showcase、`_Utility` 编辑器工具和 `W_DebugWindow`。其余条目仍作为后续实施前的核对项：

| # | 决策 | 建议 |
| --- | --- | --- |
| 1 | 单人还是多人 | 明确单人，可大幅简化 ASC/预测/复制设计 |
| 2 | Lyra 采用程度 | 精简版（第 4.1 节），不整体搬运 Lyra 示例 |
| 3 | UI 路线 | 首期路线 A（保留 UMG 外观、逻辑 C++ 化），菜单逐步迁 CommonUI |
| 4 | 旧内容范围 | Demo/Showcase、`_Utility` 编辑器工具、`W_DebugWindow` 是否纳入重写；首期建议不纳入 |
| 5 | 数据迁移方式 | 脚本迁移 + 人工核对，不全部手工重建 |
| 6 | 引擎环境 | 确认是否已有匹配 UE 5.8 的 Lyra 源码或可移植版本 |

## 15. 风险与应对

| 风险 | 影响 | 应对 |
| --- | --- | --- |
| 无版本控制 | 重构过程不可回退、无法对照 | 阶段 0 先建 Git + LFS 并备份旧工程；旧工程只读保留作行为基线 |
| 数据资产基类为蓝图类 | 213 个数据资产不能简单改父类 | 阶段 0 定 C++ 类型，随后脚本迁移并输出差异报告 |
| UI 是最大变量 | 路线 A/B 相差 2–4 个月 | 先确认路线；首期只迁 HUD 与核心菜单逻辑 |
| 战斗折叠图多、两套组件平行 | 按函数数会严重低估 | 以 [模块 02](Modules/02-战斗系统.md)、[模块 03](Modules/03-敌人与AI.md) 的接口表为对照逐项验收 |
| 动画通知类替换 | 蒙太奇引用断裂 | 脚本批量替换并检查 25 个通知的引用资产（含 4 个运行时 AnimBP） |
| UE 5.8 + Lyra 兼容性 | 基线不可用会阻塞全部排期 | 先做 1–2 周垂直切片验证，再全面铺开 |
| 资产授权 | 模板与 Paragon 示例资源不能随意处置 | 迁移前确认可继续使用的资源范围，Demo/第三方内容单独分类 |
| 单人/多人设计摇摆 | ASC 归属与预测复杂度反复 | 阶段 1 前冻结决策 1 |

## 16. 相关文档

- [项目功能模块](项目功能模块.md)
- [M1 基础框架与 GAS 输入链路实现记录](M1基础框架与GAS输入链路实现记录.md)
- [M2 攻击与伤害实现记录（进行中）](M2攻击与伤害实现记录.md)
- [模块索引](Modules/README.md)
- [核心流程总览](核心流程总览.md)
- [公共库与接口索引](公共库与接口索引.md)
- [数据资产与配置索引](数据资产与配置索引.md)
- [调试与编辑器工具](调试与编辑器工具.md)
- [结构体与枚举字段](结构体与枚举字段.md)
- [行为树与黑板索引](行为树与黑板索引.md)
- [地图 Actor 清单](地图Actor清单.md)
- [Widget 控件索引](Widget控件索引.md)
- [资产覆盖清单](资产覆盖清单.md)
- [项目开发规范](项目开发规范.md)
