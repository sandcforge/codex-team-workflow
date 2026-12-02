# Codex Team Workflow

**v0.3.0：角色属性、项目共识、长期记忆与任务工作集分层；支持直接与角色对话、可追溯记忆整理和任务归档。**

Layered project context, reviewed role memory, task archives, and recoverable file-based collaboration for Codex.

| 角色 | 职责 | Skill |
| --- | --- | --- |
| GM | 项目目标、优先级、协调、状态与上下文验收 | [team-gm](skills/team-gm/SKILL.md) |
| Operation | 市场与用户资料、内容、渠道、页面呈现 | [team-operation](skills/team-operation/SKILL.md) |
| PM | 功能调研、方案对比、feature 定义与验收标准 | [team-pm](skills/team-pm/SKILL.md) |
| CTO | 技术方案、实现、Git、测试与技术交付 | [team-cto](skills/team-cto/SKILL.md) |

[team-workflow](skills/team-workflow/SKILL.md) 提供公共协议与本地 CLI。五个目录一起安装，版本保持一致。无需维护四个固定聊天，也无需额外模型 API 服务；模型执行使用目标 Codex 环境的原生 subagent 工具。

```text
用户 → GM 读取项目文件 → 生成任务输入 → 全新角色 subagent
                    ↑                      ↓
          验收后更新上下文 ← 交付文件、证据与候选知识
```

可以在新聊天中恢复 GM：项目目标、决定、角色知识、任务与检查点不依赖旧聊天历史。对启动结果未知的运行先核对，已保存交付先验收，不自动重跑外部操作。

可以直接说“补充到 T001：……”或“补充到当前任务”。GM 保存原文、资料和新增验收条件；执行中的旧输入需先协调后接续，避免遗漏补充。v0.3.0 兼容已有 v0.2.x schema 2 项目和旧 CONTEXT.md，不要求迁移已有任务。

用户也可以直接指定 CTO／PM 等角色；`resume --role cto` 只恢复该角色资料和任务。共享状态仍由唯一维护者更新，角色切换不伪装成旧 subagent 迁移。

| 层 | 保存内容 |
| --- | --- |
| 角色 Skill | 跨项目复用的方法 |
| PROFILE.md | 项目职责与决策边界 |
| PROJECT.md / DECISIONS.md | 统一维护的项目共识 |
| MEMORY.md（兼容 CONTEXT.md） | 经核实的跨任务知识；替换前留存历史 |
| 任务目录 | CURRENT_STATE 为状态源，TASK.md 为导航，INPUT / CHECKPOINT / RESULT 保存执行资料 |

已关闭任务可原位归档，退出默认恢复列表，保留证据路径和依赖。记忆去重、过时处理由维护者审查；不会按年龄自动删除。

- [接入与使用](docs/getting-started.md)
- [运行命令与数据契约](skills/team-workflow/references/config-and-state.md)
- [扩展角色](docs/extending-roles.md)
- [分层记忆与归档机制](skills/team-workflow/references/memory-lifecycle.md)
- [v0.3 方案与实现范围](docs/PLAN.zh-CN.md)
- [验证记录及限制](docs/VALIDATION.md)
- [设计来源](SOURCES.md)

本地 CLI 支持初始化预览、任务输入生成、执行状态记录、带版本检查的验收和上下文更新，以及中断文件事务恢复。需要 Python 3.9+、macOS/Linux；只使用标准库。

```sh
python3 scripts/validate_bundle.py
python3 -m unittest discover -s tests -v
```

项目模板包含独立的 `.codex/config.toml` 记忆关闭设置；宿主是否实际加载须核实。输入路径保护和全新 subagent 上下文不等于 OS 文件权限隔离。公共仓库仅含通用源码、模板及虚构示例，不接入既有业务项目。
