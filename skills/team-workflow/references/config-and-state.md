# v0.2 数据与 CLI 契约

包版本 `0.2.1`，项目 schema 为 `2`。`scripts/team.py` 使用 Python 3.9+ 标准库与 POSIX flock；当前支持 macOS/Linux。不存在模型 API、后台守护进程或自动对外操作。

## 唯一来源

| 位置 | 用途／写入者 |
| --- | --- |
| `coordination/TEAM_CONFIG.json` | 项目标识、角色路径、规则、运行模式；GM |
| `team/PROJECT.md`、`team/DECISIONS.md` | 项目目标、已确认决定；GM |
| `team/<role>/PROFILE.md`、`CONTEXT.md` | 项目职责、已验收的角色知识；GM 协调维护 |
| `coordination/PROJECT_STATE.json` | 上下文 revision 与已合并提案标识；CLI |
| `coordination/TEAM_AUTHORIZATION.json` | 用户授权来源及范围；初始为空，记录本身不扩大权限 |
| `coordination/tasks/<id>/BRIEF.md` | 目标和验收说明；GM 初始化 |
| `coordination/tasks/<id>/CURRENT_STATE.json` | 唯一任务状态、revision、依赖与运行句柄；GM 经 CLI 更新 |
| `coordination/tasks/<id>/updates/U0001.json` 等 | 用户补充原文、时间、资料与新增验收；GM 经 CLI 追加并固定哈希 |
| `runs/<run>/INPUT.json`、`INPUT.md` | 本次输入快照及来源哈希；CLI 生成，不手改 |
| `runs/<run>/CHECKPOINT.md`、交付文件 | worker 的检查点、结果与证据 |
| `runs/<run>/RESULT.json` | 经 submit 记录的候选结果；不可覆盖 |
| `coordination/tasks/<id>/submissions/<run>.json` | CLI 固定的提交摘要，位于 worker 交付范围之外 |

不再要求 TEAM_REGISTRY 或固定角色聊天。任务列表从唯一任务状态扫描得到，无需同步第二份进度索引。旧项目 schema 不自动升级。

配置字段以分发模板为准，未知字段拒绝。个人 `TEAM_CONFIG.user.json` 只允许 `preferences.conversation_language` 和 `report_detail`；权限和身份不允许覆盖。角色集合可扩展，`skill: null` 使用公共流程和项目 Profile。

所有业务路径相对项目根目录，拒绝绝对路径、`..`、符号链接越界及受管路径的符号链接。CLI 的 `--project` 使用规范化绝对根目录。project_id、task_id、run_id 和输入版本绑定结果，不能把项目 A 的结果写入项目 B。

## 命令

下列 `team.py` 均指本 Skill 的 `scripts/team.py`；每条命令都必须带 `--project <绝对路径>`。

```text
init --name NAME --goal GOAL --language zh-CN [--apply]
inspect
resume
context-pack --role pm
task-create --task F001 --role pm --objective TEXT --acceptance TEXT
            [--input relative/file.md] [--write-path src] [--depends-on OTHER]
task-update --task F001 --expected-revision N --message TEXT
            [--input relative/file.md] [--acceptance TEXT]
start --task F001 --expected-revision 1
dispatch-begin --task F001 --run RUN --expected-revision 2
attach --task F001 --run RUN --expected-revision 3 --agent-id ACTUAL_ID
check-run --task F001 --run RUN
submit --task F001 --run RUN --result coordination/tasks/F001/runs/RUN/result-draft.json
accept --task F001 --run RUN --expected-revision 4 --note REVIEW
reconcile --task F001 --run RUN --expected-revision N --note STOPPED_EVIDENCE
reject-result --task F001 --run RUN --expected-revision N --note REASON --stopped-evidence EVIDENCE
memory-apply --task F001 --run RUN --proposal 0 --expected-context-revision 1 --note REVIEW
```

示例 revision 只是首次标准顺序；始终使用实际返回值。多个验收、输入、写入路径和提案用重复参数。`task-create` 只接受已存在的依赖任务；启动前依赖必须 completed。任务源码范围不可包含 team、coordination、AGENTS、.codex 或 .git。临时交付目录自动分配，无需手动加入 write-path。

任务补充不改写原 INPUT 或原始目标。start 装载全部 updates 及其文本输入，将新增条件加入本次 acceptance；resume 展示补充原文。已有执行的补充集合过期时不能 dispatch-begin、check-run 或 accept；attach 仍可记录迟到的真实派发回执，submit 仍可保留旧产物。按 [任务补充](task-updates.md) 协调停止、保留证据和后续执行。v0.2.0 schema 2 项目可继续使用，不迁移配置或历史。

## 提交格式

从 `assets/result-template.json` 生成草稿，身份与版本必须逐项取自 INPUT.json。`outcome` 为 completed 或 blocked；summary 写实际结果。evidence 至少包含一个实际文件，每项为 `{"path":"项目相对路径","description":"用途"}`；submit 固定其 SHA-256。

memory_proposals 可为空；每项含 target、content、sources。target 仅可为本角色 CONTEXT 或 DECISIONS，sources 引用本结果 evidence 的路径。GM 先检查验收，再 accept；另行审查提案后 memory-apply。同一结果需要采用的提案应一次传多个 --proposal 批量审核应用；首次应用提升上下文 revision，余下旧提案需新任务重新核对后提出，不提供 force 重放。角色上下文完整替换，决定追加。提案不能自行写入权限或扩大范围。

## 写入与恢复保证

GM 命令用非阻塞项目文件锁串行写入，检查 expected revision。冲突返回错误，重读后再判断。worker 的 submit 仅写本次结果，不更新共享任务状态。CLI 不能验证调用者是不是 GM，角色写入职责是工作流约定，不是权限沙箱。

文件先写临时文件并 fsync，再原子替换。多文件变更先持久化事务记录；中断后下一次受管操作完成已保存事务。若目标有事务外的新改动，停止恢复并保留记录，不覆盖它。这个保证针对遵守协议的本地进程，不抵御恶意并发修改或操作系统故障的全部情况。

每次输入保存文件哈希和上下文 revision。来源变化、旧版本、结果串项目或证据被改动都会拒绝验收；有权修改的源码输入允许在任务过程中变化。记忆合并需要当前 revision 与输入基线一致，避免旧提案覆盖新决定。

resume 只恢复文件事务并给出下一步，不执行业务任务。没有 RESULT 的未知派发先核对 worker；已有 RESULT 必须先审查。CHECKPOINT 需要 worker 在阶段完成时及时保存，未写入的思考无法从文件恢复。

已有结果若质量不合格、输入过期或证据发生变化，GM 核对 worker 已停止后可用 `reject-result` 记录理由并关闭旧执行。旧结果保留，新执行加载旧交付与核对记录；对外动作仍需先核对，不因拒绝文档而重复执行。

worker 的直接文件编辑范围与 CLI 内部元数据操作不同：check-run / submit 可管理锁、事务和提交回执，但不得以此为由手工修改共享状态。
