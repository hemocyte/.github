"""Tests for scripts/shared. They use folders and local Git repositories, and not GitHub."""
import contextlib, io, pathlib, subprocess, tempfile, unittest
from unittest import mock

from test_actions import load

RULES = """# Instructions

Only here.

<!-- hemocyte shared rules. This is the source. -->
## Rules

Text with a \\1 backslash.

### Skills

A table.
<!-- end of the hemocyte shared rules -->
"""


class Shared(unittest.TestCase):
    shared = load("scripts/shared")

    def setUp(self):
        made = tempfile.TemporaryDirectory()
        self.addCleanup(made.cleanup)
        self.work = pathlib.Path(made.name)
        self.source, self.target = self.work / "from", self.work / "to"
        self.write(self.source, "AGENTS.md", RULES)
        self.write(self.source, "settings.toml", '[".github"]\n[one]\n[few]\nskills = false\n')
        self.write(self.source, ".claude/skills/hemocyte-docs/SKILL.md", "docs")
        self.write(self.source, ".claude/skills/hemocyte-docs/references/pages.md", "pages")
        self.write(self.source, ".claude/skills/own/SKILL.md", "only for this repository")
        self.write(self.target, "AGENTS.md", "# Mine\n\nKeep this.\n")

    def write(self, folder, path, text):
        (folder / path).parent.mkdir(parents=True, exist_ok=True)
        (folder / path).write_text(text)

    def copy(self, version="1.2.3", skills=True):
        self.shared.copy(self.source, version, self.target, skills)
        return (self.target / "AGENTS.md").read_text()

    def differences(self):
        return self.shared.differences(self.source, "1.2.3", self.target)

    def test_first_copy(self):
        text = self.copy()
        self.assertTrue(text.startswith("# Mine\n\nKeep this.\n\n<!-- hemocyte shared rules, version 1.2.3. "))
        self.assertIn("with a \\1 backslash", text)
        self.assertEqual(self.shared.version_of(self.target), "1.2.3")
        self.assertTrue((self.target / ".claude/skills/hemocyte-docs/references/pages.md").exists())
        self.assertFalse((self.target / ".claude/skills/own").exists())
        self.assertEqual(self.differences(), [])

    def test_newer_copy(self):
        self.write(self.target, "AGENTS.md", self.copy("1.0.0") + "\n## After\n")
        self.write(self.target, ".claude/skills/hemocyte-gone/SKILL.md", "old")
        self.write(self.target, ".claude/skills/mine/SKILL.md", "mine")
        text = self.copy()
        self.assertEqual(text.count("shared rules, version"), 1)
        self.assertTrue(text.startswith("# Mine\n") and text.endswith("\n## After\n"))
        self.assertFalse((self.target / ".claude/skills/hemocyte-gone").exists())
        self.assertTrue((self.target / ".claude/skills/mine/SKILL.md").exists())
        self.assertEqual(self.copy(), text)
        self.assertEqual(self.differences(), [])

    def test_only_rules(self):
        text = self.copy(skills=False)
        self.assertNotIn("Skills", text)
        self.assertTrue(text.endswith("backslash.\n<!-- end of the hemocyte shared rules -->\n"))
        self.assertFalse((self.target / ".claude").exists())
        self.assertEqual(self.differences(), [])

    def test_changes_by_hand(self):
        text = self.copy()
        self.write(self.target, "AGENTS.md", text.replace("Keep this", "Change this"))
        self.assertEqual(self.differences(), [])
        self.write(self.target, "AGENTS.md", text.replace("A table", "Another"))
        self.write(self.target, ".claude/skills/hemocyte-docs/SKILL.md", "changed")
        self.write(self.target, ".claude/skills/hemocyte-docs/more.md", "new")
        (self.target / ".claude/skills/hemocyte-docs/references/pages.md").unlink()
        self.assertEqual(self.differences(), ["AGENTS.md, in the shared rules", ".claude/skills/hemocyte-docs/SKILL.md",
                                              ".claude/skills/hemocyte-docs/more.md", ".claude/skills/hemocyte-docs/references/pages.md"])

    def test_bad_blocks(self):
        self.assertIsNone(self.shared.version_of(self.target))
        for text in (self.copy() * 2, RULES):
            self.write(self.target, "AGENTS.md", text)
            with self.assertRaises(self.shared.Problem):
                self.shared.version_of(self.target)

    def git(self, folder, *args):
        subprocess.run(["git", "-c", "user.name=x", "-c", "user.email=x@users.noreply.github.com", "-c", "commit.gpgsign=false",
                        "-c", "tag.gpgsign=false", *args], cwd=folder, check=True, capture_output=True)

    def test_check_uses_the_release_that_the_copy_names(self):
        self.git(self.source, "init", "--quiet")
        self.git(self.source, "add", "--all")
        self.git(self.source, "commit", "--quiet", "--message", "x")
        self.git(self.source, "tag", "v1.2.3")
        self.copy()
        self.write(self.source, "AGENTS.md", RULES.replace("A table", "Newer"))
        self.git(self.source, "commit", "--quiet", "--all", "--message", "y")
        with mock.patch.object(self.shared, "SOURCE", f"file://{self.source}"), contextlib.redirect_stdout(io.StringIO()):
            self.shared.check(self.target, self.work / "a")
            self.write(self.target, ".claude/skills/hemocyte-docs/SKILL.md", "changed")
            with self.assertRaisesRegex(self.shared.Problem, "SKILL.md"):
                self.shared.check(self.target, self.work / "b")

    def open_one(self, name="one", email="x@users.noreply.github.com", branch=""):
        """Opens a pull request without GitHub, and gives what it did and the commands that would write there."""
        self.git(self.target, "init", "--quiet")
        self.git(self.target, "add", "--all")
        self.git(self.target, "commit", "--quiet", "--message", "x")
        real, sent = self.shared.run, []

        def run(*command, folder=None):
            if command[:3] == ("gh", "repo", "clone"):
                return real("git", "clone", "--quiet", str(self.target), command[4])
            if command[:2] == ("git", "ls-remote"):
                return branch
            if command[:2] == ("git", "config"):
                return email
            if command[:2] in (("git", "push"), ("gh", "pr")):
                sent.append(command)
                return "opened"
            if command[:2] == ("git", "commit"):
                return real("git", "-c", "user.name=x", "-c", f"user.email={email}", "-c", "commit.gpgsign=false", *command[1:], folder=folder)
            return real(*command, folder=folder)

        with mock.patch.object(self.shared, "run", run):
            return self.shared.open_one(name, self.source, "1.2.3", self.work / "clones"), sent

    def test_open(self):
        self.copy("1.0.0")
        said, sent = self.open_one()
        self.assertEqual(said, "opened")
        self.assertEqual(sent[0][-1], "HEAD:refs/heads/chore/shared-rules-1.2.3")
        self.assertEqual(len(sent), 2)

    def test_open_leaves_alone(self):
        self.assertIn("no copy yet", self.open_one()[0])

    def test_open_with_the_newest(self):
        self.copy()
        self.assertEqual(self.open_one(), ("has 1.2.3", []))

    def test_open_twice(self):
        self.copy("1.0.0")
        said, sent = self.open_one(branch="abc refs/heads/x")
        self.assertIn("already", said)
        self.assertEqual(sent, [])

    def test_open_with_a_private_address(self):
        self.copy("1.0.0")
        with self.assertRaisesRegex(self.shared.Problem, "noreply"):
            self.open_one(email="me@example.com")

    def test_skills_are_a_setting(self):
        self.assertTrue(self.shared.wants_skills(self.source, "one"))
        self.assertFalse(self.shared.wants_skills(self.source, "few"))


if __name__ == "__main__":
    unittest.main()
