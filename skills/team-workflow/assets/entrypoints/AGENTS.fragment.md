## File-based team workflow

本项目通过同版本 team-workflow 与角色 Skill 工作。入口为 coordination/TEAM_CONFIG.json。GM 用 resume 读取项目上下文和未结任务，不依赖旧聊天或固定成员会话。

GM 在用户授权的本项目任务内按需使用 PM、Operation、CTO subagent，显式使用全新上下文并传入本任务 INPUT 路径。保留用户模型设置，不导入其他项目资料，不让 worker 递归委派。

GM 通过 CLI 维护共享状态和已验收上下文；worker 只写分配的交付及源码路径，阶段完成保存检查点，提交 RESULT 后回报。不要同时运行多个负责共享状态的 GM。

用户要求 plan first 时仅交付计划。授权依据用户指令，角色名不授予对外操作许可。真实自动记忆设置与文件权限由宿主核对；项目文件不能替代运行环境隔离。
