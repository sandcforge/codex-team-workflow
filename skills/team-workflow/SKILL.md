---
name: team-workflow
description: 在当前项目用文件保存团队上下文，恢复 GM 工作并按任务启动 PM、Operation、CTO subagent。用于新项目初始化、任务补充信息、跨角色交接与断点恢复；普通问答和微小修改不强制委派。
metadata:
  version: 0.2.1
---

# Team Workflow

每个项目一个当前 GM 入口，角色知识由项目文件保存。执行者可随时重建，不依赖四个固定聊天。当前任务运行时仍有上下文，角色 Skill 本身不是常驻进程。

- 初始化或恢复：读 [bootstrap.md](references/bootstrap.md)。
- 任务拆分、交接、验收与上下文维护：读 [workflow.md](references/workflow.md)。
- 用户给已有任务补资料、约束或验收条件：读 [task-updates.md](references/task-updates.md)，先落盘再协调执行。
- CLI、文件格式、写入和恢复规则：读 [config-and-state.md](references/config-and-state.md)。
- 启动、等待、停止 subagent 和记忆设置：读 [codex-adapter.md](references/codex-adapter.md)。

入口为 [GM](../team-gm/SKILL.md)、[Operation](../team-operation/SKILL.md)、[PM](../team-pm/SKILL.md)、[CTO](../team-cto/SKILL.md)。岗位可扩展，职责以项目 Profile 为准。PM 聚焦功能调研和 feature 定义，GM 决定项目优先级与资源。

## 执行原则

1. 核对当前项目根目录及 project_id。只加载该项目及本任务所需资料；通用 Skill 可共用，不导入其他项目的聊天或业务记录。
2. GM 用 `scripts/team.py --project <绝对路径> resume` 恢复。新 subagent 由 GM 提供该次 INPUT 路径；工作前执行 `check-run` 并读取同目录 INPUT.json。
3. 委派使用当前环境原生 subagent 工具，明确不继承父聊天历史。只为有独立交付的任务委派，不为每项工作启动全员。用户或项目适用指令授权这种团队工作时，在该范围内推进，无需逐次重复申请。
4. GM 负责共享上下文和任务状态；worker 只写本次交付目录及明确分配的源码路径，并提交结果与候选知识。先落盘再回报。
5. 用户要求 plan first 时仅交付计划。已有授权不重复询问；模板、角色名和文件记录不扩大用户授权。
6. 缺原生工具、无法确保新执行上下文，或无法确认记忆配置时报告实际能力，不能把同一聊天切换角色或模拟回执称为独立执行。

本地 CLI 提供项目内路径检查、文件锁、revision 检查和可恢复写入。它不会调用模型或执行对外操作，也不构成文件访问沙箱。真实任务调用原生 subagent；不需要额外 API 服务。

调用 CLI 的 check-run / submit 时允许其管理项目锁、提交回执和事务元数据；这不授权 worker 手工编辑共享任务状态或长期上下文。
