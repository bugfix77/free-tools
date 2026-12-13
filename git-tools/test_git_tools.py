import subprocess
import tempfile
import unittest
from pathlib import Path

import git_tools


def make_repo(path):
    subprocess.run(["git", "init", "-q", "-b", "main", str(path)], check=True)
    subprocess.run(["git", "-C", str(path), "config", "user.email", "t@example.com"], check=True)
    subprocess.run(["git", "-C", str(path), "config", "user.name", "Tester"], check=True)


def commit(path, name, content, msg, author=None, date=None):
    (path / name).write_text(content, encoding="utf-8")
    subprocess.run(["git", "-C", str(path), "add", name], check=True)
    env_args = []
    cmd = ["git", "-C", str(path), "commit", "-q", "-m", msg]
    if author:
        cmd += [f"--author={author} <a@example.com>"]
    import os
    env = dict(os.environ)
    if date:
        env["GIT_AUTHOR_DATE"] = date
        env["GIT_COMMITTER_DATE"] = date
    subprocess.run(cmd, check=True, env=env)


class TestGitTools(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name) / "repo"
        make_repo(self.repo)
        commit(self.repo, "a.txt", "hello", "first commit")

    def tearDown(self):
        self.tmp.cleanup()

    def test_status_clean(self):
        s = git_tools.status_summary(self.repo)
        self.assertEqual(s["branch"], "main")
        self.assertEqual(s["staged"] + s["modified"] + s["untracked"], 0)
        self.assertEqual(len(s["recent"]), 1)
        self.assertIn("first commit", s["recent"][0])

    def test_status_dirty(self):
        (self.repo / "a.txt").write_text("changed", encoding="utf-8")
        (self.repo / "new.txt").write_text("new", encoding="utf-8")
        s = git_tools.status_summary(self.repo)
        self.assertEqual(s["modified"], 1)
        self.assertEqual(s["untracked"], 1)

    def test_log_stats_authors_and_weeks(self):
        commit(self.repo, "b.txt", "x", "second", author="Alice", date="2026-12-07T10:00:00")
        commit(self.repo, "c.txt", "y", "third", author="Alice", date="2026-12-14T10:00:00")
        st = git_tools.log_stats(self.repo)
        self.assertEqual(st["total"], 3)
        self.assertEqual(st["authors"]["Alice"], 2)
        self.assertEqual(st["authors"]["Tester"], 1)
        self.assertIn("2026-W50", st["weeks"])
        self.assertIn("2026-W51", st["weeks"])

    def test_gitignore_build(self):
        text, used = git_tools.build_gitignore(["py", "general", "python"])
        self.assertEqual(used, ["python", "general"])
        self.assertIn("__pycache__/", text)
        self.assertIn(".DS_Store", text)
        self.assertEqual(text.count(".env"), 1)  # 去重

    def test_gitignore_write_and_no_overwrite(self):
        class A:
            repo = str(self.repo)
            kinds = "python,data"
            force = False
        self.assertEqual(git_tools.cmd_gitignore(A()), 0)
        content = (self.repo / ".gitignore").read_text(encoding="utf-8")
        self.assertIn("*.csv", content)
        # 已存在时拒绝覆盖
        self.assertEqual(git_tools.cmd_gitignore(A()), 1)
        A.force = True
        self.assertEqual(git_tools.cmd_gitignore(A()), 0)

    def test_not_a_repo(self):
        with self.assertRaises(SystemExit):
            git_tools.ensure_repo(self.tmp.name)


if __name__ == "__main__":
    unittest.main()
