"""Native .team layout, Git-facing views and local-only evidence."""
from pathlib import Path
import json
import shutil
import tempfile
import unittest
import test_team_cli as base

team = base.team


class DotTeamTests(unittest.TestCase):
    start = base.WorkflowTests.start
    submit = base.WorkflowTests.submit
    cli = base.WorkflowTests.cli

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.cli("init", "--name", "Demo", "--goal", "Demo", "--language", "en",
                 "--layout", "dot-team", "--apply")
        self.project = team.Project(self.root)
        (self.root / "guide.md").write_text("Source")
        self.view = self.root / ".team/tasks/T1/TASK.md"

    def tearDown(self):
        for name in ("team", "coordination"):
            self.assertFalse((self.root / name).exists())

    def test_context_reuse_is_role_and_content_specific(self):
        key = json.loads(self.cli("--compact", "resume").stdout)["context_key"]
        def check(role):
            return json.loads(self.cli("--compact", "context-pack", "--role", role,
                                       "--known-context", key).stdout)
        self.project.create("T1", "cto", "work", ["ok"])
        self.assertFalse(check("gm")["tasks_checked"])
        self.assertTrue(check("gm")["unchanged"])
        self.assertNotEqual(check("cto")["context_key"], key)
        (self.root / ".team/PROJECT.md").write_text("Changed without a revision bump")
        self.assertNotEqual(check("gm")["context_key"], key)
        self.assertIn("files", check("gm"))

    def test_successor_and_identity_during_scan(self):
        self.project.create("T1", "cto", "old", ["ok"])
        self.project.create("T2", "cto", "new", ["ok"])
        self.project.cancel_task("T1", 1, "replaced", superseded_by="T2")
        self.assertIn("../T2/TASK.md", self.view.read_text())
        state = self.view.with_name("CURRENT_STATE.json")
        state.write_text(json.dumps(dict(json.loads(state.read_text()), project_id="other")))
        self.assertEqual(self.project.resume()["task_errors"][0]["task_id"], "T1")

    def test_native_lifecycle(self):
        task = self.start(updates=True)["task"]
        self.assertTrue(self.run_dir.startswith(".team/tasks/T1/runs/"))
        self.assertTrue(self.view.is_file())
        self.assertIn("Keep computer use acceptance", self.view.read_text())
        self.assertEqual(self.view.read_text(), self.cli("task-show", "--task", "T1").stdout)
        self.assertIn(".team/roles/cto/MEMORY.md", [f["path"] for f in self.pack["files"]])
        self.project.dispatch("T1", self.run, "begin", task["revision"])
        attached = self.project.dispatch("T1", self.run, "attach", task["revision"]+1, "private-agent")
        self.assertEqual(self.project.check_run("T1", self.run)["status"], "valid")
        self.submit([{"target": target, "content": "Reviewed", "sources": [self.run_dir + "/evidence.txt"]}
                     for target in (".team/roles/cto/MEMORY.md", ".team/DECISIONS.md")])
        self.project.accept("T1", self.run, attached["revision"], "review")
        self.assertIn("Fixture complete", self.view.read_text())
        self.assertNotIn("private-agent", self.view.read_text())
        self.project.apply_memory("T1", self.run, [0, 1], 1, "review")
        self.assertEqual(self.project.meta()["context_revision"], 2)
        self.assertIn("Reviewed", (self.root / ".team/DECISIONS.md").read_text())
        self.assertTrue(self.project.memory_review("cto")["last_review"].startswith(".team/roles/cto/"))
        self.assertFalse(self.project.resume()["task_errors"])

    def test_checkout_and_private_data(self):
        self.project.create("T1", "cto", "Contact test@example.invalid", ["token=fixturevalue"])
        self.assertNotIn("example.invalid", self.view.read_text())
        self.assertNotIn("fixturevalue", self.view.read_text())
        local = self.root / ".team"
        (local / "PROJECT_STATE.json").unlink()
        (local / "TEAM_AUTHORIZATION.json").unlink()
        with self.assertRaises(team.TeamError):
            self.project.bootstrap_local(True, True)
        share = self.view.read_text()
        shutil.rmtree(self.view.parent)
        self.view.parent.mkdir()
        self.view.write_text(share)
        self.project.bootstrap_local(True, True)
        self.assertEqual(self.project.resume()["tasks"], [])
        self.assertEqual(self.cli("task-show", "--task", "T1").stdout, share)
        self.assertEqual(json.loads((local / "TEAM_AUTHORIZATION.json").read_text())["grants"], [])
        with self.assertRaises(team.TeamError):
            self.project.create("T1", "gm", "No reuse", ["A"])

    def test_guards(self):
        for path in (".team", ".team/tasks", ".TEAM/roles", "team", "coordination"):
            with self.assertRaises(team.TeamError):
                self.project.create("T1", "cto", "test", ["ok"], write_paths=[path])
        (self.root / "coordination").mkdir()
        (self.root / "coordination/TEAM_CONFIG.json").write_text("{}")
        with self.assertRaises(team.TeamError):
            team.Project(self.root)
        shutil.rmtree(self.root / "coordination")
        self.start(updates=True)
        (self.view.parent / "updates/U0001.json").write_text("{}")
        self.assertEqual(len(self.project.resume()["task_errors"]), 1)
