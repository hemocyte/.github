"""Tests for the scripts in the actions, and for scripts/settings. They don't use GitHub."""
import contextlib, importlib.machinery, importlib.util, io, pathlib, subprocess, sys, unittest
from unittest import mock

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

    def run_with(self, *conclusions, message="The job was not acquired by Runner of type hosted", numbers=(1,), **changes):
        run = {"id": 1, "run_number": 1, "status": "completed", "run_attempt": 1, "event": "push", **changes}
        jobs = [{"name": name, "conclusion": conclusion} for name, conclusion in conclusions]
        return self.decide(run, jobs, lambda job: [message], lambda: [{"run_number": n} for n in numbers])[0]

    def test_no_machine(self):
        self.assertTrue(self.run_with(("mac", "cancelled"), ("linux", "success"), ("CI passed", "failure")))
        self.assertTrue(self.run_with(("mac", "failure"), run_attempt=5))
        self.assertTrue(self.run_with(("mac", "failure"), event="pull_request"))
        # GitHub can list the older one first, if both began in the same second.
        self.assertTrue(self.run_with(("mac", "cancelled"), event="pull_request", run_number=2, numbers=(1, 2)))

    def test_leaves_alone(self):
        self.assertFalse(self.run_with(("mac", "failure"), message="Process completed with exit code 1."))
        self.assertFalse(self.run_with(("mac", "failure"), run_attempt=6))
        self.assertFalse(self.run_with(("mac", "failure"), event="pull_request", numbers=(2, 1)))
        self.assertFalse(self.run_with(("mac", "failure"), event="pull_request", numbers=(1, 2)))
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
            by_name = {name: values for name, _, _, values in self.settings.for_repo("x", about, app)}
            self.assertEqual(len(by_name["ruleset who makes release tags"]["bypass_actors"]), makers)
            self.assertEqual(by_name["ruleset main"]["bypass_actors"], [])

    def test_security_goes_in_one_request(self):
        attached, sent = {"b"}, []

        def api(method, path, body=None):
            if method == "POST":
                sent.append((path, body))  # GitHub only does it some seconds later.
                return {}
            name = path.split("/")[2]
            return {"status": "attaching", "configuration": {"id": 17}} if name in attached else {}

        repos = {"a": 1, "b": 2, "c": 3}
        with mock.patch.object(self.settings, "api", api), \
                mock.patch.object(self.settings.time, "sleep", lambda _: attached.update("abc")), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(self.settings.secure(repos, 17, False), 2)
            self.assertEqual(sent, [])
            self.assertEqual(self.settings.secure(repos, 17, True), 0)
            self.assertEqual(self.settings.secure(repos, 17, True), 0)
        self.assertEqual(sent, [("orgs/hemocyte/code-security/configurations/17/attach", {"scope": "selected", "selected_repository_ids": [1, 3]})])

    def test_order_of_changes(self):
        """Applies everything to an organization that has nothing, without GitHub."""
        writes = []

        def api(method, path, body=None):
            if method != "GET":
                writes.append((method, path))
                return {}
            if path.endswith("/code-security/configurations"):
                return [{"id": 17, "name": self.settings.SECURITY}]
            if path.count("/") == 2 and path.startswith("repos/"):
                return {"id": 1}
            if "/rulesets" in path or path.endswith("/defaults"):
                return []
            if path.endswith("/code-security-configuration"):
                return {}
            raise self.settings.Missing(path)

        with mock.patch.object(self.settings, "api", api), mock.patch.object(sys, "argv", ["settings", "org", "limulus", "pagurus", "--apply"]), \
                mock.patch.object(self.settings.time, "sleep"), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(self.settings.main(), 1)
        self.assertEqual([path for _, path in writes if path.endswith("/attach")], [writes[-1][1]])
        self.assertEqual(sum(path.endswith("/rulesets") for _, path in writes), 6)
        permissions = [path for _, path in writes if path.startswith("orgs/hemocyte/actions/permissions")]
        self.assertEqual(permissions[:2], ["orgs/hemocyte/actions/permissions", "orgs/hemocyte/actions/permissions/selected-actions"])


if __name__ == "__main__":
    unittest.main()
