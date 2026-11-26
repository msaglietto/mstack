"""Tests for pr-wait, using a fake `gh` that answers from a JSON scenario."""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "pr-wait"

FAKE_GH = r'''#!__PY__
import json, os, re, sys
args = sys.argv[1:]
path = os.environ["FAKE_GH_SCENARIO"]
sc = json.load(open(path))
idx_path = path + ".idx"

def cur():
    i = int(open(idx_path).read()) if os.path.exists(idx_path) else 0
    return sc["polls"][min(max(i - 1, 0), len(sc["polls"]) - 1)]

def out(obj):
    if "--slurp" in args and isinstance(obj, list):
        obj = [obj]
    print(json.dumps(obj)); sys.exit(0)

def fail(msg):
    print(msg, file=sys.stderr); sys.exit(1)

if args[:2] == ["repo", "view"]:
    out({"nameWithOwner": "o/r"})
if args[:2] == ["pr", "view"]:
    i = (int(open(idx_path).read()) if os.path.exists(idx_path) else 0) + 1
    open(idx_path, "w").write(str(i))
    if sc.get("unknown_pr"):
        fail("GraphQL: Could not resolve to a PullRequest with the number of 99.")
    if sc.get("graphql_limited"):
        fail("GraphQL: API rate limit already exceeded for user ID 1.")
    out(cur()["pr"])
if args[0] != "api":
    fail("unsupported: %r" % args)
p = [a for a in args[1:] if not a.startswith("--")][0]
poll = cur()
pr = poll["pr"]
rollup = pr.get("statusCheckRollup", [])
if p == "user":
    out({"login": sc.get("user", "me")})
if p.endswith("/protection/required_status_checks"):
    if sc.get("protection") is None: fail("gh: Not Found (HTTP 404)")
    out(sc["protection"])
if "/rules/branches/" in p:
    out(sc.get("rules", []))
if re.search(r"/branches/[^/]+$", p):
    out({"commit": {"sha": poll.get("base_sha", "base0")}})
m = re.search(r"/compare/(.+)\.\.\.(.+)$", p)
if m:
    out({"ahead_by": 2, "files": [{"filename": f} for f in poll.get("compare_files", [])]})
if p.endswith("/pulls/7/comments"):
    out(poll.get("threads", []))
if p.endswith("/pulls/7"):
    out({"state": "closed" if pr["state"] != "OPEN" else "open", "merged": pr["state"] == "MERGED",
         "mergeable_state": pr["mergeStateStatus"].lower(), "head": {"sha": pr["headRefOid"]},
         "base": {"ref": pr["baseRefName"]}, "user": {"login": pr["author"]["login"]}})
if p.endswith("/check-runs?per_page=100"):
    out({"check_runs": [{"name": c["name"], "status": c["status"].lower(),
                         "conclusion": (c.get("conclusion") or "").lower() or None,
                         "html_url": c.get("detailsUrl", "")} for c in rollup if "name" in c]})
if p.endswith("/status"):
    out({"statuses": []})
if p.endswith("/issues/7/comments"):
    out([{"node_id": c["id"], "user": c["author"], "body": c["body"]} for c in pr["comments"]])
if p.endswith("/pulls/7/reviews"):
    out([{"node_id": c["id"], "user": c["author"], "body": c["body"], "state": c["state"]} for c in pr["reviews"]])
if p.endswith("/pulls/7/files"):
    out([{"filename": f["path"]} for f in pr["files"]])
fail("gh: Not Found (HTTP 404): " + p)
'''


def check(name="ci", status="COMPLETED", conclusion="SUCCESS"):
    return {"__typename": "CheckRun", "name": name, "status": status,
            "conclusion": conclusion, "detailsUrl": f"https://ci.example/{name}"}


def comment(cid, login, body="hello"):
    return {"id": cid, "author": {"login": login}, "body": body}


def poll(checks=None, state="OPEN", merge="CLEAN", comments=(), sha="abc1234def", **extra):
    pr = {"state": state, "mergeStateStatus": merge, "headRefOid": sha, "baseRefName": "main",
          "author": {"login": "author"}, "comments": list(comments), "reviews": [],
          "statusCheckRollup": [check()] if checks is None else checks,
          "files": [{"path": "a.py"}]}
    return {"pr": pr, **extra}


class PrWaitTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        bin_dir = self.tmp / "bin"
        bin_dir.mkdir()
        gh = bin_dir / "gh"
        gh.write_text(FAKE_GH.replace("__PY__", sys.executable))
        gh.chmod(0o755)
        self.scenario = self.tmp / "scenario.json"
        self.env = dict(os.environ, PATH=f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
                        FAKE_GH_SCENARIO=str(self.scenario), XDG_STATE_HOME=str(self.tmp / "state"),
                        PR_WAIT_MIN_INTERVAL="0", PR_WAIT_BACKOFF="0")

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, polls, **extra):
        self.scenario.write_text(json.dumps({"polls": polls, "protection": {"contexts": ["ci"]}, **extra}))

    def polls_used(self):
        return int(Path(str(self.scenario) + ".idx").read_text())

    def start(self, *args):
        return subprocess.Popen([sys.executable, str(SCRIPT), "7", *args, "--interval", "0"],
                                env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), *args], env=self.env,
                              capture_output=True, text=True, timeout=20)

    def watch(self, *args):
        return self.run_cli("7", "--interval", "0", *args)

    def test_bad_args(self):
        self.assertEqual(self.run_cli().returncode, 2)
        self.assertEqual(self.run_cli("not-a-pr").returncode, 2)
        self.assertEqual(self.run_cli("7", "--until", "never").returncode, 2)

    def test_unknown_pr(self):
        self.write([poll()], unknown_pr=True)
        self.assertEqual(self.watch().returncode, 2)

    def test_url_target_uses_repo_from_url(self):
        self.write([poll(), poll()])
        r = self.run_cli("https://github.com/o/r/pull/7", "--interval", "0")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_baseline_reports_nothing_about_existing_comments(self):
        old = [comment("c1", "bob", "old note")]
        self.write([poll(comments=old), poll(comments=old)])
        r = self.watch()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("bob", r.stdout)
        self.assertIn("green on abc1234", r.stdout)

    def test_failing_required_check(self):
        self.write([poll([check("ci", conclusion="FAILURE"), check("lint")])])
        r = self.watch()
        self.assertEqual(r.returncode, 1)
        self.assertIn("#7 failed: ci https://ci.example/ci", r.stdout)

    def test_unrequired_failure_is_ignored_when_base_requires_checks(self):
        self.write([poll([check("ci"), check("lint", conclusion="FAILURE")])] * 2)
        self.assertEqual(self.watch().returncode, 0)

    def test_green_needs_two_agreeing_polls(self):
        pending = poll([check("ci", status="IN_PROGRESS", conclusion=None)])
        self.write([poll(), pending, poll(), poll()])
        r = self.watch()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.polls_used(), 4)
        self.assertIn("checks finished on abc1234", r.stdout)
        self.assertIn("#7 green on abc1234", r.stdout)

    def test_required_check_not_started_is_pending(self):
        self.write([poll([check("other")]), poll([check("other")]), poll([check("other")]),
                    poll([check("other"), check("ci")]), poll([check("other"), check("ci")])])
        r = self.watch()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.polls_used(), 5)

    def test_new_comment_from_other_user(self):
        pending = [check("ci", status="QUEUED", conclusion=None)]
        new = [comment("c1", "bob", "please  rename\nthis")]
        self.write([poll(pending), poll(pending, comments=new), poll(comments=new), poll(comments=new)])
        r = self.watch()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('#7 comment from bob: please rename this', r.stdout)

    def test_review_thread_comment_is_reported(self):
        pending = [check("ci", status="QUEUED", conclusion=None)]
        thread = [{"node_id": "t1", "user": {"login": "carol"}, "body": "nit here"}]
        self.write([poll(pending), poll(pending, threads=thread)])
        r = self.watch("--until", "any-change")
        self.assertIn("review comment from carol: nit here", r.stdout)

    def test_author_gh_user_and_ci_bots_are_ignored(self):
        pending = [check("ci", status="QUEUED", conclusion=None)]
        new = [comment("c1", "author"), comment("c2", "me"), comment("c3", "github-actions"),
               comment("c4", "vercel")]
        self.write([poll(pending), poll(pending, comments=new), poll(comments=new), poll(comments=new)])
        r = self.watch()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("comment from", r.stdout)

    def test_restarted_watcher_reports_comments_that_arrived_meanwhile(self):
        pending = [check("ci", status="QUEUED", conclusion=None)]
        self.write([poll(pending), poll(pending, merge="DIRTY")])
        self.assertEqual(self.watch().returncode, 1)  # run 1 baselines, then stops on DIRTY
        new = [comment("c1", "bob")]
        self.write([poll(comments=new), poll(comments=new)])
        Path(str(self.scenario) + ".idx").unlink()
        r = self.watch()
        self.assertIn("comment from bob", r.stdout)

    def test_stale_state_is_rebaselined(self):
        self.write([poll(), poll()])
        self.assertEqual(self.watch().returncode, 0)
        state_file = next((self.tmp / "state").rglob("o__r__7.json"))
        data = json.loads(state_file.read_text())
        data["ts"] = time.time() - 7 * 3600
        state_file.write_text(json.dumps(data))
        new = [comment("c1", "bob")]
        self.write([poll(comments=new), poll(comments=new)])
        Path(str(self.scenario) + ".idx").unlink()
        self.assertNotIn("bob", self.watch().stdout)

    def test_merged_exits_zero(self):
        self.write([poll(state="MERGED")])
        r = self.watch()
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout.strip(), "#7 merged")

    def test_closed_exits_one(self):
        self.write([poll(state="CLOSED")])
        r = self.watch()
        self.assertEqual(r.returncode, 1)
        self.assertIn("#7 closed", r.stdout)

    def test_dirty_exits_one(self):
        self.write([poll(merge="DIRTY")])
        r = self.watch()
        self.assertEqual(r.returncode, 1)
        self.assertIn("DIRTY", r.stdout)

    def test_behind_exits_one(self):
        self.write([poll(merge="BEHIND")])
        r = self.watch()
        self.assertEqual(r.returncode, 1)
        self.assertIn("#7 behind base", r.stdout)

    def test_base_moved_touching_pr_files(self):
        pending = [check("ci", status="QUEUED", conclusion=None)]
        self.write([poll(pending, base_sha="b1"),
                    poll(pending, base_sha="b2", compare_files=["a.py", "z.py"])])
        r = self.watch("--until", "any-change")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("base main moved: 2 new commits touch 1 files in this PR (a.py)", r.stdout)

    def test_base_moved_not_touching_pr_files_is_silent(self):
        pending = [check("ci", status="QUEUED", conclusion=None)]
        self.write([poll(pending, base_sha="b1"), poll(pending, base_sha="b2", compare_files=["z.py"]),
                    poll(base_sha="b2"), poll(base_sha="b2")])
        r = self.watch()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("moved", r.stdout)

    def test_any_change_exits_zero_after_first_event(self):
        pending = [check("ci", status="QUEUED", conclusion=None)]
        new = [comment("c1", "bob")]
        self.write([poll(pending), poll(pending), poll(pending, comments=new), poll(pending, comments=new)])
        r = self.watch("--until", "any-change")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.polls_used(), 3)
        self.assertEqual(r.stdout.count("\n"), 1)

    def test_falls_back_to_rest_when_graphql_is_rate_limited(self):
        self.write([poll(), poll()], graphql_limited=True)
        r = self.watch()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("green on abc1234", r.stdout)
        self.assertIn("falling back to REST", r.stderr)

    def test_second_concurrent_watcher_exits_two(self):
        pending = [check("ci", status="QUEUED", conclusion=None)]
        self.write([poll(pending)])
        first = self.start()
        try:
            self.assertIn("watching", first.stderr.readline())
            r = self.watch()
            self.assertEqual(r.returncode, 2)
            self.assertIn(f"pid {first.pid}", r.stderr)
        finally:
            first.terminate()
            first.communicate(timeout=10)

    def test_ctrl_c_exits_130(self):
        pending = [check("ci", status="QUEUED", conclusion=None)]
        self.write([poll(pending)])
        p = self.start()
        try:
            p.stderr.readline()
            p.send_signal(2)
            self.assertEqual(p.wait(timeout=10), 130)
        finally:
            if p.poll() is None:
                p.kill()
            p.communicate()


if __name__ == "__main__":
    unittest.main()
