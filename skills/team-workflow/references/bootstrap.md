# 项目初始化与冷启动

## 新项目

先核对用户指定的项目和目录，仅在该项目内操作。CLI 需要 Python 3.9+ 和 POSIX 文件锁（macOS/Linux）。从当前 Skill 目录定位 `scripts/team.py`，不要假定 shell 已配置别名。

```sh
python3 <skill-dir>/scripts/team.py --project <项目绝对路径> init --name '<项目名>' --goal '<目标>' --language zh-CN
python3 <skill-dir>/scripts/team.py --project <项目绝对路径> init --name '<项目名>' --goal '<目标>' --language zh-CN --apply
```

第一次是只读预览，不创建目录；用户已授权初始化时继续 apply。存在冲突会停止，不覆盖用户定制。相同参数重复初始化保留 project_id、上下文和任务。旧 schema 不自动迁移。

生成四个角色 Profile 与 MEMORY、PROJECT.md、DECISIONS.md、项目配置、授权空模板和项目状态；增量合并 AGENTS 与忽略规则。初始化不会创建聊天、登记常驻角色会话或调用外部服务。

模板的 `.codex/config.toml` 关闭此工作流的 Codex 自动记忆使用与生成。若该文件已存在，初始化拒绝覆盖，应核对其差异后增量配置。目标宿主必须实际信任并加载项目配置；文件存在本身不证明设置已生效。参见 [会话适配](codex-adapter.md)。

## 新 GM 从文件恢复

```sh
python3 <skill-dir>/scripts/team.py --project <项目绝对路径> --compact resume
```

精简结果含项目标识、上下文版本与文件 hash 索引、未结任务及建议动作；`--task ID` 可查看指定任务，`--all-tasks` 显示已结任务。按任务读取适用规则、授权、当前决定与角色上下文；不因索引精简而漏读必要约束。未变且仍在上下文中的文件不再全文读取。省略 `--compact` 可获得兼容旧脚本的完整 JSON。它可以完成已落盘事务的恢复，但不会重跑 worker 或对外操作。读取任务文件及证据后继续工作，不需要旧聊天全文。

每项目保持一个当前 GM 负责共享状态；CLI 的锁保护单次写入，不替代运行器对多个 GM 的协调。另一个 GM 已在操作时先交接，不同时调度相同任务。

## 新 worker

从派发参数核对任务和执行编号，先调用 `check-run`，再调用 `input-show --task ID --run RUN` 读取身份、完整验收条件、用户补充及冻结来源索引。读取适用项目规则、授权、本角色 Profile、配置指定的长期记忆、当前有效决定及本次必要资料；用 `input-show --file PATH --outline` 查看标题，按 `--section HEADING` 或行号读取。需要全文时只读该来源一次；不要先 cat 整包再重复拆包。角色字段必须是本次分配的角色，不因通用 Skill 可见就加载所有角色业务上下文。

INPUT 含版本与文件摘要；若原资料已变化，停止依赖旧输入的工作并回报 GM。允许读取本任务相关的当前项目资料；每次新增关键输入应交 GM 纳入后续任务。没有完整任务配置时仍可按用户要求提供普通草稿，不假称已经运行团队流程。

## 用户直接与角色对话

角色可以成为当前聊天的工作角色，知识由文件恢复，不需要把某个旧 subagent 提升或复制整段聊天。使用 `--compact resume --role cto`（或 pm／operation 等已启用角色）获取该角色资料和未结任务；指定 `--task ID` 可查看已关闭或已归档任务。GM 视图继续包含全项目任务。

Profile 定职责，长期记忆定跨任务知识，当前进度以任务状态／最新运行证据为准。旧角色记忆若与已确认决定或实际交付冲突，核对来源后用有效资料继续，记下待整理项；不因记忆文件名叫 CONTEXT 就将其当作最新状态。

无明确业务任务时仅恢复必要角色资料，不自动启动历史未结任务。直接对话不改变共享状态唯一写入者；受管执行继续遵守 INPUT／版本检查和真实执行回执。详见 [记忆生命周期](memory-lifecycle.md)。
