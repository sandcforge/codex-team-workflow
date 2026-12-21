# 项目初始化与冷启动

## 选择最小恢复范围

非受管的问答、简短计划和单人小改用 `--compact context-pack --role ROLE`，按需读索引中的资料。已加载且无变化时直接复用。同一会话需确认变化时可附加 `--known-context KEY`，KEY 取上次同项目、同角色的 compact resume 或 context-pack 的 context_key。命中仅表示角色资料未变。源码、页面、任务和执行状态仍须按问题查证。上下文丢失后重新加载。

单个任务用 `--compact resume --role ROLE --task ID`。接管、调度、清理和全局状态查询先完整恢复。worker 仍先 check-run。项目有更严格规定时按项目执行。

## 单目录项目

存在 `.team/TEAM_CONFIG.json` 时，CLI 自动在 `.team/` 内工作。已有运行直接 `--compact resume`。全新检出只有共享记录时，可按下文预览、执行 `bootstrap-local --new-runtime`。保留任务目录中的共享 `TASK.md`，新运行不会继承旧任务或授权。可用 `task-show --task ID` 查看已有记录。

新项目可在初始化命令中指定 `init --layout dot-team`，预览与应用使用同一选项。现有旧布局的项目继续按原路径运行。两处同时存在配置时先解决目录冲突，CLI 不会自动合并状态或建第二套目录。

## 新项目

先核对用户指定的项目和目录，仅在该项目内操作。CLI 需要 Python 3.9+ 和 POSIX 文件锁（macOS/Linux）。从当前 Skill 目录定位 `scripts/team.py`，不要假定 shell 已配置别名。

```sh
python3 <skill-dir>/scripts/team.py --project <项目绝对路径> init --name '<项目名>' --goal '<目标>' --language zh-CN
python3 <skill-dir>/scripts/team.py --project <项目绝对路径> init --name '<项目名>' --goal '<目标>' --language zh-CN --apply
```

第一次是只读预览，不创建目录；用户已授权初始化时继续 apply。存在冲突会停止，不覆盖用户定制。相同参数重复初始化保留 project_id、上下文和任务。旧 schema 不自动迁移。

生成七个角色 Profile 与 MEMORY、PROJECT.md、DECISIONS.md、项目配置、授权空模板和项目状态；增量合并 AGENTS 与忽略规则。初始化不会创建聊天、登记常驻角色会话或调用外部服务。

模板的 `.codex/config.toml` 请求关闭此工作流的 Codex 自动记忆使用与生成。已有内容与模板相同则幂等保留；定制内容须先核对/合并，再用 init --keep-host-config 原样保留。目标宿主必须实际信任并加载项目配置；文件存在本身不证明设置已生效。参见 [会话适配](codex-adapter.md)。

## 新 checkout 缺少本地状态

Git 默认忽略 PROJECT_STATE、任务、授权和事务。完整恢复须使用包含这些文件及交付/源码的完整本地备份，并恢复到原规范路径；不得只凭 Git 内容重建旧任务状态。

若明确开始独立本地运行，不接续旧任务，可预览 `bootstrap-local --new-runtime`，核对后加 `--apply`。它保留项目配置和共享知识，创建独立 runtime_id、该运行标识下的初始审查版本和空授权。未保存的历史无法恢复。有遗留任务、非空授权或未完成事务时拒绝重建；已有正常运行状态应使用 resume。此操作不转移旧 worker 的身份，也不授权外部动作。

## 新 GM 从文件恢复

```sh
python3 <skill-dir>/scripts/team.py --project <项目绝对路径> --compact resume
```

精简结果含项目标识、上下文版本与文件 hash 索引、未结任务及建议动作；`--task ID` 可查看指定任务，`--all-tasks` 显示已结任务。按任务读取适用规则、授权、当前决定与角色上下文；不因索引精简而漏读必要约束。未变且仍在上下文中的文件不再全文读取。省略 `--compact` 可获得兼容旧脚本的完整 JSON。它可以完成已落盘事务的恢复，但不会重跑 worker 或对外操作。读取任务文件及证据后继续工作，不需要旧聊天全文。

全量恢复中的 `task_errors` 表示部分任务不可读，不能把未返回的任务当成已完成或不存在；保留异常文件并修复。指定 --task 时只解析目标任务及其依赖，不扫描无关任务。来源 hash 决定运行有效性，其他角色独立记忆的审查版本变化不要求重开本任务。

每项目保持一个当前 GM 负责共享状态；CLI 的锁保护单次写入，不替代运行器对多个 GM 的协调。另一个 GM 已在操作时先交接，不同时调度相同任务。

## 新 worker

从派发参数核对任务和执行编号，先调用 `check-run`，再调用 `input-show --task ID --run RUN` 读取身份、完整验收条件、用户补充及冻结来源索引。读取适用项目规则、授权、本角色 Profile、配置指定的长期记忆、当前有效决定及本次必要资料；用 `input-show --file PATH --outline` 查看标题，按 `--section HEADING` 或行号读取。需要全文时只读该来源一次；不要先 cat 整包再重复拆包。角色字段必须是本次分配的角色，不因通用 Skill 可见就加载所有角色业务上下文。

INPUT 含版本与文件摘要；若原资料已变化，停止依赖旧输入的工作并回报 GM。允许读取本任务相关的当前项目资料；每次新增关键输入应交 GM 纳入后续任务。没有完整任务配置时仍可按用户要求提供普通草稿，不假称已经运行团队流程。

## 用户直接与角色对话

角色可以成为当前聊天的工作角色，知识由文件恢复，不需要把某个旧 subagent 提升或复制整段聊天。使用 `--compact resume --role cto`（或 pm／operation 等已启用角色）获取该角色资料和未结任务；指定 `--task ID` 可查看已关闭或已归档任务。GM 视图继续包含全项目任务。

Profile 定职责，长期记忆定跨任务知识，当前进度以任务状态／最新运行证据为准。旧角色记忆若与已确认决定或实际交付冲突，核对来源后用有效资料继续，记下待整理项；不因记忆文件名叫 CONTEXT 就将其当作最新状态。

无明确业务任务时仅恢复必要角色资料，不自动启动历史未结任务。直接对话不改变共享状态唯一写入者；受管执行继续遵守 INPUT／版本检查和真实执行回执。详见 [记忆生命周期](memory-lifecycle.md)。
