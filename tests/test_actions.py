"""Tests for the scripts in the actions, and for scripts/settings. They don't use GitHub."""
import importlib.machinery, importlib.util, pathlib, subprocess, sys, unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True


def load(path):
    loader = importlib.machinery.SourceFileLoader(pathlib.Path(path).name.replace("-", "_"), str(ROOT / path))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
    loader.exec_module(module)
    return module


class Title(unittest.TestCase):
    def check(self, title):
        return subprocess.run([ROOT / "actions/check-title/check-title", title], capture_output=True).returncode == 0

    def test_good(self):
        for title in ("fix: a", "feat!: drop b", "ci(release): c", "build(deps/x.y-z)!: d", "fix: `a` $(b)"):
            self.assertTrue(self.check(title), title)

    def test_bad(self):
        for title in ("", "Fix: a", "fix a", "fix:a", "fix: ", "fix:  a", "feature: a", "fix(): a", "fix: a\nb", " fix: a"):
            self.assertFalse(self.check(title), title)


class Restart(unittest.TestCase):
    decide = staticmethod(load("actions/restart-run/restart-run").decide)

    def run_with(self, *conclusions, message="The job was not acquired by Runner of type hosted", newest=1, **changes):
        run = {"id": 1, "status": "completed", "run_attempt": 1, "event": "push", **changes}
        jobs = [{"name": name, "conclusion": conclusion} for name, conclusion in conclusions]
        return self.decide(run, jobs, lambda job: [message], lambda: newest)[0]

    def test_no_machine(self):
        self.assertTrue(self.run_with(("mac", "cancelled"), ("linux", "success"), ("CI passed", "failure")))
        self.assertTrue(self.run_with(("mac", "failure"), run_attempt=5))
        self.assertTrue(self.run_with(("mac", "failure"), event="pull_request"))

    def test_leaves_alone(self):
        self.assertFalse(self.run_with(("mac", "failure"), message="Process completed with exit code 1."))
        self.assertFalse(self.run_with(("mac", "failure"), run_attempt=6))
        self.assertFalse(self.run_with(("mac", "failure"), event="pull_request", newest=2))
        self.assertFalse(self.run_with(("mac", "failure"), status="in_progress"))
        self.assertFalse(self.run_with(("mac", "success")))


class Settings(unittest.TestCase):
    settings = load("scripts/settings")

    def differ(self, want, have):
        return bool(list(self.settings.differences(want, have)))

    def test_differences(self):
        self.assertFalse(self.differ({"a": 1}, {"a": 1, "b": 2}))
        self.assertFalse(self.differ({"a": ["x", "y"]}, {"a": ["y", "x"]}))
        self.assertTrue(self.differ({"a": ["x"]}, {"a": ["y", "x"]}))
        self.assertTrue(self.differ({"a": 1}, {}))

    def test_rules(self):
        want = {"rules": [{"type": "deletion"}, {"type": "update"}]}
        self.assertFalse(self.differ(want, {"rules": [{"type": "update", "more": 1}, {"type": "deletion"}]}))
        self.assertTrue(self.differ(want, {"rules": [{"type": "deletion"}]}))
        self.assertTrue(self.differ(want, {"rules": [*want["rules"], {"type": "creation"}]}))
        self.assertTrue(self.differ({"bypass_actors": []}, {"bypass_actors": [{"actor_type": "User"}]}))

    def test_a_repository_without_an_app(self):
        about = {"description": "", "topics": []}
        for app, makers in ((None, 1), (5, 2)):
            by_name = {name: values for name, _, _, values in self.settings.for_repo("x", about, 1, app, 17)}
            self.assertEqual(len(by_name["ruleset who makes release tags"]["bypass_actors"]), makers)
            self.assertEqual(by_name["ruleset main"]["bypass_actors"], [])


if __name__ == "__main__":
    unittest.main()
