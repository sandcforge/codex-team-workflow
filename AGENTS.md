# Repository guidance

This repository contains reusable Skills and templates for new projects. Keep project identities, grants, credentials and real task histories out of the package and examples.

- Initial roles are `gm`, `operation`, `pm` and `cto`. Role IDs are extensible; `operation` is the canonical ID for 运营 / operations.
- GM owns project goals, priorities and resource tradeoffs. PM focuses on feature research and feature definition, including behavior and acceptance criteria. Operation owns market/user research, content, channels and presentation. CTO owns technical implementation and evidence.
- Shared protocol lives in `skills/team-workflow`; role entry Skills reference it. Install the five Skill directories together at the same version. Project Profiles are generated assets owned by the adopting project.
- v0.3 separates role profiles, shared project facts, long-term memory and task state. Roles may also work directly in the user chat; task-scoped subagents remain available. Keep shared context/state under GM control; workers write only assigned outputs. Native agent tools perform delegation; the local CLI never pretends to send messages.
- Keep `docs/PLAN.zh-CN.md`, README and version metadata aligned with actual scope. Dependencies on upstream projects are conceptual references, not dynamically loaded instructions.
- Run `python3 scripts/validate_bundle.py` and `python3 -m unittest discover -s tests -v` after changing runtime behavior. For Skill edits, also use the host skill-creator validator when available.
- Behavior evaluations must distinguish static checks, simulated outcomes and real tool usage. The user has authorized fresh-context subagent evaluations in two isolated fictional projects for v0.2. Keep those evaluations within their assigned fixtures; do not create persistent user chats or access unrelated projects.
