# 项目初始化与冷启动

## 新项目

先核对用户指定的项目和目录，仅在该项目内操作。CLI 需要 Python 3.9+ 和 POSIX 文件锁（macOS/Linux）。从当前 Skill 目录定位 `scripts/team.py`，不要假定 shell 已配置别名。

```sh
python3 <skill-dir>/scripts/team.py --project <项目绝对路径> init --name '<项目名>' --goal '<目标>' --language zh-CN
python3 <skill-dir>/scripts/team.py --project <项目绝对路径> init --name '<项目名>' --goal '<目标>' --language zh-CN --apply
```

第一次是只读预览，不创建目录；用户已授权初始化时继续 apply。存在冲突会停止，不覆盖用户定制。相同参数重复初始化保留 project_id、上下文和任务。旧 schema 不自动迁移。

生成四个角色 Profile 与 CONTEXT、PROJECT.md、DECISIONS.md、项目配置、授权空模板和项目状态；增量合并 AGENTS 与忽略规则。初始化不会创建聊天、登记常驻角色会话或调用外部服务。

模板的 `.codex/config.toml` 关闭此工作流的 Codex 自动记忆使用与生成。若该文件已存在，初始化拒绝覆盖，应核对其差异后增量配置。目标宿主必须实际信任并加载项目配置；文件存在本身不证明设置已生效。参见 [会话适配](codex-adapter.md)。

## 新 GM 从文件恢复

```sh
python3 <skill-dir>/scripts/team.py --project <项目绝对路径> resume
```

结果含项目标识、GM 必读上下文、各任务状态、最新结果入口、未完成执行及建议动作。它可以完成已落盘事务的恢复，但不会重跑 worker 或对外操作。读取任务文件及证据后继续工作，不需要旧聊天全文。

每项目保持一个当前 GM 负责共享状态；CLI 的锁保护单次写入，不替代运行器对多个 GM 的协调。另一个 GM 已在操作时先交接，不同时调度相同任务。

## 新 worker

从本次 INPUT.json 读取 project_id、规范化根目录、角色、任务和执行编号。先调用 `check-run`，读取自己的 Profile、CONTEXT、项目概览和本次指定资料。角色字段必须是本次分配的角色，不因通用 Skill 可见就加载所有角色业务上下文。

INPUT 含版本与文件摘要；若原资料已变化，停止依赖旧输入的工作并回报 GM。允许读取本任务相关的当前项目资料；每次新增关键输入应交 GM 纳入后续任务。没有完整任务配置时仍可按用户要求提供普通草稿，不假称已经运行团队流程。
