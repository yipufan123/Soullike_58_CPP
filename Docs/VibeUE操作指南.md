# VibeUE 操作指南

## 连接核对

安装器只检查配置和可选的本机 TCP 连通性。VibeUE 和依赖插件需要在对应 UE 版本中可用。核对编辑器插件状态和项目根目录 `opencode.json` 里的 `mcp.servers.unreal`。端口可达仍可能连接到另一个工程。

通过 Unreal MCP 的 execute_python_code 首先执行下列只读检查。与实际打开的工作区绝对路径逐项比对，预期工程文件为 `Soullike_58_CPP.uproject`（位于 `H:\unreal project\Soullike_58_CPP`）；如仍返回参考工程的 `SoulslikeFramework.uproject`，说明端口被旧工程编辑器占用，先关闭旧编辑器再重启新工程。项目同名时也必须核对目录。

```python
import unreal
from pathlib import Path
project_file = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.get_project_file_path())).resolve()
editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
print(project_file, editor.get_editor_world(), editor.get_game_world())
print({k: hasattr(unreal, k) for k in ("BlueprintService", "WorkflowService", "PerformanceService")})
```

如果目标不符，停止编辑和 PIE，先校正连接。就绪文件位于当前工程 Saved/VibeUE/Signals。匹配存活的 PID、启动时刻和本次心跳，避免把旧记录当作当前进程。检查限帧、模态窗口、游戏线程和正在进行的任务，再判断是否需要重启。

## opencode 接入

MCP 由项目根目录 `opencode.json` 声明，opencode 启动时自动连接，不需要手工启动客户端：

```json
"mcp": {
  "servers": {
    "unreal": {
      "type": "remote",
      "url": "http://127.0.0.1:8000/mcp",
      "oauth": false,
      "protocol": "legacy"
    }
  }
}
```

用 `opencode mcp list` 核对 `unreal` 为 connected。编辑器未运行时连接失败属预期，重启编辑器后在同一会话重连即可，不要为此改动项目配置。工具按 Code Mode 分组为 `tools.unreal.*`，`execute_python_code` 仍是执行 Unreal Python 的入口。

## 调用接口

本模板基于 UE 5.8 和 VibeUE 5.0 环境中验证过的接口。版本变化时核对实际签名。优先通过 MCP 的 call_tool 查询 ToolsetRegistry.AgentSkillToolset 的 ListSkills 和 GetSkills，按工作领域加载插件技能。用 discover_python_class 查类与方法。项目技能定义流程和验收，插件技能提供接口细节。需要时按需查阅[VibeUE 官方 Agent 指南快照](VibeUE官方Agent指南.md)；与本文或项目规则冲突时以项目和本文为准。

- 资产查询用 EditorAssetLibrary 或 EditorAssetSubsystem。编辑器和游戏世界分别用 UnrealEditorSubsystem 的 get_editor_world 与 get_game_world。
- 图表检查依赖 BlueprintService 的 list_graphs、get_nodes_in_graph、get_connections 和 analyze_graph_layout。检查时退出 PIE。修改使用支持的接口，保存后回读。
- 可重复测试用 WorkflowService.run_scenario，分次调用 get_scenario。禁止在编辑器线程阻塞等待。基于现场状态断言，避免仅凭固定延时判断通过。
- 构建或工具链异常先调用 WorkflowService.get_environment()，核对引擎路径、构建入口、编译器和本次构建结果。只修改蓝图不要求进行 C++ 构建。

## 操作与证据

- 无人值守变更使用 WorkflowService.start_run 开始记录，attach_run_artifact 附上本次证据，finish_run 按实际结果结束。批量操作先预演并核对影响范围。
- 可见改动后用 capture_image 取图并实际检查。场景用 editor，编辑器面板用 window，PIE 和 HUD 用 game。无法截图时说明缺少的验证。
- 后台限帧调整前记录原值，结束后恢复。测试失败时检查最后断言、世界路径、撤场状态和错误日志。不要终止他人的 PIE。
- 插件升级后比对接口，保留人工维护的 AGENTS.md 和项目专属内容。不要用插件生成的完整模板覆盖已有规则。
