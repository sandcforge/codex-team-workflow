## File-based team workflow

本项目通过同版本 team-workflow 与角色 Skill 工作。入口为 coordination/TEAM_CONFIG.json。GM 用 `--compact resume` 读取项目索引和未结任务，不依赖旧聊天或固定成员会话。

GM 在用户授权的本项目任务内按需使用 已启用的角色 subagent，显式使用全新上下文并传入本任务 INPUT 路径。按当前任务的用户指令与目标角色 Profile 选择派发模型和推理强度，未配置的项目沿用宿主默认值，不导入其他项目资料，不让 worker 递归委派。

GM 通过 CLI 维护共享状态和已验收上下文；worker 只写分配的交付及源码路径，阶段完成保存检查点，提交 RESULT 后回报。不要同时运行多个负责共享状态的 GM。

用户要求 plan first 时仅交付计划。授权依据用户指令，角色名不授予对外操作许可。真实自动记忆设置与文件权限由宿主核对；项目文件不能替代运行环境隔离。

简单登记、职责微调与状态查询由 GM 直接处理，除用户明确要求，不单独派发就绪确认。worker 先 check-run，再用 input-show 读取合同与来源索引，按需取冻结文件/章节；不整包输出 INPUT.json 或重复读取未变资料。GM 按验收矩阵核对关键证据，不默认复做技术复核；必须的测试与独立验收要求不减。

角色可按用户要求直接在当前聊天工作；普通问答和单人小改用 `--compact context-pack --role ROLE` 或复用已读资料，任务状态用 `resume --role ROLE` 核实，受管共享状态仍由唯一维护者更新。Profile 保存职责，配置指定的 MEMORY.md／旧 CONTEXT.md 保存跨任务知识；任务进度使用 CURRENT_STATE、TASK.md 导航及 run 内 CHECKPOINT／RESULT。不要把动态日志放入 AGENTS.md。

结果与长期记忆分别审查；memory-apply 替换记忆前保留历史。已关闭任务经知识筛选后可 task-archive 原位归档，证据路径不变；归档不等于删除，也不改变业务验收状态。
