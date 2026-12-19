# 扩展角色

## 旧项目补岗

新模板启用 `gm`、`operation`、`pm`、`cto`、`ux-ui`、`senior-swe` 和 `qa`。升级安装包或重复初始化不会改写已有项目。三个新岗位使用公共 Skill，分别保有项目 Profile、长期记忆、任务和交付。

1. GM 核对现有分工与未结任务。保留已有同职岗位及其 ID，例如 `swe`。修改配置会使依赖旧配置的输入过期，先协调运行中的任务。
2. 从[默认配置](../skills/team-workflow/assets/project-template/coordination/TEAM_CONFIG.json)的 `roles` 选取缺失岗位，将[角色模板](../skills/team-workflow/assets/project-template/team)下对应的 PROFILE.md 和 MEMORY.md 放到项目配置指定的位置。合并缺失的角色键，保留项目身份、授权、历史和定制。同步调整职责有交叉的旧 Profile。
3. 用 `--compact resume --role <实际 ID>` 分别核对入口和来源。按[交付流程](../skills/team-workflow/references/feature-delivery.md)安排后续任务。停用岗位前处理未结任务，保留历史证据。

## 自定义角色

例如添加编辑岗，在项目中创建 `team/editor/PROFILE.md` 和 `team/editor/MEMORY.md`，并将以下键合入 `roles`。

```json
{
  "editor": {
    "enabled": true,
    "profile": "team/editor/PROFILE.md",
    "context": "team/editor/MEMORY.md",
    "skill": null,
    "methods": ["evidence"]
  }
}
```

`skill: null` 使用公共工作流和项目 Profile。GM 可按 `editor` 创建任务，独立交付按授权派发。项目上下文路径即使在自定义目录，也受到任务写入范围保护。Profile 可声明模型和推理强度，详见[原生派发规则](../skills/team-workflow/references/codex-adapter.md)。

## 旧版岗位示例

[旧版配置片段](../skills/team-workflow/assets/feature-roles/roles.json)保留了为四岗位模板追加 `swe` 和 `qa` 的示例。它只用于识别旧配置，不参与初始化。新项目使用 `senior-swe`，旧项目若沿用 `swe`，由 GM 通过任务输入传递适用的开发规则。
