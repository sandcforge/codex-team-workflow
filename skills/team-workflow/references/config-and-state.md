# 配置与状态契约 v1

包版本为 `0.1.0`。本阶段提供契约与模板，尚无运行时 schema 校验器或安全写入 CLI。仓库的 `scripts/validate_bundle.py` 只检查分发包，不验证任意项目的运行状态。

## 路径和版本

项目配置位于 `coordination/TEAM_CONFIG.json`。配置中的 Profile、规则、记录位置及仓库路径相对项目根目录，拒绝绝对路径和 `..`；解析符号链接后也必须留在目标根目录内。引用文件先核对存在；任务路径必须位于配置的 `records.task_root` 中。

`schema_version: 1` 表示本契约，`template_version` 记录生成模板版本，`workflow_version` 标记所需包版本。当前只写入完全匹配 `0.1.0` 的项目；遇到不兼容版本保持只读并报告差异，不能自行迁移。

## 文件与字段

| 文件 | 必需字段／规则 |
| --- | --- |
| `TEAM_CONFIG.json` | `schema_version`、`template_version`、`workflow_version`、`project`、`preferences`、`roles`、`rules`、`records` |
| `TEAM_REGISTRY.json` | `schema_version`、`sessions`；初始空列表 |
| `TEAM_AUTHORIZATION.json` | `schema_version`、`grants`；初始空列表 |
| `TASK_INDEX.json` | `schema_version`、`tasks`；每项包含 `task_id`、`owner_role`、`state_path`，不复制动态进度 |
| `CURRENT_STATE.json` | 见 `assets/task-template.json`；任务的唯一进度来源 |

`project` 包含 `name`、`goal`、`repository`、`task_prefix`、`output_language`。空名称／目标／输出语言表示初始化尚未完成；可依据用户本次明确指示补齐，不能自行发明业务目标。`preferences` 仅有 `conversation_language` 和 `report_detail`（`concise`／`normal`／`detailed`）。

`roles` 是以角色 ID 为键的对象，不是固定四项枚举。ID 使用小写字母开头的小写字母、数字或连字符。每个角色有 `enabled`、`profile`、`skill`、`methods`。`skill` 可为 `null`，此时直接用通用流程和项目 Profile；方法 ID 必须指向包中已存在的 `references/methods/<id>.md`。项目自定义方法可写在该角色 Profile，不假装包中已有此方法。

`rules` 分为 `project`、`development`、`release` 三个路径列表；只读与任务相关部分。`records` 指定 `registry`、`authorization`、`task_index` 和 `task_root`，角色不另外发明状态目录。

可选 `coordination/TEAM_CONFIG.user.json` 只允许 `preferences` 及其上述两个键。配置按包默认模板 → 项目配置 → 白名单个人偏好合并；对象按字段合并，列表整体替换。未知字段、个人偏好中的权限／身份字段均报错并停止采用该覆盖，不静默忽略。权限和状态不参与配置合并。

注册项包含 `role_id`、`runtime`、`chat_id`、`project_reference`、`verified_at`。同一角色可有多个聊天，但派单必须指定并核实目标，不能自动选第一项。仅存必要标识，不保存登录凭据。

授权项包含 `grant_id`、`source`、`subject_role`、`action`、`scope`、`constraints`、`status`（`active`／`revoked`），可带 `expires_at`。来源必须是可核实的用户指令；文件记录不扩大该指令范围。当前对话中已有的明确授权有效，不能仅因尚未登记便要求用户重复批准。授权缺失、撤销或来源无法核实时不执行依赖它的动作。

## 任务记录

从 `assets/task-template.json` 创建任务时填写非空 ID、角色、目标、范围和至少一条可观察验收条件；模板中的空值仅用于生成。任务 ID 与索引一致且在项目内唯一。负责人必须是已启用角色，依赖引用已存在任务且不得成环。

- `revision` 从 1 开始，每次有效变更加 1；`updated_at` 使用 UTC ISO 8601。
- `workflow` 包含 `track`（`quick`／`standard`／`plan-first`）和 `kind`（如 `product`、`content`、`engineering`、`review`），类别为开放标签。
- `acceptance` 每项包含 `id`、`criterion`、`result`（`not_checked`／`pass`／`fail`／`not_applicable`）、`evidence_refs`；不适用说明原因。
- `deliverables` 记录项目相对路径及用途；`evidence` 记录证据 ID、实际检查、结果、来源、时间，以及 `mode`（`self_check`／`peer_review`／`independent_review`／`simulation`）。独立性依据执行者事实判断。
- `reports` 每项包含 `message_id`、`task_revision`、`target_role`、`target_chat_id`、`payload_path`、`status`（`pending`／`sent`／`unknown`／`cancelled`）、`receipt`；正文先落盘，再尝试发送。
- `history` 保存本次版本、时间、变更摘要和相关证据；不把聊天全文复制为状态。

状态通常为 `planned → in_progress → ready_for_review → completed`，另有 `blocked`、`cancelled`；简单任务可直接从执行到完成。`blocked` 记录外部依赖及恢复条件；`cancelled` 记录原因。因新范围重开已完成任务需在历史中写清变化。

GM 可初始化并交接任务；随后只有该任务负责人写状态，GM 只更新自己的主任务和索引。PM、GM 或其他检查者将结论写入自己的任务，由执行者处理修复。所有者、ID、依赖或验收范围的变化是明确交接／范围变更，不能在普通进度更新中偷偷修改。

## 当前写入限制与后续实现

本阶段手工／Agent 写入只支持单个写入者：编辑前重读 revision，发现变化立即重读并协调，不覆盖对方结果；无法确认串行条件时交付变更建议。这样不提供并发原子性保证。文件锁、预期版本比较及原子替换由后续 `team.py` 阶段实现，当前不要调用不存在的命令。

任务完成不自动证明已发布；依据实际任务分别记录实现、测试、提交、推送、部署与回读，或内容草稿、审核、发布、可见性与效果。
