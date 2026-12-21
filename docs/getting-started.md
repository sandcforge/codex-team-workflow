# v0.3 接入与使用

五个 Skill 应相邻安装且版本均为 `0.3.5`。初次安装可使用 Codex 的 skill-installer，从本仓库选择 `skills/team-workflow`、`skills/team-gm`、`skills/team-operation`、`skills/team-pm`、`skills/team-cto`。更新前比较旧版和个人定制，备份到 Skills 目录之外，验证新包后整体替换；不覆盖业务项目 Profile 或运行记录。

## 新项目初始化指令

在目标项目自己的新聊天里发送，补齐项目资料：

```text
使用 $team-workflow v0.3 初始化当前新项目。
项目名称：【填写】
项目目标：【填写】
产品内容语言：【填写】；内部沟通中文。

当前聊天担任 GM。先核对项目目录，预览初始化差异，再创建不冲突的文件。
采用文件上下文和按任务启动的 subagent，不创建固定聊天。
我授权 GM 在本项目已明确的任务范围内，按需委派 PM、Operation、UX/UI、CTO、Senior SWE 和 QA，
使用全新执行上下文，读取本项目文件，保存交付与检查点，并汇总验收。
GM 统一维护共享上下文和状态；worker 直接编写的文件限定于任务交付和获授权源码。
CLI 管理的提交回执、锁和事务文件属于正常提交步骤。
检查宿主实际加载的记忆设置；不要引入其他项目的业务上下文。
按角色 Profile 中已配置的模型和推理强度派发，其余沿用宿主设置。已有授权不重复确认，业务操作不从角色身份推导许可。
本轮只初始化并汇报配置结果，不开始业务任务。
```

如果 `.codex/config.toml` 与模板完全相同，初始化直接保留；已有定制内容时先核对并合并所需记忆设置，再在 init 命令加 `--keep-host-config`，CLI 原样保留该文件并在回执列出。此参数不证明宿主已加载设置，仍须核实。当前 CLI 不自动迁移 schema 1 的项目；新项目直接使用 schema 2。

## 本地命令

将 `<skill-dir>` 换为已安装 `team-workflow` 的路径；`--project` 使用规范化绝对目录。安装目录是通用方法，项目目录保存业务资料。

```sh
python3 <skill-dir>/scripts/team.py --project <project-root> init --name 'Demo' --goal 'Build a reading list' --language en
python3 <skill-dir>/scripts/team.py --project <project-root> init --name 'Demo' --goal 'Build a reading list' --language en --apply
python3 <skill-dir>/scripts/team.py --project <project-root> resume
```

初始化生成 PROJECT、DECISIONS、七个 Profile / MEMORY、配置、授权空模板与状态；合并项目 AGENTS 和忽略规则。它不创建真实聊天或派发模型任务。

## 新 checkout 与备份

默认 Git 忽略本地 PROJECT_STATE、授权、任务和事务；Git clone 仅有共享资料，不能恢复上一次执行。需要完整恢复时，备份整个原项目目录，包含被忽略的 coordination 文件、任务引用的交付/源码及 memory-history；恢复到原规范路径后运行 resume，先核对真实 worker 和外部动作。部分文件丢失时保留现场，不手工将 revision 清零。

如果新 checkout 不需要接续旧执行，且本地没有任何任务产物、非空授权或未完成事务，可以建立独立本地运行状态：

```sh
python3 <skill-dir>/scripts/team.py --project <project-root> bootstrap-local --new-runtime
python3 <skill-dir>/scripts/team.py --project <project-root> bootstrap-local --new-runtime --apply
```

第一条只读预览。此入口保留共享资料及 project_id，创建新的 runtime_id、该运行标识下从 1 开始的审查版本和空授权。它不恢复旧任务或先前版本历史，也不把可见的旧记忆历史登记成新运行的审查记录。有孤立任务或已有授权时必须恢复完整备份，不能用此命令覆盖。

## 日常工作

简单问答和单人小改按角色加载，已有来源可用 `--compact context-pack --role gm --known-context KEY` 检查变化。查询任务仍用 resume，扫描期间复用已验证的项目标识。支持单目录 `.team` 与原布局，取消记录可导航至替代任务。 新项目使用 `init --layout dot-team` 可选择单目录，已有项目自动识别。

```text
$team-gm 为当前项目调研“阅读状态筛选”功能，先让 PM 定义 feature，
确认交付后再安排后续工作。项目知识和进度都写入当前项目文件。
```

GM 按规模选择直接执行或委派。PM 做功能研究与定义；Operation 提供品牌与内容，UX/UI 设计界面与复查体验，CTO 写计划并复核，Senior SWE 实现与自测，QA 独立验证。旧项目按需补岗，见[扩展角色](extending-roles.md)。纯研究任务不强制经过全部角色。

GM 先创建任务并 start，记录 dispatch-begin 后调用宿主原生工具；有 `fork_turns` 时必须设为 none，不复制父聊天历史。派发成功后记录真实句柄并等待。工具不可用时报告未执行，不拿保存文件冒充派发。

新岗位可以直接使用 `$team-workflow 以 UI/UX 身份检查移动端表单`。前台恢复分别使用 `resume --role ux-ui`、`resume --role senior-swe` 或 `resume --role qa`。视觉任务可选用[本地 Taste 资料](../SOURCES.md#taste)。

## 给任务补充信息

直接对当前 GM 说：

```text
补充到 T001：目标用户主要用手机；第一版需要按日期筛选。
参考资料在 research/mobile-users.md。
新增验收：没有结果时提供清空筛选按钮。
```

也可以说“把下面这些补充到当前任务”。GM 能唯一确定任务时直接记录，有多个候选时确认任务 ID。补充原文按顺序落盘，换聊天后仍可读取。执行中的任务会保留检查点，用新输入接续；旧输入不能通过新要求的验收。已完成任务则建立关联跟进任务，保留原验收。只保存信息不代表开始新业务执行。详见 [任务补充规则](../skills/team-workflow/references/task-updates.md)。

v0.3.5 兼容现有 v0.2.x／v0.3.x schema 2 项目及配置指定的旧 CONTEXT.md，不用重新初始化。

## 换新聊天恢复

```text
$team-gm 从当前项目文件恢复工作。
先运行 resume，说明项目目标、已确认决定、未结任务及下一步。
不要依赖旧聊天；未知派发先核对，已有结果先验收，不盲目重跑。
```

worker 定期保存自包含的 CHECKPOINT.md；新执行装载最近一个有材料的 run 的检查点及结果，其他旧运行保留索引。GM 接受结果后，另审候选知识再更新配置指定的 MEMORY / CONTEXT 或 DECISIONS。未落盘的临时思考不能从文件恢复。

一个项目同一时刻只保留一个当前 GM 调度。锁只串行化 CLI 写入，不会替你识别两个用户聊天是否都在担任 GM。

## 直接与角色对话、记忆整理与归档

```text
$team-cto 这个聊天由 CTO 直接与我沟通，从本项目文件恢复角色资料。
```

```sh
python3 <skill-dir>/scripts/team.py --project <project-root> --compact resume --role cto
python3 <skill-dir>/scripts/team.py --project <project-root> task-show --task T001
python3 <skill-dir>/scripts/team.py --project <project-root> memory-review --role cto
```

角色职责放 Profile，任务进度放任务文件。长期记忆只留跨任务有效知识、来源及适用范围；发现矛盾或任务关闭时审查，通过受管提案和 memory-apply 更新。该操作自动留存旧记忆；memory-review 只报告大小和来源，不自动判断语义。

任务关闭、没有活跃运行并完成知识筛选后，由共享状态维护者归档：

```sh
python3 <skill-dir>/scripts/team.py --project <project-root> task-archive --task T001 --expected-revision N --note '已验收关闭' --memory-review '无可复用知识；证据保留在任务中'
python3 <skill-dir>/scripts/team.py --project <project-root> --compact resume --include-archived --all-tasks
python3 <skill-dir>/scripts/team.py --project <project-root> task-unarchive --task T001 --expected-revision N --note '恢复检索'
```

`N` 使用实际状态 revision。归档保留原路径与业务状态，反归档也不重新开工。详见 [记忆生命周期](../skills/team-workflow/references/memory-lifecycle.md)。

## 能力边界

用户取消或替换范围时，GM 可执行 `task-cancel --task T001 --expected-revision N --note '取消原因'`；有 active_run 时先核对真实 worker 已停止/未启动，并提供 `--stopped-evidence`。替代任务应先创建，再通过 `--superseded-by T002` 建立关系。原结果保留，已取消任务不能被当作完成的依赖；相关下游任务需要重新规划。取消后可按上述流程归档。

- `.codex/config.toml` 中的记忆关闭设置需要宿主信任并加载。原生委派可能继承父设置，不能只凭目标目录判断实际设置。
- 项目内路径、身份、版本与证据检查是文件协议保护，不是 OS 沙箱。严格访问隔离需另设受限环境。
- 对外发布、通知、支付等不是 CLI 功能。结果未知时必须核对真实系统，不能保证外部副作用恰好一次。
- 同一结果的记忆提案一次批量审查应用。剩余旧提案需基于当前上下文重新核对；不提供强制覆盖。
