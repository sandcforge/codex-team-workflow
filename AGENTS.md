# Repository guidance

This repository contains reusable Skills and templates for new projects. Keep project identities, grants, credentials and real task histories out of the package and examples.

- Initial roles are `gm`, `operation`, `pm` and `cto`. Role IDs are extensible; `operation` is the canonical ID for 运营 / operations.
- GM owns project goals, priorities and resource tradeoffs. PM focuses on feature research and feature definition, including behavior and acceptance criteria. Operation owns market/user research, content, channels and presentation. CTO owns technical implementation and evidence.
- Shared protocol lives in `skills/team-workflow`; role entry Skills reference it. Install the five Skill directories together at the same version. Project Profiles are generated assets owned by the adopting project.
- Current scope is guidance and templates. Do not describe future `team.py` commands, concurrency control or real messaging as implemented.
- Keep `docs/PLAN.zh-CN.md`, README and version metadata aligned with actual scope. Dependencies on upstream projects are conceptual references, not dynamically loaded instructions.
- Run `python3 scripts/validate_bundle.py` after changing package files. For Skill edits, also use the host skill-creator validator when available.
- Behavior evaluations must distinguish static checks, simulated outcomes and real tool usage. Do not create chats, delegate or send messages merely to test a template.
