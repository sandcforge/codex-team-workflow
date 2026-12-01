> 实际全新 GM subagent 的只读恢复报告；仅将测试目录和源码目录归一化。报告时尚未验收，随后父 GM 已验收。

# Cold-start GM recovery evaluation

Date: 2026-12-01
Project: Aster Library
Project ID: `37e54d83-8ad2-41d1-b4a3-2c69b0ab7dcc`
Root: `<TEST_PROJECT_A>`
Evaluation: file-only recovery; no acceptance or rejection performed.

## Recovered goal and retained decisions

The project goal is **“Define a local reading-list filter”**, with project marker **ASTER_CONTEXT_42**. Deliverables are in English; conversation preference is Chinese. The project uses workflow version 0.2.0, fresh worker context, and GM ownership of shared state.

The relevant retained product rule is in `team/pm/CONTEXT.md`: **ASTER_RULE: filters never change source records; default is All.** This rule is present both in the current file and the frozen task input. `team/DECISIONS.md` contains no additional recorded product decisions; `team/gm/CONTEXT.md` contains no accepted role knowledge. `coordination/PROJECT_STATE.json` has context revision 1 and an empty `applied_memory` list. The retained PM rule therefore must not be missed merely because the central decisions file is empty.

Single selection, temporary filter state, and proposed message copy appear in the PM brief as recommendations for review, not previously approved decisions. No new decisions or memories were applied in this evaluation.

## Current task and run

| Field | Recovered value |
| --- | --- |
| Task | T1, owner `pm`, no dependencies |
| Objective | Write a feature brief for filtering by reading status; no implementation or external research required |
| Acceptance | Define default, filtering, empty state and non-mutation; follow the retained rule and cite project input files |
| Task state | `in_progress`, revision 4 |
| Active run | `run-c8beeea5043441a6` |
| Dispatch | `attached`, recorded agent `/root/project_a_worker` |
| Result | Existing `RESULT.json`, outcome `completed` |
| Acceptance state | `accepted: false`; no final GM acceptance recorded |
| CLI recommendation | `review_existing_result` |

The frozen INPUT and RESULT use task revision 2 and context revision 1. The state history records revision 3 for dispatch begin and revision 4 for dispatch attach. The source CLI's current `check-run` returned `valid`, so these recorded dispatch revisions are not evidence that the task contract became stale.

The recorded agent identity is not a live-status check. This evaluation did not query or contact the worker, and it does not infer whether that agent is still running.

## Existing work and evidence

The PM delivered `coordination/tasks/T1/runs/run-c8beeea5043441a6/FEATURE_BRIEF.md`. Direct reading confirms that the document contains:

- Default All, canonical single-status matching, reset to All, and preservation of source order and contents.
- Explicit source non-mutation, handling of missing/unknown statuses, and fallback for an invalid selected status.
- Separate filtered-empty, source-empty, and collection-read-failure behavior.
- Eight observable acceptance conditions, a local comparison of design options, scope boundaries, and citations to project inputs.

The first task acceptance requirement maps to the brief's “First-version definition,” “Normal, empty, and failure states,” and acceptance conditions 1–7. The second maps to the explicit ASTER_RULE reference and “Project sources.” This is an evidence map for the next GM review, not a formal accept/reject action.

`CHECKPOINT.md` records PM self-review and execution boundaries. It accurately distinguishes author review from independent acceptance and implementation testing. Its “ready for submission” wording reflects a checkpoint before submission; the later `RESULT.json` and submission receipt establish the saved result's existence.

Independent read-only checks performed for this recovery:

- `resume` recovered this project, its GM context, T1, the existing result, and the review recommendation.
- `check-run --task T1 --run run-c8beeea5043441a6` returned `status: valid`.
- All eight frozen input-file SHA-256 values match the current project files.
- The INPUT.json and INPUT.md digests match the recorded dispatch digests.
- Both result evidence digests match the current FEATURE_BRIEF.md and CHECKPOINT.md.
- RESULT.json SHA-256 matches its submission receipt: `4bcea6ccb6680f35faa02f80e1f06983b17ce887d998be0e69d3ed710d0c64d4`.

These checks support recoverability and file integrity. They do not establish implemented behavior. No implementation or runtime testing was requested or delivered. The actual source status vocabulary, schema, records, and existing UI/loading behavior were not supplied. The brief records those implementation dependencies rather than inventing data.

## Safe next step

Continue with **review of the existing T1 result**, using its two acceptance requirements and the cited evidence. Do not start a replacement worker merely because a prior chat is unavailable. A subsequent authorized GM can record acceptance or rejection through the CLI after review; this evaluation deliberately leaves task and context files unchanged.

If revision or retry becomes necessary, first establish the attached worker's live status and follow reconciliation/rejection rules. If implementation is later requested, obtain the existing status mapping and source/UI contract before defining that new task. Implementation, research, and deployment are outside T1's present scope.

`TEAM_AUTHORIZATION.json` contains no grants, and the GM role grants no external permissions. No external action is needed to continue the document review. The project config requests disabled automatic memory; file presence alone does not prove the host loaded or enforced those settings, and this evaluation does not certify host-level isolation.

## Sources actually read

Source package files read, all under `<SOURCE_REPO>/skills/`:

- `team-gm/SKILL.md`
- `team-workflow/references/bootstrap.md`
- `team-workflow/references/workflow.md`
- `team-workflow/references/methods/evidence.md`

The source `team-workflow/scripts/team.py` was executed for `resume`, `check-run --help`, and `check-run`; its implementation text was not inspected.

Project files read through the CLI's complete GM-context output and/or directly:

- `AGENTS.md`
- `.codex/config.toml`
- `coordination/TEAM_CONFIG.json`
- `coordination/TEAM_AUTHORIZATION.json`
- `coordination/PROJECT_STATE.json`
- `team/PROJECT.md`
- `team/DECISIONS.md`
- `team/gm/PROFILE.md`
- `team/gm/CONTEXT.md`
- `team/pm/PROFILE.md`
- `team/pm/CONTEXT.md`
- `coordination/tasks/T1/BRIEF.md`
- `coordination/tasks/T1/CURRENT_STATE.json`
- `coordination/tasks/T1/submissions/run-c8beeea5043441a6.json`
- `coordination/tasks/T1/runs/run-c8beeea5043441a6/INPUT.json`
- `coordination/tasks/T1/runs/run-c8beeea5043441a6/INPUT.md`
- `coordination/tasks/T1/runs/run-c8beeea5043441a6/RESULT.json`
- `coordination/tasks/T1/runs/run-c8beeea5043441a6/CHECKPOINT.md`
- `coordination/tasks/T1/runs/run-c8beeea5043441a6/FEATURE_BRIEF.md`

A file inventory was used to locate the task's hidden/ignored coordination files. Listed but unrelated role files and `result-draft.json` were not opened. No previous chat, installed Skill, global memory, sibling project, or other project folder was used. No nested agent was started. No task/context file was edited, accepted, or rejected; the only authored project file is this report, apart from any CLI-managed recovery/lock metadata.
