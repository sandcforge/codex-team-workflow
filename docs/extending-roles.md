# 扩展角色

角色 ID 来自项目配置，不固定为四项。以 QA 为例，先创建 `team/qa/PROFILE.md` 和 `team/qa/CONTEXT.md`，再在 TEAM_CONFIG 的 roles 中加入：

```json
"qa": {
  "enabled": true,
  "profile": "team/qa/PROFILE.md",
  "context": "team/qa/CONTEXT.md",
  "skill": null,
  "methods": ["evidence"]
}
```

`skill: null` 使用公共工作流和项目 Profile；不需要固定 QA 聊天。GM 可按 `qa` 创建任务，并在当前授权下启动全新 subagent。项目上下文路径即使放在自定义目录，也受到任务写入范围保护。

QA 报告验收证据和问题，GM 更新共享状态；QA 不直接改被检查者的结果或长期知识。仅当确实需要跨项目复用的新方法时才新增独立 Skill。

停用岗位前先处理它的未结任务。包升级不覆盖项目职责、上下文、授权或历史交付。
