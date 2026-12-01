---
name: team-workflow
description: 为新项目初始化或恢复文件驱动的角色团队，处理明确的跨角色规划、交接、进度汇总与验收。用于建立团队或协调多角色任务；单角色任务优先使用对应角色 Skill，普通问答和微小修改不套完整团队流程。
metadata:
  version: 0.1.0
---

# Team Workflow

通用协作协议。默认提供 GM、Operation、PM、CTO 四个角色，项目可增减角色。Skill 提供方法，项目 Profile 定义该项目的职责，真实聊天和工具提供执行能力。

## 选择入口

- 初始化新团队：读 [bootstrap.md](references/bootstrap.md) 的“新项目”部分，使用 `assets/project-template/` 和 `assets/entrypoints/`。
- 恢复身份或未结任务：读 [bootstrap.md](references/bootstrap.md) 的“进入角色”部分。
- 规划、交接、汇总或验收：进入角色后按 [workflow.md](references/workflow.md) 选择流程。
- 读取、创建或修改配置和状态：查 [config-and-state.md](references/config-and-state.md)。
- 涉及真实聊天、派发或回报：先查 [codex-adapter.md](references/codex-adapter.md)。

只加载当前角色及任务所需资料。角色默认入口如下，实际路径以项目配置为准：

| 角色 ID | 入口 | 方法 |
| --- | --- | --- |
| `gm` | [team-gm](../team-gm/SKILL.md) | 项目目标、资源与跨角色协调、整体验收 |
| `operation` | [team-operation](../team-operation/SKILL.md) | 研究、内容、渠道和页面表达 |
| `pm` | [team-pm](../team-pm/SKILL.md) | 功能调研、feature 定义与功能验收标准 |
| `cto` | [team-cto](../team-cto/SKILL.md) | 技术设计、实现、验证与发布证据 |

## 执行约定

1. 明确本次工作角色和目标；没有指定角色时按现有上下文判断，必要时澄清，不默认接管 GM 或创建聊天。
2. 从项目 `coordination/TEAM_CONFIG.json` 读取 Profile 与状态入口。缺少配置时，可按用户任务独立给出建议或草稿；初始化、实际派单和团队状态写入需先建立对应项目资料。
3. 当前用户要求与项目适用规则优先于默认模板。已有授权不重复询问，缺失的授权不由角色身份补足。
4. 用户要求 plan first 时止于计划；没有跨角色依赖的低影响工作可直接完成并验证，不强制走四个岗位。
5. 保存交付和证据再回报。未发送、未验证、模拟结果和真实完成分别表述；不能把 Profile 存在当作成员已就绪。

这是一组指导型 Skill 与模板。当前没有自动调度器、初始化 CLI 或并发状态写入器；编辑共享状态时串行处理。不要声称已获得文件锁、已自动迁移或已验证真实会话通信。
