"""Integration regressions for task dependencies, checkout recovery and cancellation."""
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "skills/team-workflow/scripts/team.py"
spec = importlib.util.spec_from_file_location("team_regressions", SCRIPT)
team = importlib.util.module_from_spec(spec)
spec.loader.exec_module(team)


class RegressionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="team-v031-")
        self.root = Path(self.tmp.name).resolve()
        self.a = team.Project(self.root / "project-a")
        self.b = team.Project(self.root / "project-b")
        self.a.init("Fictional A", "Verify project workflows", "en", True)

    def tearDown(self):
        self.tmp.cleanup()

    def cli(self, project, *args, ok=True):
        result = subprocess.run([sys.executable, str(SCRIPT), "--project", str(project.root), *args],
                                text=True, capture_output=True)
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        return json.loads(result.stdout) if ok else result.stderr

    def start(self, task, role="pm", **kwargs):
        self.a.create(task, role, "Produce a fictional deliverable", ["File evidence"], **kwargs)
        return self.a.start(task, 1)

    def submit(self, started, target=None):
        run = started["run"]
        pack = team.read_json(self.a.path(run["directory"] + "/INPUT.json"))
        evidence = run["directory"] + "/evidence.txt"
        self.a.path(evidence).write_text("Synthetic fixture evidence; no business worker was dispatched.")
        result = {k: pack[k] for k in ("project_id", "task_id", "run_id", "task_revision", "context_revision")}
        result.update(outcome="completed", summary="Fixture complete", evidence=[{"path": evidence}], memory_proposals=[])
        if target:
            result["memory_proposals"] = [{"target": target, "content": "# Reviewed fixture knowledge",
                                          "sources": [evidence]}]
        draft = run["directory"] + "/result-draft.json"
        self.a.path(draft).write_text(team.encoded(result))
        self.a.submit(pack["task_id"], pack["run_id"], draft)
        return pack

    def test_independent_roles_accept_and_apply_memory_with_current_cas(self):
        pm, cto = self.start("PM"), self.start("CTO", "cto")
        for started, target in [(pm, "team/pm/MEMORY.md"), (cto, "team/cto/MEMORY.md")]:
            self.submit(started, target)
        self.a.accept("PM", pm["run"]["run_id"], 2, "Checked fixture")
        self.a.apply_memory("PM", pm["run"]["run_id"], [0], 1, "Reviewed PM knowledge")
        self.assertEqual(self.a.check_run("CTO", cto["run"]["run_id"])["status"], "valid")
        self.a.accept("CTO", cto["run"]["run_id"], 2, "Checked unchanged CTO sources")
        with self.assertRaisesRegex(team.TeamError, "revision conflict"):
            self.a.apply_memory("CTO", cto["run"]["run_id"], [0], 1, "Stale CAS")
        self.a.apply_memory("CTO", cto["run"]["run_id"], [0], 2, "Reviewed CTO knowledge")
        self.assertEqual(self.a.meta()["context_revision"], 3)

    def test_relevant_memory_and_shared_decisions_still_invalidate_runs(self):
        first, same_role, other_role = self.start("P1"), self.start("P2"), self.start("C1", "cto")
        self.submit(first, "team/pm/MEMORY.md")
        self.a.accept("P1", first["run"]["run_id"], 2, "Checked")
        self.a.apply_memory("P1", first["run"]["run_id"], [0], 1, "Checked")
        with self.assertRaisesRegex(team.TeamError, "Input changed"):
            self.a.check_run("P2", same_role["run"]["run_id"])
        self.a.path("team/DECISIONS.md").write_text("A new shared constraint")
        with self.assertRaisesRegex(team.TeamError, "Input changed"):
            self.a.check_run("C1", other_role["run"]["run_id"])

    def test_shared_paths_reject_aliases_in_config_and_write_scope(self):
        self.a.path("knowledge").mkdir()
        self.a.path("knowledge/pm.md").write_text("Shared memory")
        self.a.path("knowledge/rules.md").write_text("Shared rules")
        config = self.a.config()
        config["roles"]["pm"]["context"] = "./knowledge//pm.md"
        config["rules"]["project"].append("knowledge/./rules.md")
        self.a.path(team.CONFIG).write_text(team.encoded(config))
        for rel in ("knowledge", "./knowledge", "knowledge//pm.md", "knowledge/./pm.md", "./knowledge/rules.md"):
            with self.subTest(path=rel), self.assertRaisesRegex(team.TeamError, "configured shared"):
                self.a.create("BAD", "pm", "Scope", ["Check"], write_paths=[rel])
        self.a.path("src").mkdir()
        self.a.path("src/main.py").write_text("before")
        started = self.start("GOOD", "cto", inputs=["./src//main.py"], write_paths=["./src/"])
        self.a.path("src/main.py").write_text("after")
        self.assertEqual(started["task"]["inputs"], ["src/main.py"])
        self.assertEqual(self.a.check_run("GOOD", started["run"]["run_id"])["status"], "valid")
        self.assertIn("before", self.a.input_show("GOOD", started["run"]["run_id"], "src/./main.py"))

    def test_correction_survives_missing_old_source_and_invalidates_old_run(self):
        self.a.path("reference.md").write_text("Old reference")
        started = self.start("T1", inputs=["reference.md"])
        self.a.path("reference.md").unlink()
        added = self.cli(self.a, "task-update", "--task", "T1", "--expected-revision", "2",
                         "--message", "Old reference was removed.\nCancel this definition and prepare its replacement.")
        self.assertIn("input_warning", added)
        self.assertEqual(added["next_action"], "reconcile_task_update")
        recovered = self.a.resume(selected_task="T1")["tasks"][0]
        self.assertIn("\nCancel", recovered["updates"][0]["message"])
        with self.assertRaisesRegex(team.TeamError, "new information"):
            self.a.check_run("T1", started["run"]["run_id"])

    def test_identical_host_config_is_adopted_and_custom_config_requires_explicit_preservation(self):
        self.b.path(".codex").mkdir(parents=True)
        original = (team.CORE / "assets/project-template/.codex/config.toml").read_bytes()
        self.b.path(".codex/config.toml").write_bytes(original)
        self.b.init("Fictional B", "Host config fixture", "en", True)
        self.assertEqual(self.b.path(".codex/config.toml").read_bytes(), original)
        # A separate, empty checkout uses the same fictional project after resetting the fixture.
        shutil.rmtree(self.b.root)
        self.b.path(".codex").mkdir(parents=True)
        custom = original + b'\n[fixture]\nkeep = "custom"\n'
        self.b.path(".codex/config.toml").write_bytes(custom)
        self.cli(self.b, "init", "--name", "Fictional B", "--goal", "Host config fixture",
                 "--language", "en", "--apply", ok=False)
        preview = self.cli(self.b, "init", "--name", "Fictional B", "--goal", "Host config fixture",
                           "--language", "en", "--keep-host-config")
        self.assertEqual(preview["preserved"], [".codex/config.toml"])
        self.assertFalse(self.b.path(team.CONFIG).exists())
        self.cli(self.b, "init", "--name", "Fictional B", "--goal", "Host config fixture",
                 "--language", "en", "--keep-host-config", "--apply")
        self.assertEqual(self.b.path(".codex/config.toml").read_bytes(), custom)

    @unittest.skipUnless(shutil.which("git"), "Local Git required for checkout regression")
    def test_real_clone_bootstraps_distinct_runtime_without_changing_shared_files(self):
        def git(*args):
            subprocess.run(["git", *args], check=True, capture_output=True)
        git("init", str(self.a.root))
        git("-C", str(self.a.root), "add", ".")
        git("-C", str(self.a.root), "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
            "commit", "-m", "Fictional fixture")
        git("clone", "--no-hardlinks", str(self.a.root), str(self.b.root))
        before = {str(p.relative_to(self.b.root)): p.read_bytes() for p in self.b.root.rglob("*")
                  if p.is_file() and ".git" not in p.parts}
        self.assertIn("bootstrap-local", self.cli(self.b, "resume", ok=False))
        self.cli(self.b, "bootstrap-local", "--apply", ok=False)
        self.cli(self.b, "bootstrap-local", "--new-runtime")
        self.assertFalse(self.b.path(team.META).exists())
        self.cli(self.b, "bootstrap-local", "--new-runtime", "--apply")
        self.assertEqual(self.b.resume()["tasks"], [])
        self.assertEqual(self.a.config()["project"]["id"], self.b.config()["project"]["id"])
        self.assertNotEqual(self.a.meta()["runtime_id"], self.b.meta()["runtime_id"])
        self.assertEqual(team.read_json(self.b.path("coordination/TEAM_AUTHORIZATION.json"))["grants"], [])
        for rel, data in before.items():
            self.assertEqual(self.b.path(rel).read_bytes(), data)
        self.cli(self.b, "bootstrap-local", "--new-runtime", "--apply", ok=False)

    def test_bootstrap_refuses_orphan_runs_grants_and_existing_state(self):
        with self.assertRaisesRegex(team.TeamError, "already exists"):
            self.a.bootstrap_local(True, True)
        started = self.start("T1")
        meta = self.a.path(team.META).read_bytes()
        self.a.path(team.META).unlink()
        with self.assertRaisesRegex(team.TeamError, "task artifacts"):
            self.a.bootstrap_local(True, True)
        self.assertTrue(self.a.path(started["run"]["directory"] + "/INPUT.json").exists())
        self.assertFalse(self.a.path(team.META).exists())
        shutil.rmtree(self.a.path("coordination/tasks"))
        self.a.path("coordination/TEAM_AUTHORIZATION.json").write_text('{"schema_version":2,"grants":["fixture"]}')
        with self.assertRaisesRegex(team.TeamError, "authorization"):
            self.a.bootstrap_local(True, True)
        self.a.path(team.META).write_bytes(meta)

    def test_runtime_identity_rejects_copied_history_even_at_same_root(self):
        started = self.start("T1")
        meta = self.a.meta()
        meta["runtime_id"] = "different-fixture-runtime"
        self.a.path(team.META).write_text(team.encoded(meta))
        with self.assertRaisesRegex(team.TeamError, "different local runtime"):
            self.a.check_run("T1", started["run"]["run_id"])

    def test_bootstrap_transaction_recovers_state_and_empty_authorization(self):
        self.a.path(team.META).unlink()
        self.a.path("coordination/TEAM_AUTHORIZATION.json").unlink()
        atomic = team.atomic
        def crash(path, content):
            atomic(path, content)
            if path.name == "PROJECT_STATE.json":
                raise RuntimeError("Fixture crash before authorization file")
        with patch.object(team, "atomic", side_effect=crash), self.assertRaises(RuntimeError):
            self.a.bootstrap_local(True, True)
        recovered = team.Project(self.a.root).resume()
        self.assertEqual(recovered["tasks"], [])
        self.assertEqual(team.read_json(self.a.path("coordination/TEAM_AUTHORIZATION.json"))["grants"], [])
        self.assertFalse(self.a.path(team.JOURNAL).exists())

    def test_result_cannot_reference_itself_through_path_alias(self):
        started = self.start("SELF")
        run = started["run"]
        pack = team.read_json(self.a.path(run["directory"] + "/INPUT.json"))
        result = {k: pack[k] for k in ("project_id", "task_id", "run_id", "task_revision", "context_revision")}
        draft = run["directory"] + "/custom-draft.json"
        result.update(outcome="completed", summary="Invalid evidence", evidence=[{"path": draft}])
        self.a.path(draft).write_text(team.encoded(result))
        with self.assertRaisesRegex(team.TeamError, "own evidence"):
            self.a.submit("SELF", run["run_id"], run["directory"] + "/./custom-draft.json")

    def test_legacy_runtime_without_epoch_remains_readable(self):
        meta = self.a.meta()
        del meta["runtime_id"]
        self.a.path(team.META).write_text(team.encoded(meta))
        started = self.start("T1")
        self.assertIsNone(team.read_json(self.a.path(started["run"]["directory"] + "/INPUT.json"))["runtime_id"])
        self.assertEqual(self.a.check_run("T1", started["run"]["run_id"])["status"], "valid")

    def test_resume_targets_healthy_task_and_reports_unrelated_corruption(self):
        self.start("HEALTHY")
        self.a.path("coordination/tasks/BAD").mkdir()
        self.a.path("coordination/tasks/BAD/CURRENT_STATE.json").write_text("{")
        selected = self.cli(self.a, "resume", "--task", "HEALTHY", "--compact")
        self.assertEqual([t["task_id"] for t in selected["tasks"]], ["HEALTHY"])
        listing = self.cli(self.a, "resume", "--compact")
        self.assertEqual([t["task_id"] for t in listing["tasks"]], ["HEALTHY"])
        self.assertEqual(listing["task_errors"][0]["task_id"], "BAD")
        self.cli(self.a, "resume", "--task", "BAD", ok=False)

    def test_cancel_planned_task_blocks_dependencies_and_can_archive(self):
        self.a.create("OLD", "pm", "Obsolete", ["Old acceptance"])
        self.a.create("DEPENDENT", "cto", "Depends on old", ["Wait"], dependencies=["OLD"])
        self.a.create("NEW", "pm", "Replacement", ["New acceptance"])
        cancelled = self.cli(self.a, "task-cancel", "--task", "OLD", "--expected-revision", "1",
                             "--note", "User cancelled obsolete scope", "--superseded-by", "NEW")
        self.assertEqual(cancelled["cancellation"]["superseded_by"], "NEW")
        self.assertEqual(cancelled["status"], "cancelled")
        with self.assertRaisesRegex(team.TeamError, "Dependency cancelled"):
            self.a.start("DEPENDENT", 1)
        listing = self.cli(self.a, "resume", "--task", "DEPENDENT", "--compact")
        self.assertEqual(listing["tasks"][0]["next_action"], "resolve_cancelled_dependency")
        self.a.archive_task("OLD", cancelled["revision"], "Closed", "No reusable knowledge")
        self.a.start("NEW", 1)

    def test_cancel_active_run_requires_stop_evidence_and_preserves_submitted_result(self):
        started = self.start("T1")
        self.submit(started)
        run = started["run"]
        before = self.a.path(run["directory"] + "/RESULT.json").read_bytes()
        with self.assertRaisesRegex(team.TeamError, "stopped-evidence"):
            self.a.cancel_task("T1", 2, "Cancelled by fixture user")
        with self.assertRaisesRegex(team.TeamError, "revision conflict"):
            self.a.cancel_task("T1", 1, "Cancel", "Fixture worker was never dispatched")
        self.a.cancel_task("T1", 2, "Cancelled by fixture user", "Fixture worker was never dispatched")
        self.assertEqual(self.a.path(run["directory"] + "/RESULT.json").read_bytes(), before)
        stored_run = self.a.task("T1")["runs"][0]
        self.assertEqual(stored_run["dispatch"], "stopped")
        self.assertEqual(stored_run["reconciliation"], "Fixture worker was never dispatched")
        with self.assertRaises(team.TeamError):
            self.a.accept("T1", run["run_id"], 3, "Must not accept a cancelled result")
        with self.assertRaises(team.TeamError):
            self.a.start("T1", 3)

    def test_cancel_rejects_replacement_depending_transitively_on_old_task(self):
        self.a.create("OLD", "pm", "Old", ["Check"])
        self.a.create("MIDDLE", "pm", "Middle", ["Check"], dependencies=["OLD"])
        self.a.create("NEW", "pm", "New", ["Check"], dependencies=["MIDDLE"])
        with self.assertRaisesRegex(team.TeamError, "Replacement depends"):
            self.a.cancel_task("OLD", 1, "Replace", superseded_by="NEW")
        self.assertEqual(self.a.task("OLD")["status"], "planned")

    def test_cancellation_transaction_recovers_without_losing_reason(self):
        self.a.create("T1", "pm", "Cancel fixture", ["Check"])
        atomic = team.atomic
        def crash(path, content):
            atomic(path, content)
            if path.name == "CURRENT_STATE.json":
                raise RuntimeError("Fixture crash after durable state")
        with patch.object(team, "atomic", side_effect=crash), self.assertRaises(RuntimeError):
            self.a.cancel_task("T1", 1, "Fixture cancelled")
        recovered = team.Project(self.a.root).resume(selected_task="T1")["tasks"][0]
        self.assertEqual(recovered["status"], "cancelled")
        self.assertEqual(recovered["cancellation"]["note"], "Fixture cancelled")
        self.assertFalse(self.a.path(team.JOURNAL).exists())


if __name__ == "__main__":
    unittest.main()
