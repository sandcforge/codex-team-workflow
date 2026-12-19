# Design sources

本仓库包含原创流程、角色 Skill 和模板，参考以下项目的组织方法。它不是上游项目的分支、官方集成或运行时依赖；没有复制上游角色提示词、脚本或模板；链接保留用于追溯设计来源。

固定参考版本记录于 2026-12-01。实施时应核对该版本中的具体内容及许可证；如复制或改写上游内容，保留相应的版权、许可和来源说明。本轮为源码与模板阶段；正式发行版本前确定本仓库许可证。

| 来源 | 固定提交 | 采用范围 |
| --- | --- | --- |
| [BMAD-METHOD](https://github.com/bmad-code-org/BMAD-METHOD) | [`6f79ae327c59d65be3ee502c0fd0fd625caa7978`](https://github.com/bmad-code-org/BMAD-METHOD/tree/6f79ae327c59d65be3ee502c0fd0fd625caa7978) | 流程轻重选择、交付与验证闭环、通用配置与项目定制分离 |
| [Agency Agents](https://github.com/msitarzewski/agency-agents) | [`8ae6164602c95ca78828b148b9052460ee426885`](https://github.com/msitarzewski/agency-agents/tree/8ae6164602c95ca78828b148b9052460ee426885) | 少量专业方法，由已有岗位按需使用 |

具体参考入口：

- [BMAD：定制](https://github.com/bmad-code-org/BMAD-METHOD/blob/6f79ae327c59d65be3ee502c0fd0fd625caa7978/docs/customize/customize-bmad.md)
- [BMAD：构建与验证](https://github.com/bmad-code-org/BMAD-METHOD/blob/6f79ae327c59d65be3ee502c0fd0fd625caa7978/docs/build/build-a-change.md)
- [BMAD：Product Manager](https://github.com/bmad-code-org/BMAD-METHOD/blob/6f79ae327c59d65be3ee502c0fd0fd625caa7978/docs/agents/john-pm.md) — 参考从用户问题形成需求的方法；本仓库将 PM 收敛为功能调研与 feature 定义。
- [BMAD：Skills 与 Agents](https://github.com/bmad-code-org/BMAD-METHOD/blob/6f79ae327c59d65be3ee502c0fd0fd625caa7978/docs/reference/skills-and-agents.md)
- [Agency：Project Shepherd](https://github.com/msitarzewski/agency-agents/blob/8ae6164602c95ca78828b148b9052460ee426885/project-management/project-management-project-shepherd.md)
- [Agency：Content Creator](https://github.com/msitarzewski/agency-agents/blob/8ae6164602c95ca78828b148b9052460ee426885/marketing/marketing-content-creator.md)
- [Agency：Evidence Collector](https://github.com/msitarzewski/agency-agents/blob/8ae6164602c95ca78828b148b9052460ee426885/testing/testing-evidence-collector.md)
- [Agency：Codex 集成](https://github.com/msitarzewski/agency-agents/blob/8ae6164602c95ca78828b148b9052460ee426885/integrations/codex/README.md)

采用的是适合本方案的原则。上游角色中固定的技术栈、增长数字、路径、工具假设和强制返工规则不自动成为本方案要求。

运行适配参考：[Codex Subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents) 和 [Memories](https://learn.chatgpt.com/docs/customization/memories)，于 2026-12-01 核对。v0.2 CLI 为本仓库原创，不复制上游实现。

## Taste

仅供 `ux-ui` 角色在视觉任务中选用的本地设计资料来自 [Leonxlnx/taste-skill 2.6](https://github.com/Leonxlnx/taste-skill/tree/bada7b70eb0c0f0d59ebfeac5c3022d54646b0eb/skills/taste-skill)（[MIT 许可](https://github.com/Leonxlnx/taste-skill/blob/bada7b70eb0c0f0d59ebfeac5c3022d54646b0eb/LICENSE)）。如需配置，将该版本的 `skills/taste-skill` 目录及根许可放在 `$CODEX_HOME/role-resources/team-ux-ui/taste-skill/`，默认 `CODEX_HOME` 为 `~/.codex`。团队包不分发上游文件，不注册全局入口或钩子。角色范围由工作流约定，文件系统权限仍由宿主管理。
