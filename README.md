# Codex Team Workflow

面向新项目的 Codex 团队 Skill 与模板：**GM／Operation（运营）／PM（产品经理）／CTO**，可按项目增加岗位。

Reusable Codex Skills and project templates for GM, Operation, PM, and CTO roles.

**当前：阶段 1 已实现，源码版本 `0.1.0`。** 包含一个公共流程 Skill、四个角色入口、项目及交付模板。初始化 CLI、自动调度、并发状态写入和真实多会话验证留在后续阶段。

| 角色 | 核心职责 | Skill | 项目模板 |
| --- | --- | --- | --- |
| GM | 项目目标、优先级、资源、协调与整体验收 | [team-gm](skills/team-gm/SKILL.md) | [Profile](skills/team-workflow/assets/project-template/team/gm/PROFILE.md) |
| Operation | 市场与用户资料、内容、渠道和页面呈现 | [team-operation](skills/team-operation/SKILL.md) | [Profile](skills/team-workflow/assets/project-template/team/operation/PROFILE.md) |
| PM | **功能调研与 feature 定义**：场景、范围、行为规则、验收标准 | [team-pm](skills/team-pm/SKILL.md) | [Profile](skills/team-workflow/assets/project-template/team/pm/PROFILE.md) |
| CTO | 技术方案、实现、Git、测试与发布证据 | [team-cto](skills/team-cto/SKILL.md) | [Profile](skills/team-workflow/assets/project-template/team/cto/PROFILE.md) |

[team-workflow](skills/team-workflow/SKILL.md) 维护初始化、恢复、交接和验收的公共协议。四个角色入口依赖它，五个目录应保持相邻并使用同一版本。方法参考 BMAD 的流程和定制结构，以及 Agency Agents 的少量协调、内容和证据检查方法；无需安装上游框架或另建 API 服务。

PM 提供功能对比和取舍建议，GM 决定项目优先级与资源。角色文档是可调用的方法和职责模板，不是自动运行的常驻 Agent，也不会创建聊天或授予权限。

- [接入与使用](docs/getting-started.md)：直接读取源码、手动安装及初始化新项目。
- [扩展角色](docs/extending-roles.md)：新增 Profile 和配置即可加入岗位。
- [四角色示例](examples/new-project/SCENARIO.md)：虚构图书清单功能的交接。
- [实施计划](docs/PLAN.zh-CN.md)、[验证记录](docs/VALIDATION.md)、[设计来源](SOURCES.md)。

项目配置、空注册表、空授权和空任务索引在 [project-template](skills/team-workflow/assets/project-template/)；按角色可使用 [交付模板](skills/team-workflow/assets/deliverables/)。业务项目生成的 Profile 归项目维护，包更新不覆盖定制。

分发包检查仅需 Python 3.9+：

```sh
python3 scripts/validate_bundle.py
```

本仓库仅面向主动采用它的新项目，公共模板不包含真实项目身份、授权或历史任务。真实工具发现、会话协作和业务操作按目标环境与用户授权处理。
