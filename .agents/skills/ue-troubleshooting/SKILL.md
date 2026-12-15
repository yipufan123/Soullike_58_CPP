---
name: ue-troubleshooting
description: 定位本项目 VibeUE 或 Unreal MCP 连接错误、工程不匹配、编辑器卡顿、PIE 残留或构建环境异常时使用。
---

查[VibeUE 操作指南](../../../Docs/VibeUE操作指南.md)。先区分端口可达、MCP 可调用、项目匹配、编辑器世界可用与游戏世界就绪。结合本次进程 PID、会话时间和心跳判断，忽略旧会话信号。不要因单次超时重启或终止其他编辑器。

接口差异先发现签名。PIE 异常先核对运行 ID、终态、撤场及原设置。涉及构建时查询 WorkflowService.get_environment()。在对应文档中记录有证据的原因、修复和复验步骤。
