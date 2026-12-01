# 接入新项目

当前交付为五个 Skill 和四角色模板，包版本 `0.1.0`。尚未提供初始化 CLI、自动调度或并发状态更新器。下面的安装与初始化是用户选择采用时执行的步骤，仓库开发本身不会替你安装。

## 先从源码使用

尚未安装时，可以让当前 Codex 读取本仓库某个角色的 `SKILL.md`，并指定目标新项目。角色依赖相邻的 `team-workflow`，应保留仓库目录结构。

示例指令中的路径需换成自己的实际路径：

```text
读取 /path/to/codex-team-workflow/skills/team-pm/SKILL.md，
在当前新项目中担任 PM，调研“图书列表筛选”功能并写 feature 定义。
本轮只交付调研和定义，不开始开发。
```

已有 `TEAM_CONFIG.json` 时先按其角色 Profile 工作。没有配置时可以提供功能草稿，但不能声称已有真实团队聊天或完成派单。

## 安装五个 Skill

五个目录须放在同一个 Skills 根目录，版本一致。角色入口使用相对路径读取公共协议，单独复制一个角色目录不能完整工作。无需安装原版 BMAD 或 Agency Agents。

在本仓库根目录运行以下命令可复制到个人技能目录。它会先检查全部同名路径，发现已有安装就停止，不覆盖用户内容：

```sh
(
  set -eu
  skills_root="${CODEX_HOME:-$HOME/.codex}/skills"
  for source in skills/*; do
    name="${source##*/}"
    if [ -e "$skills_root/$name" ] || [ -L "$skills_root/$name" ]; then
      printf 'Existing skill; compare before updating: %s\n' "$skills_root/$name" >&2
      exit 1
    fi
  done
  mkdir -p "$skills_root"
  for source in skills/*; do
    cp -R "$source" "$skills_root/"
  done
)
```

复制后在目标 Codex 环境确认能发现并加载各 Skill。当前仓库已验证文件结构和相对引用；真实安装后的发现与会话行为仍需在目标环境核对，不能由静态检查推定。

更新时先比较版本与本地差异、保存旧包，再整体更新五个目录。不要顺带覆盖业务项目的 Profile、授权或任务文件。当前只支持包和项目 `workflow_version` 完全一致；不兼容时保持只读并给出迁移差异。

## 初始化项目文件

可向 Codex 发出：

```text
用 $team-workflow 在当前新项目初始化 GM、Operation、PM、CTO。
项目目标是让读者维护自己的图书清单，内部沟通和产品文案用中文。
先显示文件差异，再创建不冲突的文件；本轮不创建聊天、不派发任务。
```

Agent 应按 [bootstrap](../skills/team-workflow/references/bootstrap.md) 把 `assets/project-template/` 内容放入指定项目，并增量合并 `assets/entrypoints/` 的 AGENTS 和忽略规则。不会复制其他项目的数据。

必须填写或核实：

- `project.name`、`goal`、`repository`、`output_language`。
- 需要启用的角色及其 Profile 定制；默认 `gm`、`operation`、`pm`、`cto`。
- 项目规则、开发和发布说明的实际路径。无相关说明时列表可为空。

项目会生成 `team/<role>/PROFILE.md` 和 `coordination/` 中四份 JSON。注册表、授权、任务索引默认空白。模板中的 `null` 是待配置数据，不是实际项目身份。

## 调用角色

```text
$team-gm 明确这个项目的首版目标、优先级与各角色交付。
$team-pm 调研“标签筛选”功能，比较方案并写 feature brief。
$team-operation 根据 feature 定义准备页面文案、空状态和素材交接。
$team-cto 按已确定的 feature 定义实现功能，并给出相关测试证据。
```

角色入口不会启动常驻 Agent。真实聊天需由用户明确要求创建或登记；实际跨会话发送遵守当前授权与工具能力。同一聊天切换角色属于同一执行者，不算独立复核。

PM 重点产出功能调研及定义，不默认承担项目优先级、资源或发布管理。参见 [四角色演练场景](../examples/new-project/SCENARIO.md) 和 [扩展角色](extending-roles.md)。
