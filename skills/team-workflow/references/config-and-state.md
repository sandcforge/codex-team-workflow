# 数据与 CLI 契约

包版本 `0.3.5`，项目 schema 为 `2`。`scripts/team.py` 使用 Python 3.9+ 标准库与 POSIX flock；当前支持 macOS/Linux。不存在模型 API、后台守护进程或自动对外操作。

## 单目录布局

`.team/TEAM_CONFIG.json` 存在时，下表和示例中的 `coordination/` 与 `team/` 对应 `.team/`，角色文件在 `.team/roles/<role>/`。新项目使用 `init --layout dot-team` 可选择此布局。旧布局仍兼容。命令统一使用项目根目录，交付路径以当次 INPUT 为准。任务源码写入范围不得包含 `.team/`。

单目录模式的 `.team/tasks/<id>/CURRENT_STATE.json` 是唯一执行状态。CLI 在同一事务中维护供 Git 审阅的 `TASK.md`，只记录目标、条件、变更、执行摘要和历史。提交前复核自由文本。原始快照、授权、回执、锁、运行状态和记忆审查历史保留在本地。只有共享 `TASK.md` 的目录允许在新工作区保留，`task-show` 可查阅，`resume` 不调度此类任务，原任务号不可复用。

## 唯一来源

| 位置 | 用途／写入者 |
| --- | --- |
| `coordination/TEAM_CONFIG.json` | 项目标识、角色路径、规则、运行模式；GM |
| `team/PROJECT.md`、`team/DECISIONS.md` | 项目目标、已确认决定；GM |
| `team/<role>/PROFILE.md` | 项目职责、决策边界；变更职责时维护 |
| 配置 `context` 指向的 `MEMORY.md`／旧 `CONTEXT.md` | 已验收的跨任务知识；GM 审查完整替换 |
| 角色记忆同目录 `memory-history/rev-.../` | 每次替换前的原文及 REVIEW.json；CLI 留存，不默认加载 |
| `coordination/PROJECT_STATE.json` | 本地 runtime_id、审查 revision 与已合并提案标识；CLI；旧状态可无 runtime_id |
| `coordination/TEAM_AUTHORIZATION.json` | 用户授权来源及范围；初始为空，记录本身不扩大权限 |
| `coordination/tasks/<id>/BRIEF.md` | 初始目标和验收说明；GM 初始化 |
| `coordination/tasks/<id>/TASK.md` | CLI 从状态生成的阅读导航；不手改，不作为冻结输入 |
| `coordination/tasks/<id>/CURRENT_STATE.json` | 唯一任务状态、revision、依赖与运行句柄；GM 经 CLI 更新 |
| `coordination/tasks/<id>/updates/U0001.json` 等 | 用户补充原文、时间、资料与新增验收；GM 经 CLI 追加并固定哈希 |
| `runs/<run>/INPUT.json`、`INPUT.md` | 完整冻结快照及简明阅读入口；CLI 生成，不手改；旧版 INPUT.md 仍兼容 |
| `runs/<run>/CHECKPOINT.md`、交付文件 | worker 的检查点、结果与证据 |
| `runs/<run>/RESULT.json` | 经 submit 记录的候选结果；不可覆盖 |
| `coordination/tasks/<id>/submissions/<run>.json` | CLI 固定的提交摘要，位于 worker 交付范围之外 |

不再要求 TEAM_REGISTRY 或固定角色聊天。任务列表从唯一任务状态扫描得到，无需同步第二份进度索引。旧项目 schema 不自动升级。

配置字段以分发模板为准，未知字段拒绝。个人 `TEAM_CONFIG.user.json` 只允许 `preferences.conversation_language` 和 `report_detail`；权限和身份不允许覆盖。角色集合可扩展，`skill: null` 使用公共流程和项目 Profile。新项目默认启用 gm、operation、pm、cto、ux-ui、senior-swe、qa。CTO、Senior SWE 和 QA 的上下文包含 development 规则，CTO 还包含 release 规则。需要其他规则时由 GM 显式传递相关输入。模型和推理强度写在角色 Profile，按[原生派发规则](codex-adapter.md)使用。

所有业务路径相对项目根目录，拒绝绝对路径、`..`、符号链接越界及受管路径的符号链接。等价的 ./、重复斜杠和中间点段统一规范化后比较范围，包括自定义角色资料和规则路径。CLI 的 `--project` 使用规范化绝对根目录。project_id、runtime_id（新运行）、task_id、run_id 和输入版本绑定结果，不能把项目 A 的结果写入项目 B。

## 命令

下列 `team.py` 均指本 Skill 的 `scripts/team.py`；每条命令都必须带 `--project <绝对路径>`。

```text
init --name NAME --goal GOAL --language zh-CN [--keep-host-config] [--apply]
bootstrap-local --new-runtime [--apply]
inspect
resume [--role cto] [--task ID] [--all-tasks] [--include-archived]
task-show --task ID
task-cancel --task ID --expected-revision N --note REASON
            [--stopped-evidence EVIDENCE] [--superseded-by NEW_TASK]
memory-review --role cto
task-archive --task ID --expected-revision N --note REASON --memory-review TRIAGE
task-unarchive --task ID --expected-revision N --note REASON
context-pack --role pm [--compact --known-context KEY]
input-show --task F001 --run RUN
input-show --task F001 --run RUN --file relative/file.md
           [--outline | --section "Exact heading" | --start-line N --end-line M]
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

所有命令可加 `--compact`（在子命令前后均可）；模型可见回执优先用此模式，省略时保持旧版完整 JSON 接口。精简 resume 默认只列未结任务，保留输入过期警告、run 状态、版本和证据入口；`--task ID` 也能查看已结任务。`context-pack --compact` 返回来源 hash 索引。精简输出不改变落盘内容或校验。

全量 resume 逐任务返回 `task_errors`，其余健康任务仍可读取；不能把错误项当成无任务。定向 resume 不扫描其他任务，但会读取实际依赖。bootstrap-local 仅用于没有本地状态、任务产物、非空授权或事务的新 checkout；它创建独立运行标识和空授权，不恢复旧历史。完整恢复及宿主配置接入见 bootstrap.md。

`input-show` 无 file 时给完整任务验收、用户补充原文与来源索引；有 file 时从冻结快照输出未转义的文本，可选择 ATX 标题章节（包含子节）或一基行号。重复标题须改用行号；缺失/越界来源报错，不静默截断。它是历史快照阅读器，不能替代开工前的 `check-run`。现有 run 无需迁移；INPUT.json 仍保留全部来源，INPUT.md 不再重复全文。

示例 revision 只是首次标准顺序；始终使用实际返回值。多个验收、输入、写入路径和提案用重复参数。`task-create` 只接受已存在的依赖任务；启动前依赖必须 completed。任务源码范围不可包含 team、coordination、AGENTS、.codex 或 .git。临时交付目录自动分配，无需手动加入 write-path。

任务补充不改写原 INPUT 或原始目标。start 装载全部 updates 及其文本输入，将新增条件加入本次 acceptance；完整 resume 展示补充原文，精简模式保留补充记录路径和 hash。已有执行的补充集合过期时不能 dispatch-begin、check-run 或 accept；attach 仍可记录迟到的真实派发回执，submit 仍可保留旧产物。按 [任务补充](task-updates.md) 协调停止、保留证据和后续执行。v0.2.0 schema 2 项目可继续使用，不迁移配置或历史。

## 提交格式

从 `assets/result-template.json` 生成草稿，身份与版本必须逐项取自 INPUT.json。`outcome` 为 completed 或 blocked；summary 写实际结果。evidence 至少包含一个实际文件，每项为 `{"path":"项目相对路径","description":"用途"}`；submit 固定其 SHA-256。

memory_proposals 可为空；每项含 target、content、sources。target 仅可为本角色配置的长期记忆路径或 DECISIONS，sources 引用本结果 evidence 的路径。GM 先检查验收，再 accept；另行审查提案后 memory-apply。同一结果需要采用的提案应一次传多个 --proposal 批量审核应用；首次应用提升上下文 revision，余下旧提案需新任务重新核对后提出，不提供 force 重放。角色长期记忆完整替换，决定追加。角色记忆替换时自动保存 PREVIOUS.md 与 REVIEW.json，记录原文、前后 hash 和审查理由；不会自动永久删除历史。提案不能自行写入权限或扩大范围。

## 写入与恢复保证

GM 命令用非阻塞项目文件锁串行写入，检查 expected revision。冲突返回错误，重读后再判断。worker 的 submit 仅写本次结果，不更新共享任务状态。CLI 不能验证调用者是不是 GM，角色写入职责是工作流约定，不是权限沙箱。

文件先写临时文件并 fsync，再原子替换。多文件变更先持久化事务记录；中断后下一次受管操作完成已保存事务。若目标有事务外的新改动，停止恢复并保留记录，不覆盖它。这个保证针对遵守协议的本地进程，不抵御恶意并发修改或操作系统故障的全部情况。

每次输入保存文件哈希和生成时的上下文 revision。实际依赖的来源变化、结果身份/输入版本不符或证据被改动都会拒绝验收；有权修改的源码输入允许在任务过程中变化。全局 revision 是审查日志和 memory-apply 的写入 CAS：调用者传入当前 revision，并重新核验冻结来源 hash；无关角色记忆的变更不会使本任务过期。角色记忆或共享决定本身变动仍会阻止旧提案覆盖。

resume 只恢复文件事务并给出下一步，不执行业务任务。没有 RESULT 的未知派发先核对 worker；已有 RESULT 必须先审查。CHECKPOINT 需要 worker 在阶段完成时及时保存，未写入的思考无法从文件恢复。

已有结果若质量不合格、输入过期或证据发生变化，GM 核对 worker 已停止后可用 `reject-result` 记录理由并关闭旧执行。旧结果保留，新执行加载旧交付与核对记录；对外动作仍需先核对，不因拒绝文档而重复执行。

worker 的直接文件编辑范围与 CLI 内部元数据操作不同：check-run / submit 可管理锁、事务和提交回执，但不得以此为由手工修改共享状态。

## 0.3 分层恢复与归档

`resume --role ROLE` 载入该角色的配置、Profile、长期记忆与适用规则，只列本角色任务（GM 列全项目）；不授予状态维护权。`task-show` 从 CURRENT_STATE 实时生成导航，旧任务没有 TASK.md 仍可用；新建或后续受管任务状态写入会生成 TASK.md。该视图不进入 INPUT，避免状态更新使自身快照失效。

新 run 自动装载最近一个有已保存恢复材料的旧 run 的 CHECKPOINT／RESULT，所有旧运行仍保留在 previous_runs 索引；早期证据显式用 --input 选入。全部用户补充与验收仍完整加载；旧 INPUT 不重写。

`task-archive` 只接受 completed／cancelled 且 active_run 为空的任务，并要求记忆筛选结论。archive 字段记录可逆可见性，业务 status 不变；task-unarchive 不重开任务。默认 resume 跳过归档（完整输出也如此），--include-archived 纳入检索，--all-tasks 让精简输出显示已关闭任务；--task ID 隐含包含该归档任务。依赖和证据路径保持不变。

`task-cancel` 对未关闭任务记录原因并转为 cancelled；存在 active_run 时必须先核对真实执行已停止/未启动，并提供 --stopped-evidence，CLI 不会替你停止 worker。旧 INPUT、CHECKPOINT、RESULT 和回执保留，不能再验收该 run。可选 --superseded-by 必须指向已存在且未取消的任务，且替代任务不得直接或间接依赖被取消任务。下游依赖不自动改写，start 会拒绝已取消依赖，resume 提示 resolve_cancelled_dependency。完成任务不允许再取消。

`memory-review` 是只读大小与来源索引检查，6000 字符为软整理提示，不是正确性判断或自动淘汰阈值。语义整理见 memory-lifecycle.md；memory-apply 仍要求已验收结果、当前 revision 与有效输入，禁止旧记忆覆盖新决定。

保持 schema 2，支持 0.2.0／0.2.1／0.2.2／0.3.0 项目。新模板使用 MEMORY.md；旧项目仍按 context 字段读取 CONTEXT.md。更新公共 Skill 不重命名已有文件、不改项目配置、不批量归档任务。
