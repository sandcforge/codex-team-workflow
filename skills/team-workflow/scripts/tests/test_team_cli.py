"""Behavioral regression checks for compact output and frozen-source reading."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "team.py"
spec = importlib.util.spec_from_file_location("team", SCRIPT)
team = importlib.util.module_from_spec(spec)
spec.loader.exec_module(team)


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.root = Path(self.directory.name).resolve()
        self.project = team.Project(self.root)
        self.project.init("Fixture", "Verify workflow", "en", apply=True)
        self.source = "# Guide\n\n## First\nalpha\n### Nested\nkeep\n```text\n## Not a heading\n```\n## Second\nbeta\n"
        (self.root / "guide.md").write_text(self.source)

    def tearDown(self):
        self.directory.cleanup()

    def start(self, task="T1", updates=False):
        t = self.project.create(task, "cto", "Implement a fixture", ["E2E required", "Independent review required"],
                                ["guide.md"], ["src"])
        if updates:
            t = self.project.update_task(task, t["revision"], "Keep computer use acceptance", acceptance=["Use real UI"])
        started = self.project.start(task, t["revision"])
        self.run = started["run"]["run_id"]
        self.run_dir = started["run"]["directory"]
        self.pack = json.loads((self.root / self.run_dir / "INPUT.json").read_text())
        return started

    def submit(self, proposals=None):
        evidence = self.run_dir + "/evidence.txt"
        (self.root / evidence).write_text("Synthetic evidence, not production testing")
        result = {k: self.pack[k] for k in ("project_id", "task_id", "run_id", "task_revision", "context_revision")}
        result.update(outcome="completed", summary="Fixture complete", evidence=[{"path": evidence}],
                      memory_proposals=proposals or [])
        draft = self.run_dir + "/result-draft.json"
        (self.root / draft).write_text(json.dumps(result))
        self.project.submit("T1", self.run, draft)
        return evidence

    def cli(self, *args, ok=True):
        p = subprocess.run([sys.executable, str(SCRIPT), "--project", str(self.root), *args],
                           text=True, capture_output=True)
        self.assertEqual(p.returncode == 0, ok, p.stderr)
        return p

    def test_compact_lifecycle_preserves_revision_and_state(self):
        started = self.start(updates=True)
        small = team.compact_result(started)
        self.assertEqual(small["task"]["revision"], started["task"]["revision"])
        self.assertNotIn("history", small["task"])
        revision = small["task"]["revision"]
        dispatched = self.project.dispatch("T1", self.run, "begin", revision)
        attached = self.project.dispatch("T1", self.run, "attach", dispatched["revision"], "fixture-agent")
        self.assertEqual(self.project.check_run("T1", self.run)["status"], "valid")
        self.submit()
        accepted = self.project.accept("T1", self.run, attached["revision"], "Checked synthetic evidence")
        self.assertEqual(accepted["status"], "completed")
        self.assertEqual(team.compact_result(accepted)["revision"], attached["revision"] + 1)
        compact = json.loads(self.cli("--compact", "resume").stdout)
        self.assertEqual(compact["tasks"], [])
        self.assertEqual(compact["task_counts"], {"completed": 1})
        selected = json.loads(self.cli("resume", "--task", "T1", "--compact").stdout)
        self.assertEqual(selected["tasks"][0]["status"], "completed")
        all_tasks = json.loads(self.cli("resume", "--compact", "--all-tasks").stdout)
        self.assertEqual(len(all_tasks["tasks"]), 1)
        full = json.loads(self.cli("resume").stdout)
        self.assertIn("content", full["context"]["files"][0])
        self.cli("resume", "--compact", "--task", "missing", ok=False)

    def test_summary_keeps_requirements_updates_and_complete_snapshot(self):
        self.start(updates=True)
        before = (self.root / self.run_dir / "INPUT.json").read_bytes()
        view = self.project.input_show("T1", self.run)
        self.assertEqual(view["acceptance"], ["E2E required", "Independent review required", "Use real UI"])
        self.assertEqual(view["user_updates"][0]["message"], "Keep computer use acceptance")
        self.assertTrue(all("content" not in f for f in view["sources"]))
        self.assertEqual(next(f["content"] for f in self.pack["files"] if f["path"] == "guide.md"), self.source)
        markdown = (self.root / self.run_dir / "INPUT.md").read_text()
        self.assertNotIn(self.source, markdown)
        self.assertEqual(before, (self.root / self.run_dir / "INPUT.json").read_bytes())

    def test_selected_source_sections_and_ranges(self):
        self.start()
        section = self.project.input_show("T1", self.run, "guide.md", section="First")
        self.assertIn("alpha", section)
        self.assertIn("### Nested", section)
        self.assertIn("## Not a heading", section)
        self.assertNotIn("beta", section)
        outline = self.project.input_show("T1", self.run, "guide.md", outline=True)
        self.assertNotIn("Not a heading", outline)
        self.assertIn("10: ## Second", outline)
        text = self.cli("input-show", "--task", "T1", "--run", self.run, "--file", "guide.md",
                        "--start-line", "10", "--end-line", "11", "--compact").stdout
        self.assertIn("## Second\nbeta", text)
        self.assertNotIn("alpha", text)
        for kwargs in ({"section": "missing"}, {"start_line": 0}, {"end_line": 999},
                       {"section": "First", "outline": True}):
            with self.assertRaises(team.TeamError):
                self.project.input_show("T1", self.run, "guide.md", **kwargs)
        for path in ("../private", "/etc/passwd", "not-in-snapshot.md"):
            with self.assertRaises(team.TeamError):
                self.project.input_show("T1", self.run, path)

    def test_legacy_markdown_snapshot_still_valid(self):
        self.start()
        old_md = "# Fresh task input\n\n" + team.encoded(self.pack)
        (self.root / self.run_dir / "INPUT.md").write_text(old_md)
        task = self.project.task("T1")
        task["runs"][0]["input_markdown_sha256"] = hashlib.sha256(old_md.encode()).hexdigest()
        (self.root / self.project.task_rel("T1")).write_text(team.encoded(task))
        self.assertEqual(self.project.check_run("T1", self.run)["status"], "valid")
        self.assertEqual(self.project.input_show("T1", self.run)["run_id"], self.run)

    def test_source_change_exposed_and_acceptance_blocked(self):
        started = self.start()
        self.submit()
        (self.root / "guide.md").write_text("Changed")
        compact = team.compact_result(self.project.resume())
        self.assertEqual(compact["tasks"][0]["next_action"], "reconcile_changed_context")
        self.assertIn("Input changed", compact["tasks"][0]["active_run"]["input_warning"])
        # Reading the archived source is intentional; only check-run authorizes continued work.
        self.assertIn("alpha", self.project.input_show("T1", self.run, "guide.md"))
        with self.assertRaises(team.TeamError):
            self.project.check_run("T1", self.run)
        with self.assertRaises(team.TeamError):
            self.project.accept("T1", self.run, started["task"]["revision"], "Should reject")

    def test_new_user_input_and_evidence_tampering_still_block_acceptance(self):
        started = self.start()
        evidence = self.submit()
        (self.root / evidence).write_text("Tampered")
        with self.assertRaises(team.TeamError):
            self.project.accept("T1", self.run, started["task"]["revision"], "Should reject")
        self.project.update_task("T1", started["task"]["revision"], "New requirement")
        with self.assertRaises(team.TeamError):
            self.project.check_run("T1", self.run)
        compact = team.compact_result(self.project.resume())
        self.assertEqual(compact["tasks"][0]["next_action"], "reconcile_task_update")
        self.assertEqual(compact["tasks"][0]["updates"][0]["path"], "coordination/tasks/T1/updates/U0001.json")

    def test_mutable_source_and_snapshot_integrity(self):
        (self.root / "src").mkdir()
        (self.root / "src/main.py").write_text("before")
        self.project.create("T1", "cto", "Edit source", ["Validate"], ["src/main.py"], ["src"])
        started = self.project.start("T1", 1)
        run = started["run"]["run_id"]
        (self.root / "src/main.py").write_text("after")
        self.assertEqual(self.project.check_run("T1", run)["status"], "valid")
        self.assertIn("before", self.project.input_show("T1", run, "src/main.py"))
        p = self.root / started["run"]["directory"] / "INPUT.json"
        p.write_text(p.read_text() + " ")
        with self.assertRaises(team.TeamError):
            self.project.input_show("T1", run)

    def test_new_memory_paths_and_legacy_context_compatibility(self):
        config = self.project.config()
        self.assertTrue(all(r["context"].endswith("/MEMORY.md") for r in config["roles"].values()))
        for r in config["roles"].values():
            old = r["context"]
            r["context"] = old.replace("MEMORY.md", "CONTEXT.md")
            (self.root / old).rename(self.root / r["context"])
        config["workflow_version"] = config["template_version"] = "0.2.0"
        (self.root / team.CONFIG).write_text(team.encoded(config))
        started = self.start()
        self.assertEqual(self.project.check_run("T1", self.run)["status"], "valid")
        self.assertTrue(any(f["path"] == "team/cto/CONTEXT.md" for f in self.pack["files"]))
        self.submit()
        self.project.accept("T1", self.run, started["task"]["revision"], "Legacy fixture verified")
        self.assertEqual(self.project.config()["workflow_version"], "0.2.0")
        self.assertFalse((self.root / "team/cto/MEMORY.md").exists())

    def test_role_resume_does_not_load_other_role_memory_or_tasks(self):
        self.start()
        self.project.create("P1", "pm", "Other task", ["Define behavior"])
        view = json.loads(self.cli("resume", "--role", "cto", "--compact").stdout)
        paths = {f["path"] for f in view["context_sources"]}
        self.assertIn("team/cto/MEMORY.md", paths)
        self.assertNotIn("team/gm/MEMORY.md", paths)
        self.assertNotIn("team/pm/MEMORY.md", paths)
        self.assertEqual([t["task_id"] for t in view["tasks"]], ["T1"])
        self.assertEqual(len(self.project.resume()["tasks"]), 2)
        self.cli("resume", "--role", "cto", "--task", "P1", ok=False)

    def test_task_view_is_derived_and_not_a_frozen_input(self):
        started = self.start(updates=True)
        self.assertFalse(any(f["path"].endswith("/TASK.md") for f in self.pack["files"]))
        path = self.root / "coordination/tasks/T1/TASK.md"
        self.assertIn(self.run_dir + "/CHECKPOINT.md", path.read_text())
        self.assertIn("updates/U0001.json", path.read_text())
        self.assertEqual(path.read_text(), self.cli("task-show", "--task", "T1").stdout)
        self.project.dispatch("T1", self.run, "begin", started["task"]["revision"])
        self.assertIn("Dispatch: unknown", path.read_text())
        self.assertEqual(self.project.check_run("T1", self.run)["status"], "valid")
        path.unlink()  # Old projects may not have the generated view yet.
        self.assertIn(self.run, self.cli("task-show", "--task", "T1").stdout)
        self.assertFalse(path.exists())

    def test_own_task_view_cannot_poison_an_input_update(self):
        self.start()
        before = (self.root / self.project.task_rel("T1")).read_bytes()
        for suffix in ("TASK.md", "CURRENT_STATE.json"):
            with self.assertRaises(team.TeamError):
                self.project.update_task("T1", self.project.task("T1")["revision"], "Bad input",
                                         ["coordination/tasks/T1/./" + suffix])
        self.assertEqual((self.root / self.project.task_rel("T1")).read_bytes(), before)
        self.assertEqual(self.project.check_run("T1", self.run)["status"], "valid")

    def test_archive_preserves_evidence_dependencies_and_closed_status(self):
        started = self.start()
        with self.assertRaises(team.TeamError):
            self.project.archive_task("T1", started["task"]["revision"], "Too early", "No knowledge")
        evidence = self.submit()
        accepted = self.project.accept("T1", self.run, started["task"]["revision"], "Reviewed fixture")
        before = {name: (self.root / name).read_bytes() for name in
                  (evidence, self.run_dir + "/INPUT.json", self.run_dir + "/RESULT.json")}
        self.project.create("D1", "cto", "Dependent", ["Keep completed dependency"], dependencies=["T1"])
        self.cli("task-archive", "--task", "T1", "--expected-revision", str(accepted["revision"] - 1),
                 "--note", "Archive", "--memory-review", "No reusable knowledge", ok=False)
        archived = json.loads(self.cli("task-archive", "--task", "T1", "--expected-revision",
                                      str(accepted["revision"]), "--note", "Done",
                                      "--memory-review", "No reusable knowledge in synthetic fixture").stdout)
        self.assertEqual(archived["status"], "completed")
        self.assertEqual([t["task_id"] for t in self.project.resume()["tasks"]], ["D1"])
        all_view = json.loads(self.cli("resume", "--include-archived", "--all-tasks", "--compact").stdout)
        self.assertEqual(len(all_view["tasks"]), 2)
        selected = json.loads(self.cli("resume", "--task", "T1", "--compact").stdout)
        self.assertTrue(selected["tasks"][0]["archive"]["active"])
        self.project.start("D1", 1)  # Archival never invalidates completed dependency semantics.
        restored = json.loads(self.cli("task-unarchive", "--task", "T1", "--expected-revision",
                                      str(archived["revision"]), "--note", "Inspect again").stdout)
        self.assertEqual(restored["status"], "completed")
        self.assertFalse(restored["archive"]["active"])
        with self.assertRaises(team.TeamError):
            self.project.start("T1", restored["revision"])
        for name, data in before.items():
            self.assertEqual((self.root / name).read_bytes(), data)

    def test_memory_replacement_preserves_previous_text_and_excludes_history(self):
        target = self.project.config()["roles"]["cto"]["context"]
        old = "# Known lessons\n\nOld claim with original provenance.\n"
        (self.root / target).write_text(old)
        started = self.start()
        evidence = self.run_dir + "/evidence.txt"
        self.submit([{"target": target, "content": "# Known lessons\n\nVerified replacement with scope.",
                      "sources": [evidence]}])
        self.project.accept("T1", self.run, started["task"]["revision"], "Checked evidence")
        revision = self.project.meta()["context_revision"]
        with self.assertRaises(team.TeamError):
            self.project.apply_memory("T1", self.run, [0], revision + 1, "Stale reviewer")
        self.assertEqual((self.root / target).read_text(), old)
        self.project.apply_memory("T1", self.run, [0], revision, "Old claim superseded by current fixture evidence")
        report = json.loads(self.cli("memory-review", "--role", "cto").stdout)
        self.assertEqual(report["history_count"], 1)
        record = json.loads((self.root / report["last_review"]).read_text())
        self.assertEqual((self.root / record["previous"]).read_text(), old)
        self.assertEqual(record["before_sha256"], hashlib.sha256(old.encode()).hexdigest())
        self.assertEqual(record["after_sha256"], team.hash_file(self.root / target))
        self.assertIn("superseded", record["note"])
        sources = self.project.context("cto")["files"]
        self.assertFalse(any("memory-history" in f["path"] for f in sources))
        self.assertNotIn("Old claim", next(f["content"] for f in sources if f["path"] == target))
        self.assertEqual(self.project.memory_review("pm")["history_count"], 0)
        with self.assertRaises(team.TeamError):
            self.project.apply_memory("T1", self.run, [0], revision, "Cannot replay old proposal")

    def test_memory_review_is_advisory_and_does_not_truncate(self):
        target = self.project.config()["roles"]["cto"]["context"]
        large = "重要的长期约束" * 1100
        (self.root / target).write_text(large)
        report = self.project.memory_review("cto")
        self.assertTrue(report["size_review_recommended"])
        self.assertEqual((self.root / target).read_text(), large)
        self.assertEqual(self.project.meta()["context_revision"], 1)

    def test_restart_loads_latest_recovery_point_with_all_updates(self):
        started = self.start(updates=True)
        first_run = self.run
        first_dir = self.run_dir
        (self.root / first_dir / "CHECKPOINT.md").write_text("Old work; all requirements already in task inputs")
        reconciled = self.project.reconcile("T1", first_run, started["task"]["revision"], "Fixture never dispatched")
        second = self.project.start("T1", reconciled["revision"])
        second_dir = second["run"]["directory"]
        (self.root / second_dir / "CHECKPOINT.md").write_text("Latest complete recovery point")
        reconciled = self.project.reconcile("T1", second["run"]["run_id"], second["task"]["revision"], "Stopped fixture")
        third = self.project.start("T1", reconciled["revision"])
        pack = json.loads((self.root / third["run"]["directory"] / "INPUT.json").read_text())
        paths = {f["path"] for f in pack["files"]}
        self.assertIn(second_dir + "/CHECKPOINT.md", paths)
        self.assertNotIn(first_dir + "/CHECKPOINT.md", paths)
        self.assertEqual(len(pack["previous_runs"]), 2)
        self.assertIn("Use real UI", pack["acceptance"])
        self.assertTrue((self.root / first_dir / "CHECKPOINT.md").exists())

    def test_empty_later_run_keeps_last_saved_recovery_point(self):
        started = self.start()
        checkpoint = self.run_dir + "/CHECKPOINT.md"
        (self.root / checkpoint).write_text("Saved recovery point with unresolved action and evidence link")
        t = self.project.reconcile("T1", self.run, started["task"]["revision"], "Stopped fixture")
        empty = self.project.start("T1", t["revision"])
        t = self.project.reconcile("T1", empty["run"]["run_id"], empty["task"]["revision"], "Never dispatched")
        resumed = self.project.start("T1", t["revision"])
        pack = json.loads((self.root / resumed["run"]["directory"] / "INPUT.json").read_text())
        self.assertIn(checkpoint, [f["path"] for f in pack["files"]])
        self.assertEqual(len(pack["previous_runs"]), 2)


if __name__ == "__main__":
    unittest.main()
