# M1 基础框架与 GAS 输入链路实现记录

| 项目 | 内容 |
| --- | --- |
| 文档状态 | 已完成记录 |
| 适用工程 | `Soullike_58_CPP.uproject`（UE 5.8，模块 `Soullike_58_CPP`） |
| 完成阶段 | M1：角色生成 + GAS 初始化 + 属性系统 + 输入链路 + 测试 Ability |
| 参考工程 | `H:\unreal project\LyraStarterGame`（UE 5.5，仅参考架构模式） |
| 当前验证 | `Soullike_58_CPPEditor` 编译通过；测试地图 PIE 已跑通移动、镜头和测试 Ability 输入激活 |
| 关联方案 | [单人首期垂直切片技术方案](单人首期垂直切片技术方案.md) · [M2 攻击与伤害实现记录（进行中）](M2攻击与伤害实现记录.md) |

> **后续变更提示（2026-12-28 读回）**：M1 完成后已开始 M2 部分实现。`USoulslikeTestAbility` 现在会触发一次武器扫掠，`CharacterBase` 新增 `USoulslikeWeaponTraceComponent`，并新增 `UGA_MontageAction`、`UANS_WeaponTrace`、`USoulslikeDamageEffect`/`USoulslikeDamageExecution`、`ASoulslikeEnemy`，TestMap 新增木桩 `BP_Enemy`。M1 链路与属性基础仍沿用；本页 3.x 描述保留 M1 主体，M2 详情与当前缺口见 [M2 攻击与伤害实现记录](M2攻击与伤害实现记录.md)。

## 1. 本阶段完成概览

M1 打通了以下最小链路：

```text
GameMode 启动
→ 创建 PlayerController / PlayerState / PlayerCharacter
→ PlayerState 创建 ASC 和 4 个 AttributeSet
→ PlayerCharacter PossessedBy / BeginPlay
→ 初始化 ASC ActorInfo
→ 授予测试 Ability（动态 Tag = InputTag.Ability.Test）
→ 添加 IMC_Gameplay
→ 绑定 InputConfig 中的 Move / Look / Ability 输入
→ 按攻击键
→ InputComponent 回调 InputTag.Ability.Test
→ ASC 加入 InputPressedSpecHandles
→ PlayerController::PostProcessInput
→ ASC::ProcessAbilityInput
→ 激活 USoulslikeTestAbility
```

当前仍是单人本地模式：没有 RPC、属性复制、网络预测和回滚逻辑。

## 2. 工程配置与依赖

### 2.1 插件

显式启用：

- `GameplayAbilities`
- `CommonUI`

### 2.2 模块依赖

`Source/Soullike_58_CPP/Soullike_58_CPP.Build.cs` 当前依赖：

- `Core`
- `CoreUObject`
- `Engine`
- `InputCore`
- `EnhancedInput`
- `GameplayAbilities`
- `GameplayTasks`
- `GameplayTags`
- `UMG`
- `Slate`
- `SlateCore`
- `CommonUI`

### 2.3 配置

`Config/DefaultEngine.ini`：

```ini
[/Script/EngineSettings.GameMapsSettings]
GameDefaultMap=/Game/Map/TestMap.TestMap
EditorStartupMap=/Game/Map/TestMap.TestMap
GlobalDefaultGameMode=/Script/Soullike_58_CPP.SoulslikeGameMode
```

`Config/DefaultInput.ini`：

```ini
DefaultInputComponentClass=/Script/Soullike_58_CPP.SoulslikeInputComponent
```

该配置需要重启编辑器生效，用于让 PlayerController 创建 `USoulslikeInputComponent`。

## 3. 目录与类清单

### 3.1 Core

| 类 | 文件 | 作用 |
| --- | --- | --- |
| `ASoulslikeGameMode` | `Public/Core/SoulslikeGameMode.h` | 指定 `PlayerControllerClass`、`PlayerStateClass` 和默认 Pawn 为 `ASoulslikePlayerCharacter` |
| `ASoulslikePlayerController` | `Public/Core/SoulslikePlayerController.h` | 重写 `PostProcessInput`，每帧调用 ASC 的 `ProcessAbilityInput` |
| `ASoulslikePlayerState` | `Public/Core/SoulslikePlayerState.h` | 实现 `IAbilitySystemInterface`，持有 ASC，创建并注册 4 个 AttributeSet，授予测试 Ability |

### 3.2 GAS

| 类/类型 | 文件 | 作用 |
| --- | --- | --- |
| `USoulslikeAbilitySystemComponent` | `Public/ASC/SoulslikeAbilitySystemComponent.h` | 自定义 ASC：管理按下/松开/按住输入队列，提供 `AbilityInputTagPressed`、`AbilityInputTagReleased`、`ProcessAbilityInput`、`ClearAbilityInput` |
| `USoulslikeGameplayAbility` | `Public/ASC/Abilities/SoulslikeGameplayAbility.h` | Ability 基类，默认 `InstancedPerActor` + `LocalOnly`；定义 `ESoulslikeAbilityActivationPolicy`（`OnInputTriggered` / `WhileInputActive`） |
| `USoulslikeTestAbility` | `Public/ASC/Abilities/SoulslikeTestAbility.h` | M1 测试 Ability，激活时输出日志后立即结束；M2 调试中改为触发 `WeaponTraceComponent` 一次扫掠（见 M2 记录） |
| `USoulslikeVitalAttributeSet` | `Public/ASC/Attributes/SoulslikeVitalAttributeSet.h` | 生命、体力、韧性：`Health/MaxHealth`、`Stamina/MaxStamina`、`Poise/MaxPoise` |
| `USoulslikePrimaryAttributeSet` | `Public/ASC/Attributes/SoulslikePrimaryAttributeSet.h` | 主属性占位：`Vigor/Mind/Endurance/Strength/Dexterity/Intelligence/Faith/Arcane` |
| `USoulslikeCombatAttributeSet` | `Public/ASC/Attributes/SoulslikeCombatAttributeSet.h` | 战斗属性：`AttackPower`、`Defense` |
| `USoulslikeMetaAttributeSet` | `Public/ASC/Attributes/SoulslikeMetaAttributeSet.h` | 伤害管道中转：`InComingDamage`、`InComingPoiseDamage`、`Healing` |

AttributeSet 默认值：

- Vital：`Health 100/100`、`Stamina 100/100`、`Poise 50/50`
- Primary：8 项均为 `10`
- Combat：`AttackPower 10`、`Defense 0`
- Meta：均为 `0`

Vital 属性通过 `PreAttributeBaseChange` 做基础钳制，当前值不超过上限且不为负。

### 3.3 GameplayTags

文件：

```text
Public/GameplayTags/SoulslikeGameplayTags.h
Private/GameplayTags/SoulslikeGameplayTags.cpp
```

使用原生 GameplayTag 定义，无需额外标签 ini：

- `Ability.*`：Ability 自身标识
  - `Ability.Test`、`Ability.Attack.Light`、`Ability.Dodge`、`Ability.Guard`、`Ability.Interact`
- `State.*`：角色状态
  - `State.Dead`、`State.Invincible`、`State.HyperArmor`、`State.PoiseBroken`、`State.Attacking`、`State.Guarding`、`State.Guard.Perfect`、`State.Stamina.Lock`、`State.Resting`
- `Event.*`：事件与动画通知预留
  - `Event.InputBuffer.Open/Close/Consume`、`Event.Combo.Window`、`Event.Hit.Received`、`Event.Death`
- `InputTag.*`：输入配置与 Ability 输入匹配
  - `InputTag.Move`、`InputTag.Look.Mouse`、`InputTag.Ability.Test`、`InputTag.Ability.Attack.Light`、`InputTag.Ability.Dodge`、`InputTag.Ability.Guard`、`InputTag.Interact`

### 3.4 Input

| 类/结构 | 文件 | 作用 |
| --- | --- | --- |
| `USoulslikeInputConfig` | `Public/Input/SoulslikeInputConfig.h` | 输入配置 DataAsset，保存 `NativeInputActions` 与 `AbilityInputActions`，提供按 InputTag 查找 InputAction 的函数 |
| `FSoulslikeInputAction` | `Public/Input/SoulslikeInputConfig.h` | `InputAction + InputTag` 映射项 |
| `USoulslikeInputComponent` | `Public/Input/SoulslikeInputComponent.h` | 继承 `UEnhancedInputComponent`，提供 `BindNativeAction`、`BindAbilityActions`、`RemoveBinds` |

内容资产：

- `/Game/Data/DA_InputConfig`（`Content/Data/DA_InputConfig.uasset`）
- 当前配置映射：
  - Native：`IA_Move → InputTag.Move`、`IA_Look → InputTag.Look.Mouse`
  - Ability：`IA_RightHandAttack → InputTag.Ability.Test`

### 3.5 Character

| 类 | 文件 | 作用 |
| --- | --- | --- |
| `ASoulslikeCharacterBase` | `Public/Character/SoulslikeCharacterBase.h` | `ACharacter` + `IAbilitySystemInterface`，通过 PlayerState 获取 ASC |
| `ASoulslikePlayerCharacter` | `Public/Character/SoulslikePlayerCharacter.h` | 玩家角色：弹簧臂、第三人称相机、CharacterMovement、输入初始化、Move/Look 处理和 Ability 输入转发 |

`ASoulslikePlayerCharacter` 关键流程：

- 构造函数加载 `DA_InputConfig` 与 `IMC_Gameplay`
- `PossessedBy` / `BeginPlay` 添加输入映射上下文并初始化 PlayerState 上的 ASC
- `SetupPlayerInputComponent` 使用 `USoulslikeInputComponent` 绑定 Native 输入和 Ability 输入
- `Input_Move` / `Input_LookMouse` 控制移动和镜头
- `Input_AbilityInputTagPressed` / `Input_AbilityInputTagReleased` 将 InputTag 转发给 ASC

## 4. 当前内容资产（2026-12-28 更新）

```text
Content/Map/TestMap.umap
Content/Data/DA_InputConfig.uasset
Content/Blueprints/Core/BP_NewGameMode.uasset
Content/Blueprints/Character/BP_PlayerCharacter.uasset
Content/Blueprints/Character/ABP_SoulslikePlayer.uasset
Content/Blueprints/Character/Enemies/BP_Enemy.uasset
```

说明：

- `TestMap` 是当前默认地图和编辑器启动地图；其 WorldSettings 的 `DefaultGameMode` 使用 `BP_NewGameMode_C`（父类为 C++ `ASoulslikeGameMode`，DefaultPawn 为 `BP_PlayerCharacter_C`），`Config/DefaultEngine.ini` 的 `GlobalDefaultGameMode` 仍为 `/Script/Soullike_58_CPP.SoulslikeGameMode`。地图中的 `BP_Enemy` 来自 M2 部分实现，出生坐标 `(40, 300, 88)`。
- `DA_InputConfig` 是输入配置资产，当前映射仍为 `IA_Move`/`IA_Look` 与 `IA_RightHandAttack → InputTag.Ability.Test`。
- 当前工程自建资产共 6 个；`BP_NewGameMode`/`BP_PlayerCharacter`/`BP_Enemy` 仅作 C++ 类的最小包装与外观/测试入口，`ABP_SoulslikePlayer` 仅有 `DefaultSlot` 到输出姿势，四个蓝图/动画蓝图资产均无连线业务逻辑。新增资产细节见 [M2 攻击与伤害实现记录](M2攻击与伤害实现记录.md)。

## 5. 验证日志

PIE 中应看到：

```text
[Soulslike] GAS registered on PlayerState: ASC=... Health=100.0/100.0 Stamina=100.0/100.0 Poise=50.0/50.0
[Soulslike] Initial test ability granted: SoulslikeTestAbility
```

按 `IA_RightHandAttack` 后应看到（M2 调试中 TestAbility 会额外触发一次武器扫掠；玩家外观使用 `BP_PlayerCharacter_C`）：

```text
[Soulslike] Ability input pressed: InputTag.Ability.Test
[Soulslike] WeaponTrace hit BP_Enemy_C_1
TestAbility is activated by caller BP_PlayerCharacter_C_0
```

常见错误日志：

- `[Soulslike] InputComponent is not USoulslikeInputComponent`：`DefaultInput.ini` 未生效或编辑器未重启。
- `[Soulslike] InputConfig is null`：`DA_InputConfig` 路径或资产类型不对。
- 只有 `Ability input pressed` 没有激活日志：检查 `DA_InputConfig` 的 AbilityInputActions、PlayerState 授予 Spec 的动态 Tag 是否都是 `InputTag.Ability.Test`，以及 `PlayerController::PostProcessInput` 是否运行。

## 6. 尚未实现（后续阶段）

- 真实轻攻击 Ability、蒙太奇播放
- C++ `ANS_WeaponTrace`、武器扫掠、命中检测
- `GE_Damage` 与伤害 `ExecCalc`
- 体力消耗/回复
- 闪避无敌帧
- 输入缓冲与连招系统
- 格挡、弹反、削韧、硬直
- 敌人角色与 AI、行为树节点
- 死亡、篝火休息、重生、关卡切换
- 存档系统
- HUD、UMG、CommonUI 菜单
- 武器、装备、背包、进度系统

M2（轻攻击 Ability、蒙太奇、攻击窗口、武器扫掠和伤害结算）已开始部分实现，当前进度、已验证内容与未完成项见 [M2 攻击与伤害实现记录](M2攻击与伤害实现记录.md)。

## 7. 相关文档

- [单人首期垂直切片技术方案](单人首期垂直切片技术方案.md)
- [M2 攻击与伤害实现记录（进行中）](M2攻击与伤害实现记录.md)
- [C++ + GAS + Lyra 架构设计](Cpp-GAS-Lyra架构设计.md)
- [核心流程总览](核心流程总览.md)
- [项目功能模块](项目功能模块.md)
