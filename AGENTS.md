# Soullike_58_CPP · Unreal C++ 项目协作指南

本工程文件为 `Soullike_58_CPP.uproject`，引擎关联为 `5.8`，是 C++ 项目（模块 `Soullike_58_CPP`）。先查看[项目功能模块](Docs/项目功能模块.md)、[资产迁移记录](Docs/资产迁移记录.md)与[架构设计](Docs/Cpp-GAS-Lyra架构设计.md)，根据任务查阅专项文档，以当前工程读回为准。用户要求和项目明确的业务约束优先于模板默认值。

相邻参考工程为 `../SoulslikeFramework 5.8/SoulslikeFramework.uproject`（纯蓝图旧工程，只读参考）。本工程只迁移了旧工程的运行时非蓝图资产、文档与自动化工具；**蓝图、Widget、Data、Structures/Enums、Maps、`_Utility` 未迁移，只作行为参考，不要复制或修改参考工程，也不要新建业务蓝图替代 C++ 逻辑**。

## 任务入口

| 任务 | 技能与文档 |
| --- | --- |
| C++ / GAS / Lyra 架构开发 | [架构设计](Docs/Cpp-GAS-Lyra架构设计.md) · [项目功能模块](Docs/项目功能模块.md) · [项目开发规范](Docs/项目开发规范.md) |
| 业务模块参考（旧蓝图实现，只读） | [模块索引](Docs/Modules/README.md) · [核心流程总览](Docs/核心流程总览.md) · 七个业务域 |
| 蓝图 / UI 参考查询（只读） | [ue-blueprint](.agents/skills/ue-blueprint/SKILL.md) · [ue-widget](.agents/skills/ue-widget/SKILL.md) · 仅用于读参考工程，不在新工程写蓝图/Widget |
| PIE 和回归测试 | [ue-pie-test](.agents/skills/ue-pie-test/SKILL.md) · [工程自动化](Docs/工程自动化.md) |
| 编辑器、MCP、VibeUE 排障 | [ue-troubleshooting](.agents/skills/ue-troubleshooting/SKILL.md) · [VibeUE 操作指南](Docs/VibeUE操作指南.md) |
| 通用工具、技能回传与冲突 | [ue-template-sync](.agents/skills/ue-template-sync/SKILL.md) · [通用模板同步](Docs/通用模板同步.md) |
| 数据索引（旧工程参考） | [数据资产与配置索引](Docs/数据资产与配置索引.md) · [结构体与枚举字段](Docs/结构体与枚举字段.md) |

未自动加载技能时按相应链接读取。只加载与当前任务有关的资料。

## 执行环境

- 执行方为 opencode。Unreal MCP 已在项目根目录 `opencode.json` 注册为远程服务 `unreal`，地址 `http://127.0.0.1:8000/mcp`，协议按 `legacy` 握手，工具经 Code Mode 以 `tools.unreal.*` 暴露。`Soullike_58_CPP.uproject` 已显式启用 `VibeUE`、`ModelContextProtocol`、`AllToolsets`，修改 `.uproject` 后需重启编辑器生效。
- 不使用 `.codex/`，MCP 只由 `opencode.json` 声明；不要再引入第二份客户端配置争用同一编辑器。
- 端口 `8000` 同一时间只能由一个编辑器占用。参考工程与新工程同时打开时，MCP 可能连到旧工程；动手前必须核对实际工程绝对路径是 `H:\unreal project\Soullike_58_CPP\Soullike_58_CPP.uproject`，必要时关闭参考工程后再重启新工程。
- 编辑器未开启或 MCP 未连通时，先按 [VibeUE 操作指南](Docs/VibeUE操作指南.md#连接核对)修连接，不要改用临时脚本直连端口绕过配置。

## 工程与内容边界

- 业务逻辑写进 `Source/` 的 C++ 模块；增量迁移时保持参考工程的对外行为与资产路径契约，只读对照 `../SoulslikeFramework 5.8` 与 `Docs/Modules/`。
- 迁移到本工程的资产保留原 `/Game/SoulslikeFramework/...` 路径，共 798 个非蓝图资产；迁移算法与排除项见[资产迁移记录](Docs/资产迁移记录.md)。这些资产可能仍引用未迁移的蓝图/结构/数据包（例如蒙太奇引用旧动画通知蓝图、LevelSequence 引用旧蓝图 Actor），在 C++ 中逐步替换为 C++ 类。
- 不从磁盘直接解析 `.uasset` 资产内容；状态与变更读取使用 MCP / Unreal Python API 和完整资产路径。纯审查任务保持只读。

## 编辑器操作

- 先核对 MCP 实际连接的工程绝对路径、世界、PIE 状态和任务范围。同名工程也核对目录。未确认时保持只读。一个编辑器同一时间只由一个执行方换图、修改资产、启动 PIE 或调整设置。
- 使用 MCP 或 Unreal Python API 和完整资产路径，不从磁盘直接解析蓝图资产。创建前检查是否存在，优先扩展项目类或现有接口。修改插件资产前说明影响并取得明确同意。
- 在支持的字段接口上原地修改。批量操作先预演，保护已有未保存改动。记录本次涉及的路径与调用链，编译、保存和回读变更，运行相应验证。纯审查任务保持只读。
- 只对已确认的测试关卡执行 PIE。可见变化要看截图，运行中的 HUD 用游戏画面。未执行的验证如实列出。
- 按[维护规则](Docs/项目开发规范.md#工具与技能持续维护机制)在任务开始时查重复，交付前同步工具、技能和索引。


<!-- ue-blueprint-template:sync-v2 -->
## 通用工具和技能双向同步

每次开发开始时先读 [ue-template-sync](.agents/skills/ue-template-sync/SKILL.md) 和[双向同步指南](Docs/通用模板同步.md)，用 Python 3.11+ 从工程根目录运行 `Tools/TemplateSync/sync.py --pull-dry-run`。核对来源和差异，有可信更新时主动执行 `--pull`，再按[通用扩展](Docs/工程自动化.md#通用扩展)读取本次技能。仅咨询、只读审查和明确禁用同步时不写入。遇到冲突或测试失败时保留现场，报告未同步项。

开发任务涉及 Tools/Unreal、.agents/skills 或共享清单时，交付前用同一脚本 `--dry-run`，按[分类规则](Docs/通用模板同步.md#分类规则)处理 REVIEW。仅对核准的通用改动依次执行 `--prepare` 和 `--publish`，核对备份、归档、来源版本和再预演结果，按拉取流程刷新索引。除用户明确禁止外，无需另行提醒。禁止回传业务内容、凭据或删除操作，不强制覆盖，不改写其他工程。
