"""Include the Skill-packaged recovery and memory tests in the repository suite."""
import importlib.util
from pathlib import Path

path = Path(__file__).resolve().parents[1] / "skills/team-workflow/scripts/tests/test_team_cli.py"
spec = importlib.util.spec_from_file_location("skill_workflow_tests", path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
WorkflowTests = module.WorkflowTests


def load_tests(loader, tests, pattern):
    import sys
    sys.path.insert(0, str(path.parent))
    try:
        tests.addTests(loader.loadTestsFromName("test_dot_team"))
    finally:
        sys.path.pop(0)
    return tests
