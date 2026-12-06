# 扩展角色

角色 ID 来自项目配置，不固定为四项。以 QA 为例，先创建 `team/qa/PROFILE.md` 和 `team/qa/MEMORY.md`，再在 TEAM_CONFIG 的 roles 中加入：

```json
"qa": {
  "enabled": true,
  "profile": "team/qa/PROFILE.md",
  "context": "team/qa/MEMORY.md",
  "skill": null,
  "methods": ["evidence"]
}
```

`skill: null` 使用公共工作流和项目 Profile；不需要固定 QA 聊天。GM 可按 `qa` 创建任务，并在当前授权下启动全新 subagent。项目上下文路径即使放在自定义目录，也受到任务写入范围保护。

Profile 可声明派发模型和推理强度，具体格式和优先级见[原生派发规则](../skills/team-workflow/references/codex-adapter.md)。

需要拆开技术计划、编码和独立测试的项目，可用相同方式登记 `senior-swe` 和 `qa`，并同步更新 CTO 及其他相关 Profile。CTO 出书面计划并复核实现；Senior SWE 按计划实现、运行自测并修复缺陷；QA 根据 PM 验收标准独立执行功能测试、端到端测试和回归测试，并提交可复现的缺陷与复测证据。GM 负责派发、协调交接和整体验收。UX/UI 也可作为项目角色加入，由 Profile 定义交互、视觉规范和体验复查职责。

停用岗位前先处理它的未结任务。包升级不覆盖项目职责、上下文、授权或历史交付。
