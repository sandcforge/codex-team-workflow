---
name: team-workflow
description: 用分层项目文件恢复角色工作，维护跨任务记忆、任务交接与归档；支持 GM 调度和直接角色对话，包括 UI/UX、Senior SWE 或 QA。用于团队初始化、任务补充、交接、记忆整理和断点恢复；普通问答和微小修改不强制委派。
metadata:
  version: 0.3.5
---

# Team Workflow

角色身份由 Skill、项目 PROFILE 和已验收记忆恢复，不依赖固定聊天或某一次 subagent。用户可以直接与某个角色对话；只有需要真实独立交付时才委派。每个项目仍只有一个共享状态维护者（默认 GM），直接对话不自动转移调度权。

## 上下文分层

| 层 | 内容 | 默认加载边界 |
| --- | --- | --- |
| 通用角色 Skill | 可跨项目复用的方法 | 当前角色；不保存业务事实 |
| 项目 PROFILE | 职责、决策边界、协作接口 | 当前角色；不写任务进度 |
| 项目共识 | PROJECT、DECISIONS、授权与适用规则 | 当前任务所需；角色记忆引用而不复制 |
| 角色长期记忆 | 配置 `context` 指向 MEMORY.md 或旧 CONTEXT.md | 已验收、仍有效、跨任务有价值的知识 |
| 任务工作集 | TASK.md 导航、CURRENT_STATE、冻结 INPUT、CHECKPOINT、RESULT | 当前任务和最近恢复点；旧运行按需读取 |

PROFILE 不是全局 AGENTS.md：通用方法放 Skill，项目角色定制留在项目。任务动态资料用 TASK.md，不把进度写入自动发现的 AGENTS.md。归档采用原位标记，排除默认恢复列表，保留路径与证据。

- 用户或 GM 要求完整 feature 交付时，读 [Feature 交付流程](references/feature-delivery.md)。
- 初始化或恢复：读 [bootstrap.md](references/bootstrap.md)。
- 记忆提炼、去重、过时处理与任务归档：读 [memory-lifecycle.md](references/memory-lifecycle.md)。
- 任务拆分、交接、验收与上下文维护：读 [workflow.md](references/workflow.md)。
- 用户给已有任务补资料、约束或验收条件：读 [task-updates.md](references/task-updates.md)，先落盘再协调执行。
- CLI、文件格式、写入和恢复规则：读 [config-and-state.md](references/config-and-state.md)。
- 启动、等待、停止 subagent 和记忆设置：读 [codex-adapter.md](references/codex-adapter.md)。

独立入口为 [GM](../team-gm/SKILL.md)、[Operation](../team-operation/SKILL.md)、[PM](../team-pm/SKILL.md)、[CTO](../team-cto/SKILL.md)。另外三个独立角色共用本入口，各有自己的 Profile、记忆与任务。仅按当前角色读对应方法，实际职责以项目 Profile 为准。

- UI/UX 或 UX/UI 对应 [ux-ui](references/methods/ux-ui.md)，负责交互、视觉和体验复查。
- Senior SWE 对应 [senior-swe](references/methods/senior-swe.md)，负责实现、自测和修复。
- QA 对应 [qa](references/methods/qa.md)，负责独立端到端验证、回归和复测。

直接问答、简短计划、单人低风险小改按 [最小恢复范围](references/bootstrap.md) 使用 context-pack 或复用已读资料，不建任务树。收到任务 INPUT 时先按下方协议核对身份与来源，再读本角色方法。按[协作流程](references/workflow.md)保存 CHECKPOINT，用 `submit` 提交 RESULT，向 GM 回报交付、证据路径及未通过项。worker 不递归派发。

## 执行原则

1. 核对当前项目根目录及 project_id。只加载该项目及本任务所需资料；通用 Skill 可共用，不导入其他项目的聊天或业务记录。
2. 接管或调度时 GM 用 `scripts/team.py --project <绝对路径> --compact resume` 恢复；前台角色加 `--role cto` 等，仅载入自己的资料与任务。新 subagent 先 `check-run`，再用 `input-show --task ID --run RUN` 读取任务合同与来源索引；按需读取冻结来源，不整包输出 INPUT.json。
3. 委派使用当前环境原生 subagent 工具，明确不继承父聊天历史。角色登记、职责小改和简单状态查询由 GM 直接处理；除用户明确要求，不单独启动角色做就绪确认。只为有独立交付的任务委派，不为每项工作启动全员。用户或项目适用指令授权这种团队工作时，在该范围内推进，无需逐次重复申请。
4. GM 负责共享上下文和任务状态；worker 只写本次交付目录及明确分配的源码路径，并提交结果与候选知识。先落盘再回报。
5. 用户要求 plan first 时仅交付计划。已有授权不重复询问；模板、角色名和文件记录不扩大用户授权。
6. 缺原生工具、无法确保新执行上下文，或无法确认记忆配置时报告实际能力，不能把同一聊天切换角色或模拟回执称为独立执行。
7. 长期记忆不替代任务状态或用户授权。新证据与旧记忆冲突时核对原始决定、适用范围及有效版本；不能按文件修改时间盲选。整理记忆先保留原文与来源，归档前记录记忆审查结论。

CLI 的模型可见回执优先使用 `--compact`；旧版完整 JSON 输出保持兼容。已读且未变的 Skill／来源不重复全文读取；冷启动、压缩丢失内容或版本变化时按需补读。

恢复时检查 task_errors，不把不可读任务视为不存在。新 checkout 的独立本地接入与完整历史恢复分别处理；取消任务通过 task-cancel 留下原因和停止证据。具体条件及命令见上述恢复、生命周期和 CLI 引用。

本地 CLI 提供项目内路径检查、文件锁、revision 检查和可恢复写入。它不会调用模型或执行对外操作，也不构成文件访问沙箱。真实任务调用原生 subagent；不需要额外 API 服务。

调用 CLI 的 check-run / submit 时允许其管理项目锁、提交回执和事务元数据；这不授权 worker 手工编辑共享任务状态或长期上下文。
