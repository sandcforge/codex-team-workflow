import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/team-workflow/scripts/team.py"
spec = importlib.util.spec_from_file_location("team", SCRIPT)
team = importlib.util.module_from_spec(spec)
spec.loader.exec_module(team)


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="team-v02-test-")
        self.base = Path(self.tmp.name).resolve()
        self.a = team.Project(self.base / "project-a")
        self.b = team.Project(self.base / "project-b")
        self.a.init("Aster", "ALPHA_ONLY: reading list filters", "zh-CN", True)
        self.b.init("Birch", "BETA_ONLY: appointment reminders", "en", True)

    def tearDown(self):
        self.tmp.cleanup()

    def start(self, project=None, task="T1", **kwargs):
        project = project or self.a
        project.create(task, "pm", "Define a feature", ["Concrete behavior and edge cases"], **kwargs)
        return project.start(task, 1)

    def draft(self, project, started, proposal=False):
        run = started["run"]
        pack = json.loads(project.path(run["directory"] + "/INPUT.json").read_text())
        evidence = run["directory"] + "/feature.md"
        project.path(evidence).write_text("# Feature\nOnly filter the local list; do not change source records.\n")
        result = {k: pack[k] for k in ("project_id", "task_id", "run_id", "task_revision", "context_revision")}
        result.update(outcome="completed", summary="Feature defined with explicit boundaries",
                      evidence=[{"path": evidence, "description": "Feature brief"}], memory_proposals=[])
        if proposal:
            result["memory_proposals"] = [{"target": "team/pm/MEMORY.md", "content": "# PM\nFiltering never mutates records.",
                                            "sources": [evidence]}]
        rel = run["directory"] + "/result-draft.json"
        project.path(rel).write_text(team.encoded(result))
        return rel

    def test_two_projects_never_mix_input(self):
        for project, own, other in [(self.a, "ALPHA_ONLY", "BETA_ONLY"), (self.b, "BETA_ONLY", "ALPHA_ONLY")]:
            started = self.start(project)
            text = project.path(started["run"]["directory"] + "/INPUT.json").read_text()
            self.assertIn(own, text)
            self.assertNotIn(other, text)
            self.assertEqual(project.resume()["tasks"][0]["task_id"], "T1")
        self.assertNotEqual(self.a.config()["project"]["id"], self.b.config()["project"]["id"])

    def test_cross_project_result_rejected_even_same_task_id(self):
        a, b = self.start(self.a), self.start(self.b)
        draft = self.draft(self.a, a)
        rel = b["run"]["directory"] + "/foreign.json"
        self.b.path(rel).write_bytes(self.a.path(draft).read_bytes())
        with self.assertRaisesRegex(team.TeamError, "identity/version"):
            self.b.submit("T1", b["run"]["run_id"], rel)

    def test_unknown_dispatch_never_restarts(self):
        started = self.start()
        run = started["run"]["run_id"]
        self.a.dispatch("T1", run, "begin", 2)
        fresh = team.Project(self.a.root)
        self.assertEqual(fresh.resume()["tasks"][0]["next_action"], "reconcile_worker_do_not_restart")
        with self.assertRaises(team.TeamError):
            fresh.start("T1", 3)
        with self.assertRaises(team.TeamError):
            fresh.dispatch("T1", run, "begin", 3)

    def test_result_survives_missing_parent_ack(self):
        started = self.start()
        run = started["run"]["run_id"]
        self.a.submit("T1", run, self.draft(self.a, started))
        fresh = team.Project(self.a.root)
        self.assertEqual(fresh.resume()["tasks"][0]["next_action"], "review_existing_result")
        with self.assertRaisesRegex(team.TeamError, "existing result"):
            fresh.reconcile("T1", run, 2, "No worker active")
        fresh.accept("T1", run, 2, "Checked feature against acceptance")
        self.assertEqual(fresh.resume()["tasks"][0]["status"], "completed")
        with self.assertRaises(team.TeamError):
            fresh.start("T1", 3)

    def test_stopped_worker_resume_includes_checkpoint(self):
        started = self.start()
        run = started["run"]["run_id"]
        self.a.dispatch("T1", run, "begin", 2)
        checkpoint = started["run"]["directory"] + "/CHECKPOINT.md"
        self.a.path(checkpoint).write_text("Completed research; remaining: define empty state. CHECKPOINT_ONLY")
        self.a.reconcile("T1", run, 3, "Host confirmed worker stopped; no external actions")
        restarted = team.Project(self.a.root).start("T1", 4)
        text = self.a.path(restarted["run"]["directory"] + "/INPUT.json").read_text()
        self.assertIn("CHECKPOINT_ONLY", text)
        self.assertIn("worker stopped", text)

    def test_context_change_rejects_stale_completion(self):
        started = self.start()
        run = started["run"]["run_id"]
        self.a.submit("T1", run, self.draft(self.a, started))
        self.a.path("team/PROJECT.md").write_text("Changed scope")
        with self.assertRaisesRegex(team.TeamError, "Input changed"):
            self.a.accept("T1", run, 2, "Review")
        self.assertEqual(self.a.resume()["tasks"][0]["next_action"], "reconcile_changed_context")

    def test_evidence_mutation_rejected(self):
        started = self.start()
        run = started["run"]["run_id"]
        self.a.submit("T1", run, self.draft(self.a, started))
        self.a.path(started["run"]["directory"] + "/feature.md").write_text("Changed after submission")
        with self.assertRaisesRegex(team.TeamError, "Evidence changed"):
            self.a.accept("T1", run, 2, "Review")

    def test_memory_review_and_stale_updates(self):
        first = self.start(task="T1")
        second = self.start(task="T2")
        for started in (first, second):
            task = started["task"]["task_id"]
            run = started["run"]["run_id"]
            self.a.submit(task, run, self.draft(self.a, started, True))
            self.a.accept(task, run, 2, "Verified source evidence")
        before = self.a.path("team/pm/MEMORY.md").read_text()
        self.assertNotIn("never mutates", before)
        self.a.apply_memory("T1", first["run"]["run_id"], [0], 1, "Accept scoped product rule")
        after = self.a.path("team/pm/MEMORY.md").read_text()
        self.assertIn("never mutates", after)
        with self.assertRaisesRegex(team.TeamError, "revision conflict"):
            self.a.apply_memory("T2", second["run"]["run_id"], [0], 1, "Old review")
        self.assertEqual(self.a.path("team/pm/MEMORY.md").read_text(), after)
        self.assertNotIn("never mutates", self.b.path("team/pm/MEMORY.md").read_text())

    def test_unaccepted_memory_cannot_apply(self):
        started = self.start()
        run = started["run"]["run_id"]
        self.a.submit("T1", run, self.draft(self.a, started, True))
        with self.assertRaisesRegex(team.TeamError, "Accept result"):
            self.a.apply_memory("T1", run, [0], 1, "Premature")

    def test_transaction_recovers_partial_write_without_replay(self):
        real_atomic = team.atomic
        writes = {"team/pm/MEMORY.md": "Reviewed A\n", "team/DECISIONS.md": "Reviewed B\n"}
        def crash(path, text):
            real_atomic(path, text)
            if path.name == "MEMORY.md":
                raise RuntimeError("Simulated crash after first durable write")
        with self.assertRaises(RuntimeError):
            with self.a.locked(), patch.object(team, "atomic", side_effect=crash):
                self.a.transaction(writes)
        self.assertTrue(self.a.path(team.JOURNAL).exists())
        team.Project(self.a.root).resume()
        self.assertEqual(self.a.path("team/DECISIONS.md").read_text(), "Reviewed B\n")
        self.assertFalse(self.a.path(team.JOURNAL).exists())

    def test_recovery_preserves_conflicting_manual_edit(self):
        real_atomic = team.atomic
        def crash(path, text):
            real_atomic(path, text)
            if path.name == "MEMORY.md":
                raise RuntimeError("Crash")
        with self.assertRaises(RuntimeError):
            with self.a.locked(), patch.object(team, "atomic", side_effect=crash):
                self.a.transaction({"team/pm/MEMORY.md": "A", "team/DECISIONS.md": "B"})
        self.a.path("team/DECISIONS.md").write_text("New user decision")
        with self.assertRaisesRegex(team.TeamError, "conflicts"):
            self.a.resume()
        self.assertEqual(self.a.path("team/DECISIONS.md").read_text(), "New user decision")

    def test_dry_run_and_idempotent_init(self):
        project = team.Project(self.base / "empty")
        project.init("Empty", "Goal", "en")
        self.assertFalse(project.root.exists())
        old = self.a.config()["project"]["id"]
        self.a.path("team/pm/MEMORY.md").write_text("Keep custom knowledge")
        self.a.init("Aster", "ALPHA_ONLY: reading list filters", "zh-CN", True)
        self.assertEqual(self.a.config()["project"]["id"], old)
        self.assertEqual(self.a.path("team/pm/MEMORY.md").read_text(), "Keep custom knowledge")

    def test_init_recovers_saved_transaction(self):
        project = team.Project(self.base / "half-created")
        real_atomic = team.atomic
        def crash(path, text):
            real_atomic(path, text)
            if path.name == "TEAM_CONFIG.json":
                raise RuntimeError("Crash during initialization")
        with patch.object(team, "atomic", side_effect=crash), self.assertRaises(RuntimeError):
            project.init("New", "Recover setup", "en", True)
        result = project.init("New", "Recover setup", "en", True)
        self.assertEqual(result["status"], "already_initialized")
        self.assertEqual(project.resume()["tasks"], [])

    def test_existing_file_prevents_partial_initialization(self):
        project = team.Project(self.base / "collision")
        profile = project.root / "team/pm/PROFILE.md"
        profile.parent.mkdir(parents=True)
        profile.write_text("User profile")
        with self.assertRaises(team.TeamError):
            project.init("Name", "Goal", "en", True)
        self.assertFalse(project.path(team.CONFIG).exists())
        self.assertEqual(profile.read_text(), "User profile")

    def test_paths_and_symlinks_rejected(self):
        for rel in ("../project-b/team/PROJECT.md", str(self.b.root / "team/PROJECT.md")):
            with self.assertRaises(team.TeamError):
                self.a.create("T1", "pm", "Task", ["Criterion"], inputs=[rel])
        (self.a.root / "foreign.md").symlink_to(self.b.root / "team/PROJECT.md")
        with self.assertRaises(team.TeamError):
            self.a.create("T1", "pm", "Task", ["Criterion"], inputs=["foreign.md"])

    def test_personal_preferences_cannot_override_authority(self):
        self.a.path("coordination/TEAM_CONFIG.user.json").write_text('{"preferences":{"permissions":"all"}}')
        with self.assertRaisesRegex(team.TeamError, "permissions"):
            self.a.resume()

    def test_default_roles_have_separate_snapshots_and_task_views(self):
        roles = self.a.config()["roles"]
        self.assertEqual(set(roles), {"gm", "operation", "pm", "cto", "ux-ui", "senior-swe", "qa"})
        self.assertTrue(all(r["enabled"] for r in roles.values()))
        files = {r[field] for r in roles.values() for field in ("profile", "context")}
        self.assertEqual(len(files), 2 * len(roles))
        for role in ("ux-ui", "senior-swe", "qa"):
            self.a.create(role, role, "Review fixture", ["Provide evidence"])
            run = self.a.start(role, 1)["run"]
            pack = team.read_json(self.a.path(run["directory"] + "/INPUT.json"))
            self.assertEqual(pack["role"], role)
            self.assertEqual(Path(pack["skill"]), team.CORE / "SKILL.md")
            self.assertIn(role, roles[role]["methods"])
            self.assertEqual(files.intersection(f["path"] for f in pack["files"]),
                             {roles[role]["profile"], roles[role]["context"]})
            with self.assertRaisesRegex(team.TeamError, "not in this run"):
                self.a.input_show(role, run["run_id"], roles["operation"]["context"])
        for role in ("ux-ui", "senior-swe", "qa"):
            view = team.Project(self.a.root).resume(role)
            self.assertEqual([t["task_id"] for t in view["tasks"]], [role])
        self.assertEqual(len(self.a.resume()["tasks"]), 3)

    def test_engineering_rules_are_scoped_and_frozen(self):
        config = self.a.config()
        for group in ("development", "release"):
            path = group + ".md"
            self.a.path(path).write_text(group)
            config["rules"][group] = [path]
        self.a.path(team.CONFIG).write_text(team.encoded(config))
        for role in config["roles"]:
            paths = {f["path"] for f in self.a.context(role)["files"]}
            self.assertEqual("development.md" in paths, role in ("cto", "senior-swe", "qa"))
            self.assertEqual("release.md" in paths, role == "cto")
        self.a.create("S1", "senior-swe", "Implement", ["Test"], write_paths=["src"])
        run = self.a.start("S1", 1)["run"]
        self.a.path("development.md").write_text("updated rules")
        with self.assertRaisesRegex(team.TeamError, "Input changed"):
            self.a.check_run("S1", run["run_id"])

    def test_existing_four_role_projects_keep_config_and_custom_profile(self):
        c = self.a.config()
        for role in ("ux-ui", "senior-swe", "qa"):
            del c["roles"][role]
        profile = self.a.path(c["roles"]["cto"]["profile"])
        profile.write_text("Custom implementation role")
        for version in ("0.3.2", "0.3.3"):
            c.update(workflow_version=version, template_version=version)
            self.a.path(team.CONFIG).write_text(team.encoded(c))
            project = c["project"]
            result = self.a.init(project["name"], project["goal"], project["output_language"], True)
            self.assertEqual(result["status"], "already_initialized")
            self.assertEqual(self.a.config(), c)
            self.assertEqual(profile.read_text(), "Custom implementation role")
            self.assertEqual(self.a.resume("cto")["tasks"], [])
            with self.assertRaisesRegex(team.TeamError, "not enabled"):
                self.a.resume("qa")

    def test_custom_role_needs_no_runtime_change(self):
        c = self.a.config()
        c["roles"]["editor"] = {
            "enabled": True, "profile": "team/editor/PROFILE.md", "context": "team/editor/CONTEXT.md",
            "skill": None, "methods": ["evidence"],
        }
        for filename in ("PROFILE.md", "CONTEXT.md"):
            path = self.a.path("team/editor/" + filename)
            path.parent.mkdir(exist_ok=True)
            path.write_text("Editorial review")
        self.a.path(team.CONFIG).write_text(team.encoded(c))
        self.a.create("Q1", "editor", "Review feature evidence", ["Report findings"])
        started = self.a.start("Q1", 1)
        pack = json.loads(self.a.path(started["run"]["directory"] + "/INPUT.json").read_text())
        self.assertEqual(pack["role"], "editor")

    def test_concurrent_expected_revision_has_one_winner(self):
        self.a.create("T1", "pm", "Task", ["Criterion"])
        command = [sys.executable, str(SCRIPT), "--project", str(self.a.root), "start", "--task", "T1", "--expected-revision", "1"]
        processes = [subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE) for _ in range(2)]
        for proc in processes:
            proc.communicate(timeout=10)
        self.assertEqual(sorted(p.returncode for p in processes), [0, 1])
        self.assertEqual(len(self.a.task("T1")["runs"]), 1)

    def test_completed_dependency_required(self):
        self.a.create("T1", "pm", "Define", ["Definition"])
        self.a.create("T2", "cto", "Implement", ["Test"], dependencies=["T1"])
        with self.assertRaisesRegex(team.TeamError, "Dependency"):
            self.a.start("T2", 1)

    def test_workers_cannot_be_assigned_shared_state(self):
        for rel in ("team", "coordination/tasks", ".codex", "AGENTS.md", "."):
            with self.assertRaises(team.TeamError):
                self.a.create("T1", "pm", "Task", ["Criterion"], write_paths=[rel])

    def test_modified_task_snapshot_rejected(self):
        started = self.start()
        self.a.path(started["run"]["directory"] + "/INPUT.json").write_text("{}")
        with self.assertRaisesRegex(team.TeamError, "snapshot"):
            self.a.check_run("T1", started["run"]["run_id"])

    def test_large_context_is_not_silently_truncated(self):
        self.a.path("team/pm/MEMORY.md").write_text("x" * (team.MAX_FILE + 1))
        with self.assertRaisesRegex(team.TeamError, "too large"):
            self.start()

    def test_stale_submitted_result_can_be_rejected_and_restarted(self):
        started = self.start()
        run = started["run"]["run_id"]
        self.a.submit("T1", run, self.draft(self.a, started))
        self.a.path("team/PROJECT.md").write_text("Updated project scope")
        self.a.reject_result("T1", run, 2, "Must adapt definition to updated scope", "Host confirms worker completed")
        restarted = self.a.start("T1", 3)
        self.assertTrue(self.a.path(started["run"]["directory"] + "/RESULT.json").exists())
        text = self.a.path(restarted["run"]["directory"] + "/INPUT.json").read_text()
        self.assertIn("Updated project scope", text)
        self.assertIn("Must adapt definition", text)

    def test_submitted_result_and_evidence_cannot_be_rewritten_together(self):
        started = self.start()
        run = started["run"]["run_id"]
        self.a.submit("T1", run, self.draft(self.a, started))
        result_path = self.a.path(started["run"]["directory"] + "/RESULT.json")
        result = json.loads(result_path.read_text())
        evidence = self.a.path(result["evidence"][0]["path"])
        evidence.write_text("Unreviewed replacement")
        result["evidence"][0]["sha256"] = team.hash_file(evidence)
        result_path.write_text(team.encoded(result))
        with self.assertRaisesRegex(team.TeamError, "Submitted result changed"):
            self.a.accept("T1", run, 2, "Review")

    def test_configured_shared_context_cannot_be_worker_output(self):
        config = self.a.config()
        target = self.a.path("knowledge/pm.md")
        target.parent.mkdir()
        target.write_text("Custom shared memory")
        config["roles"]["pm"]["context"] = "knowledge/pm.md"
        self.a.path(team.CONFIG).write_text(team.encoded(config))
        with self.assertRaisesRegex(team.TeamError, "configured shared"):
            self.a.create("T1", "pm", "Task", ["Criterion"], write_paths=["knowledge"])

    def test_oversized_memory_does_not_break_recovery(self):
        self.a.path("team/DECISIONS.md").write_text("x" * 40_000)
        started = self.start()
        draft = self.draft(self.a, started, True)
        data = json.loads(self.a.path(draft).read_text())
        data["memory_proposals"][0].update(target="team/DECISIONS.md", content="y" * 45_000)
        self.a.path(draft).write_text(team.encoded(data))
        run = started["run"]["run_id"]
        self.a.submit("T1", run, draft)
        self.a.accept("T1", run, 2, "Review")
        with self.assertRaisesRegex(team.TeamError, "file limit"):
            self.a.apply_memory("T1", run, [0], 1, "Review")
        self.assertEqual(self.a.meta()["context_revision"], 1)
        self.a.resume()

    def test_result_receipt_recovers_after_submission_crash(self):
        started = self.start()
        draft = self.draft(self.a, started)
        run = started["run"]["run_id"]
        original = team.atomic
        def crash(path, text):
            original(path, text)
            if path.name == "RESULT.json":
                raise RuntimeError("Crash before receipt")
        with patch.object(team, "atomic", side_effect=crash), self.assertRaises(RuntimeError):
            self.a.submit("T1", run, draft)
        recovered = team.Project(self.a.root)
        self.assertEqual(recovered.resume()["tasks"][0]["next_action"], "review_existing_result")
        recovered.submit("T1", run, draft)
        recovered.accept("T1", run, 2, "Reviewed recovered submission")

    def test_shared_path_added_after_task_creation_is_protected_at_start(self):
        self.a.create("T1", "pm", "Task", ["Criterion"], write_paths=["knowledge"])
        c = self.a.config()
        target = self.a.path("knowledge/pm.md")
        target.parent.mkdir()
        target.write_text("Shared context")
        c["roles"]["pm"]["context"] = "knowledge/pm.md"
        self.a.path(team.CONFIG).write_text(team.encoded(c))
        with self.assertRaisesRegex(team.TeamError, "configured shared"):
            self.a.start("T1", 1)

    def test_user_updates_survive_cold_start_and_keep_project_scope(self):
        for project in (self.a, self.b):
            project.create("T1", "pm", "Define filters", ["Keep records unchanged"])
        self.a.path("reference.md").write_text("ALPHA_REFERENCE: keyboard interaction")
        original = "补充：默认显示全部。\n保留原话 https://example.com/reference"
        first = self.a.update_task("T1", 1, original, ["reference.md"], ["Keyboard can reset filters"])
        second = self.a.update_task("T1", 2, "再补充：需要空状态")
        self.assertEqual(first["update"]["update_id"], "U0001")
        self.assertEqual(second["update"]["update_id"], "U0002")
        fresh = team.Project(self.a.root)
        summary = fresh.resume()["tasks"][0]
        self.assertEqual(summary["updates"][0]["message"], original)
        self.assertEqual(summary["updates"][1]["message"], "再补充：需要空状态")
        started = fresh.start("T1", 3)
        pack = json.loads(fresh.path(started["run"]["directory"] + "/INPUT.json").read_text())
        self.assertIn("Keyboard can reset filters", pack["acceptance"])
        text = fresh.path(started["run"]["directory"] + "/INPUT.json").read_text()
        self.assertIn("ALPHA_REFERENCE", text)
        self.assertIn("再补充", text)
        self.assertNotIn("BETA_ONLY", text)
        b = self.b.start("T1", 1)
        other = self.b.path(b["run"]["directory"] + "/INPUT.json").read_text()
        self.assertNotIn("ALPHA_REFERENCE", other)
        self.assertNotIn("example.com/reference", other)

    def test_update_stops_old_dispatch_and_retains_snapshot(self):
        started = self.start()
        run = started["run"]["run_id"]
        snapshot = self.a.path(started["run"]["directory"] + "/INPUT.json").read_bytes()
        self.a.update_task("T1", 2, "Add keyboard behavior")
        with self.assertRaisesRegex(team.TeamError, "new information"):
            self.a.dispatch("T1", run, "begin", 3)
        with self.assertRaisesRegex(team.TeamError, "new information"):
            self.a.check_run("T1", run)
        self.assertEqual(self.a.path(started["run"]["directory"] + "/INPUT.json").read_bytes(), snapshot)
        self.assertEqual(self.a.resume()["tasks"][0]["next_action"], "reconcile_task_update")
        self.a.reconcile("T1", run, 3, "Prepared run was never dispatched")
        restarted = self.a.start("T1", 4)
        self.a.check_run("T1", restarted["run"]["run_id"])

    def test_update_during_unknown_dispatch_allows_recording_real_handle(self):
        started = self.start()
        run = started["run"]["run_id"]
        self.a.dispatch("T1", run, "begin", 2)
        self.a.update_task("T1", 3, "Add keyboard behavior")
        self.a.dispatch("T1", run, "attach", 4, "actual-worker-handle")
        with self.assertRaisesRegex(team.TeamError, "new information"):
            self.a.check_run("T1", run)
        with self.assertRaises(team.TeamError):
            self.a.start("T1", 5)
        summary = self.a.resume()["tasks"][0]
        self.assertEqual(summary["active_run"]["agent_id"], "actual-worker-handle")
        self.assertEqual(summary["next_action"], "reconcile_task_update")

    def test_late_result_is_retained_but_cannot_accept_after_update(self):
        started = self.start()
        run = started["run"]["run_id"]
        self.a.path(started["run"]["directory"] + "/CHECKPOINT.md").write_text("REUSE_RESEARCH; no external actions")
        self.a.update_task("T1", 2, "Support keyboard filtering", acceptance=["Escape resets filter"])
        self.a.submit("T1", run, self.draft(self.a, started))
        with self.assertRaisesRegex(team.TeamError, "new information"):
            self.a.accept("T1", run, 3, "Review old result")
        self.a.reject_result("T1", run, 3, "Needs new keyboard acceptance", "Fixture worker completed; no live worker")
        restarted = team.Project(self.a.root).start("T1", 4)
        text = self.a.path(restarted["run"]["directory"] + "/INPUT.json").read_text()
        self.assertIn("REUSE_RESEARCH", text)
        self.assertIn("Escape resets filter", text)
        self.assertTrue(self.a.path(started["run"]["directory"] + "/RESULT.json").is_file())
        self.a.submit("T1", restarted["run"]["run_id"], self.draft(self.a, restarted))
        self.a.accept("T1", restarted["run"]["run_id"], 5, "Fixture review of updated criteria")
        self.assertEqual(self.a.task("T1")["status"], "completed")

    def test_update_after_saved_result_is_rejected_without_losing_result(self):
        started = self.start()
        run = started["run"]["run_id"]
        self.a.submit("T1", run, self.draft(self.a, started))
        self.a.update_task("T1", 2, "Add another empty state")
        with self.assertRaisesRegex(team.TeamError, "new information"):
            self.a.accept("T1", run, 3, "Old review")
        self.assertIn("result_path", self.a.resume()["tasks"][0])
        self.a.reject_result("T1", run, 3, "Update received", "Fixture worker complete")
        self.a.start("T1", 4)

    def test_update_revision_conflict_and_closed_task_followup(self):
        started = self.start()
        with self.assertRaisesRegex(team.TeamError, "revision conflict"):
            self.a.update_task("T1", 1, "Stale writer")
        self.assertFalse(self.a.path("coordination/tasks/T1/updates").exists())
        run = started["run"]["run_id"]
        self.a.submit("T1", run, self.draft(self.a, started))
        self.a.accept("T1", run, 2, "Accepted original scope")
        with self.assertRaisesRegex(team.TeamError, "follow-up"):
            self.a.update_task("T1", 3, "New request")
        self.a.create("T2", "pm", "Follow up T1", ["Original evidence retained"], dependencies=["T1"])
        self.a.update_task("T2", 1, "New request for T1")
        self.a.start("T2", 2)
        self.assertEqual(self.a.task("T1")["status"], "completed")

    def test_update_transaction_recovers_without_duplicate_entry(self):
        self.a.create("T1", "pm", "Define", ["Acceptance"])
        real_atomic = team.atomic
        def crash(path, text):
            real_atomic(path, text)
            if path.name == "U0001.json":
                raise RuntimeError("Crash after update file but before task state")
        with patch.object(team, "atomic", side_effect=crash), self.assertRaises(RuntimeError):
            self.a.update_task("T1", 1, "Recover this addition")
        fresh = team.Project(self.a.root)
        summary = fresh.resume()["tasks"][0]
        self.assertEqual(summary["revision"], 2)
        self.assertEqual(len(summary["updates"]), 1)
        self.assertEqual(summary["updates"][0]["message"], "Recover this addition")
        with self.assertRaisesRegex(team.TeamError, "revision conflict"):
            fresh.update_task("T1", 1, "Recover this addition")

    def test_update_rejects_unsafe_or_unloadable_input_before_write(self):
        self.a.create("T1", "pm", "Define", ["Acceptance"])
        self.a.path("foreign.md").symlink_to(self.b.root / "team/PROJECT.md")
        self.a.path("binary.dat").write_bytes(b'\xff\xfe')
        for inputs in (["../project-b/team/PROJECT.md"], ["foreign.md"], ["missing.md"], ["binary.dat"]):
            with self.assertRaises(ValueError):
                self.a.update_task("T1", 1, "Information", inputs=inputs)
        with self.assertRaisesRegex(team.TeamError, "too large"):
            self.a.update_task("T1", 1, "x" * team.MAX_FILE)
        self.assertEqual(self.a.task("T1")["revision"], 1)
        self.assertFalse(self.a.path("coordination/tasks/T1/updates").exists())
        with patch.object(team, "MAX_CONTEXT", 1):
            # Record corrections even when the old execution input is no longer loadable.
            added = self.a.update_task("T1", 1, "Information")
            self.assertEqual(added["next_action"], "repair_task_inputs")
            self.assertIn("Context", added["input_warning"])
            with self.assertRaisesRegex(team.TeamError, "[Cc]ontext"):
                self.a.start("T1", added["revision"])

    def test_update_history_tampering_is_detected(self):
        self.a.create("T1", "pm", "Define", ["Acceptance"])
        added = self.a.update_task("T1", 1, "Original words")
        self.a.path(added["update"]["path"]).write_text('{"message":"Changed"}')
        recovered = self.a.resume()
        self.assertEqual(recovered["tasks"], [])
        self.assertIn("changed or removed", recovered["task_errors"][0]["error"])
        with self.assertRaisesRegex(team.TeamError, "changed or removed"):
            self.a.resume(selected_task="T1")
        with self.assertRaisesRegex(team.TeamError, "changed or removed"):
            self.a.start("T1", 2)

    def test_v020_project_and_existing_snapshot_work_with_v021(self):
        config = self.a.config()
        config.update(workflow_version="0.2.0", template_version="0.2.0")
        self.a.path(team.CONFIG).write_text(team.encoded(config))
        started = self.start()
        run = started["run"]["run_id"]
        # v0.2.0 snapshots did not contain the new optional updates member.
        path = self.a.path(started["run"]["directory"] + "/INPUT.json")
        pack = json.loads(path.read_text())
        del pack["updates"]
        path.write_text(team.encoded(pack))
        state = self.a.task("T1")
        state["runs"][0]["input_sha256"] = team.hash_file(path)
        self.a.path(self.a.task_rel("T1")).write_text(team.encoded(state))
        self.a.check_run("T1", run)
        self.a.update_task("T1", 2, "New information on an existing v0.2.0 task")
        with self.assertRaisesRegex(team.TeamError, "new information"):
            self.a.check_run("T1", run)
        self.assertEqual(self.a.config()["workflow_version"], "0.2.0")

    def test_task_update_cli(self):
        self.a.create("T1", "pm", "Define", ["Acceptance"])
        command = [sys.executable, str(SCRIPT), "--project", str(self.a.root), "task-update", "--task", "T1",
                   "--expected-revision", "1", "--message", "补充：保留中文原文", "--acceptance", "默认全部"]
        result = json.loads(subprocess.check_output(command, text=True))
        self.assertEqual(result["revision"], 2)
        self.assertEqual(result["next_action"], "start_with_updates")
        self.assertEqual(self.a.resume()["tasks"][0]["updates"][0]["acceptance"], ["默认全部"])

    def test_added_reference_can_be_evidence_and_is_frozen_at_start(self):
        self.a.create("T1", "pm", "Define", ["Acceptance"])
        self.a.path("reference.md").write_text("Reference included by user")
        self.a.update_task("T1", 1, "Use this reference", inputs=["reference.md"])
        started = self.a.start("T1", 2)
        draft = self.draft(self.a, started)
        result = json.loads(self.a.path(draft).read_text())
        result["evidence"].append({"path": "reference.md", "description": "User reference"})
        self.a.path(draft).write_text(team.encoded(result))
        run = started["run"]["run_id"]
        self.a.submit("T1", run, draft)
        self.a.path("reference.md").write_text("Changed after input was fixed")
        with self.assertRaisesRegex(team.TeamError, "Input changed"):
            self.a.accept("T1", run, 3, "Review")
        self.a.path("reference.md").write_text("Reference included by user")
        self.a.accept("T1", run, 3, "Reviewed both deliverable and reference")

    def test_blocked_task_update_prevents_old_memory_apply(self):
        started = self.start()
        draft = self.draft(self.a, started, True)
        result = json.loads(self.a.path(draft).read_text())
        result["outcome"] = "blocked"
        self.a.path(draft).write_text(team.encoded(result))
        run = started["run"]["run_id"]
        self.a.submit("T1", run, draft)
        self.a.accept("T1", run, 2, "Evidence confirms missing information")
        self.a.update_task("T1", 3, "Here is the missing information")
        with self.assertRaisesRegex(team.TeamError, "new information"):
            self.a.apply_memory("T1", run, [0], 1, "Old proposal review")
        resumed = self.a.start("T1", 4)
        self.assertIn("Here is the missing information", self.a.path(resumed["run"]["directory"] + "/INPUT.md").read_text())


if __name__ == "__main__":
    unittest.main()
