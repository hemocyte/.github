"""Tests for scripts/blood-issues. They don't use GitHub."""
import contextlib, io, sys, unittest
from unittest import mock

from test_actions import load

BODY = "**Versions:** 0.0.28\n**Blood's issue:** `anomalyco/blood#12`\n"


def event(kind, day, who="them", **more):
    return {"event": kind, "created_at": f"2026-12-{day:02}T10:00:00Z", "actor": {"login": who}, **more}


class BloodIssues(unittest.TestCase):
    script = load("scripts/blood-issues")

    def test_the_number(self):
        self.assertEqual(self.script.reported({"body": BODY}), 12)
        self.assertEqual(self.script.reported({"body": BODY.replace("\n", "\r\n")}), 12)
        for body in (None, "**Blood's issue:** not reported, because it's small", "**Blood's issue:** `other/blood#12`"):
            self.assertIsNone(self.script.reported({"body": body}))

    def test_seen_until(self):
        issue = {"created_at": "2026-12-01T00:00:00Z"}
        mark = "<!-- seen until 2026-12-{}T00:00:00Z -->"
        bot = [{"user": {"login": "github-actions[bot]"}, "body": mark.format(day)} for day in ("05", "03")]
        self.assertEqual(self.script.seen_until(issue, []), issue["created_at"])
        self.assertEqual(self.script.seen_until(issue, bot), "2026-12-05T00:00:00Z")
        # Anybody can write a comment, but only ours count.
        self.assertEqual(self.script.seen_until(issue, [*bot, {"user": {"login": "x"}, "body": mark.format("30")}, {"user": None, "body": ""}]),
                         "2026-12-05T00:00:00Z")

    def news(self, *events, since="2026-12-02T10:00:00Z"):
        return self.script.news(events, since)

    def test_news(self):
        lines, last = self.news(event("commented", 3, body="run `rm -rf` @someone"), event("labeled", 4, label={"name": "needs-repro"}),
                                event("closed", 28, state_reason="not_planned"), event("reopened", 29))
        self.assertEqual(lines[0], "- 2026-12-03: `them` wrote a comment.")
        self.assertIn("by 2026-12-11", lines[1])
        self.assertIn("as not planned", lines[2])
        self.assertEqual((len(lines), last), (4, "2026-12-29T10:00:00Z"))

    def test_no_news(self):
        for old in (event("commented", 2), event("commented", 5, who="mschieller"), event("labeled", 5, label={"name": "bug"}),
                    event("subscribed", 5), {"event": "committed"}):
            self.assertEqual(self.news(old), ([], "2026-12-02T10:00:00Z"))

    def test_events_of_people_who_are_gone(self):
        self.assertEqual(self.news({**event("commented", 3), "actor": None})[0], ["- 2026-12-03: `ghost` wrote a comment."])

    def test_the_comment(self):
        """The next run has to find its time, and Blood's repository must not see it."""
        body = self.script.comment(12, ["- x"], "2026-12-03T10:00:00Z")
        self.assertEqual(self.script.SEEN.search(body)[1], "2026-12-03T10:00:00Z")
        self.assertNotIn("github.com/anomalyco", body)
        self.assertEqual(body.count("anomalyco/blood#"), body.count("`anomalyco/blood#12`"))

    def run_main(self, *args):
        written = []

        def gh(*command, body=None):
            written.append((command[-1], body))

        def pages(path):
            if path.endswith("/labels"):
                return [{"name": "bug"}]
            if "/issues?" in path:
                return [{"number": n, "body": BODY.replace("#12`", f"#{n}`"), "created_at": "2026-12-01T00:00:00Z"} for n in (1, 2, 3)]
            if path.endswith("/1/timeline"):
                raise RuntimeError("it's gone")
            return [event("closed", 5, state_reason="completed")] if path.endswith("/2/timeline") else []

        with mock.patch.object(self.script, "gh", gh), mock.patch.object(self.script, "pages", pages), \
                mock.patch.object(sys, "argv", ["blood-issues", *args]), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return self.script.main(), written

    def test_one_that_fails_does_not_stop_the_others(self):
        status, written = self.run_main("--comment")
        self.assertEqual(status, 1)
        self.assertEqual([place for place, _ in written], ["repos/hemocyte/.github/labels", "repos/hemocyte/.github/issues/2/comments"])
        self.assertIn("closed as fixed", written[1][1]["body"])

    def test_only_shows_without_comment(self):
        self.assertEqual(self.run_main(), (1, []))


if __name__ == "__main__":
    unittest.main()
