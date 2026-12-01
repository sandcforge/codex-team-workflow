# Codex Team Workflow

面向新项目的可复用 Codex 团队协作方案：**GM／运营／CTO** 三个初始角色，后续按项目需要扩展。

A reusable team workflow for new Codex projects, starting with General Manager, Operations, and CTO roles.

**当前状态：Plan first。仓库仅包含设计计划，尚未实现或发布可安装的 Skill、脚本或自动调度服务。**

方案结合三部分：

- 以角色 Profile、会话注册和任务文件承载职责与工作进度。
- 参考 BMAD 的任务流程和分层定制方式。
- 从 Agency Agents 选择少量协调、内容和证据检查方法，融入现有角色。

首版计划直接利用 Codex 当前环境提供的能力；不要求另建 API 服务。具体工具可用性在接入时检查，Profile 本身不会创建聊天或授予权限。

| 初始角色 | 主要职责 |
| --- | --- |
| GM | 目标、优先级、任务协调、依赖和验收 |
| 运营 | 研究、内容、品牌表达、页面设计与体验要求 |
| CTO | 架构、开发、Git、测试与技术发布 |

新增角色通过 Profile、角色配置和会话登记接入，不改变通用流程。公共仓库保存通用方法与模板；每个项目保存自己的目标、职责定制、授权和运行数据。

- [完整实施计划（中文）](docs/PLAN.zh-CN.md)
- [设计来源与固定参考版本](SOURCES.md)

本方案仅面向主动采用它的新项目，不承担现有项目迁移。实施、安装以及真实会话协作另按明确的实施指令推进。
