# -*- encoding: utf-8 -*-

"""
Tests of whole runs: the order of the steps, line endings on every
system, the way back, and the promise that no setting changes.
"""

import subprocess
import sys
import unittest

from unittest import mock

from tests.base import RepositoryTestCase

from repository import Repository


class TestOrder(RepositoryTestCase):
    """
    First the files, then the repair, each in a commit of its own.
    """

    def test_a_full_run(self) -> None:
        self.commit({"a.py" : b"if 1:\r\n\tx = 1  \r\n", "b.md" : b"# B\n"})
        self.look()
        self.assertEqual(self.status(), "")

        self.call("write", "--accept", "all")
        self.assertEqual(self.status(), "")
        self.assertEqual(self.stored("a.py"), b"if 1:\r\n\tx = 1  \r\n")

        self.call("repair", "endings")
        self.assertEqual(self.stored("a.py"), b"if 1:\n\tx = 1  \n")
        self.call("repair", "whitespace")
        self.assertEqual(self.disk("a.py"), b"if 1:\n    x = 1\n")

        self.call("blame")
        hashes = self.git("log", "--format=%H", "-3").decode().split()
        listed = self.disk(".git-blame-ignore-revs").decode()
        self.assertIn(hashes[1], listed)
        self.assertIn(hashes[2], listed)
        self.assertEqual(self.status(), "")
        self.assertIn("No problem found", self.call("check"))


    def test_a_second_run_changes_nothing(self) -> None:
        self.commit({"a.py" : b"x = 1\r\n", "q.sql" : b"SELECT 1;\n"})
        self.full()
        self.assertNotIn("Files to create", self.look())


    def test_a_declined_repair_leaves_old_files(self) -> None:
        self.commit({"a.py" : b"x = 1\r\n"})
        self.look(repair = "no")
        self.call("write", "--accept", "all")
        self.assertEqual(self.status(), "")
        self.assertEqual(self.disk("a.py"), b"x = 1\r\n")

        self.commit({"new.py" : b"y = 1\r\n"})
        self.assertEqual(self.stored("new.py"), b"y = 1\n")


    def test_open_questions_stop_the_run(self) -> None:
        self.commit({"a.py" : b"x = 1\n"})
        self.assertIn("Open questions", self.call("look"))
        text = self.call("write", "--accept", "all", code = 2)
        self.assertIn("open questions", text)
        self.assertFalse((self.root / ".gitattributes").exists())


    def test_before_the_first_commit(self) -> None:
        self.put({"a.py" : b"x = 1\r\n"})
        self.look()
        self.assertIn("first commit", self.call("write", "--accept", "all"))
        self.assertIn("A  .gitattributes", self.status())
        self.assertIn(
            "first commit", self.call("repair", "endings", code = 2)
        )


    def test_some_files_only(self) -> None:
        self.commit({"a.py" : b"x = 1\n"})
        report = self.look()
        number = next(
            line.split(".")[0].strip() for line in report.splitlines()
            if ". .editorconfig" in line
        )
        self.call("write", "--accept", number)
        self.assertTrue((self.root / ".editorconfig").exists())
        self.assertFalse((self.root / ".gitattributes").exists())


    def test_a_file_that_changed_since_the_look(self) -> None:
        self.commit({"a.py" : b"x = 1\n"})
        self.look()
        self.put({".editorconfig" : b"[*]\n"})
        text = self.call("write", "--accept", "all", code = 2)
        self.assertIn("changed since the look", text)
        self.assertEqual(self.disk(".editorconfig"), b"[*]\n")
        self.assertFalse((self.root / ".gitattributes").exists())


class TestSafety(RepositoryTestCase):
    """
    A step stops while the repository holds unfinished work.
    """

    def test_staged_and_edited_files_stop_it(self) -> None:
        self.commit({"a.py" : b"x = 1\r\n", "b.py" : b"y = 1\n"})
        self.look()
        self.put({"b.py" : b"y = 2\n"})
        self.assertIn(
            "uncommitted", self.call("write", "--accept", "all", code = 2)
        )
        self.git("add", "b.py")
        self.assertIn(
            "staged", self.call("repair", "endings", code = 2)
        )
        self.assertEqual(self.stored("a.py"), b"x = 1\r\n")


    def test_a_merge_stops_it(self) -> None:
        first = self.commit({"a.py" : b"x = 1\n"})
        self.look()
        (self.root / ".git" / "MERGE_HEAD").write_text(first + "\n")
        self.assertIn(
            "merge", self.call("write", "--accept", "all", code = 2)
        )


    def test_a_hook_of_the_project_that_fails(self) -> None:
        self.commit({"a.py" : b"x = 1\n"})
        self.look()
        hook = self.root / ".git" / "hooks" / "pre-commit"
        hook.parent.mkdir(exist_ok = True)
        hook.write_text("#!/bin/sh\necho PRIVATE_LINE >&2\nexit 1\n")
        hook.chmod(0o755)
        text = self.call("write", "--accept", "all", code = 2)
        self.assertNotIn("PRIVATE_LINE", text)
        self.call("write", "--accept", "all", "--skip-hooks")
        self.assertEqual(self.status(), "")


    def project_hook(self, script : str) -> None:
        """Give the project a commit hook of its own."""
        hook = self.root / ".git" / "hooks" / "pre-commit"
        hook.parent.mkdir(exist_ok = True)
        hook.write_text(f"#!/bin/sh\n{script}\n")
        hook.chmod(0o755)


    def test_a_hook_that_rejects_a_repair(self) -> None:
        old = b"if 1:\r\n\tx = 1  \r\n"
        self.commit({"a.py" : old})
        self.look()
        self.call("write", "--accept", "all")
        self.project_hook("echo x >> a.py; exit 1")

        for kind in ("endings", "whitespace"):
            before = self.disk("a.py")
            text = self.call("repair", kind, code = 2)
            self.assertIn("put back", text)
            self.assertEqual(self.disk("a.py"), before)
            self.assertEqual(self.status(), "")
            self.call("repair", kind, "--skip-hooks")
        self.assertEqual(self.stored("a.py"), b"if 1:\n    x = 1\n")

        self.project_hook("exit 1")
        self.call("blame", code = 2)
        self.assertIn("2 commit(s)", self.call("blame", "--skip-hooks"))
        self.assertIn("No new repair", self.call("blame"))
        self.assertEqual(self.status(), "")


    def test_a_hook_that_changes_a_repair(self) -> None:
        self.commit({"a.py" : b"x = 1  \r\n", "b.py" : b"y = 1\n"})
        self.look()
        self.call("write", "--accept", "all")
        self.project_hook("echo 'x = 2' > a.py; git add a.py")
        start = self.git("rev-parse", "HEAD")
        self.assertIn(
            "undone", self.call("repair", "endings", code = 2)
        )
        self.assertEqual(self.git("rev-parse", "HEAD"), start)
        self.assertEqual(self.disk("a.py"), b"x = 1  \r\n")
        self.assertEqual(self.status(), "")
        self.assertIn("No new repair", self.call("blame"))


    def test_a_file_that_changes_during_a_repair(self) -> None:
        self.commit({"a.py" : b"x = 1\r\n", "b.py" : b"y = 1\r\n"})
        self.look()
        self.call("write", "--accept", "all")
        write = Repository.write

        def interrupted(this, name : str, content : bytes) -> None:
            """Save another file in an editor at the wrong moment."""
            write(this, name, content)
            self.put({"b.py" : b"y = 2\r\n"})


        with mock.patch.object(Repository, "write", interrupted):
            text = self.call("repair", "endings", code = 2)
        self.assertIn("b.py changed during the repair", text)
        self.assertEqual(self.disk("a.py"), b"x = 1\r\n")
        self.assertEqual(self.disk("b.py"), b"y = 2\r\n")
        self.assertEqual(self.stored("a.py"), b"x = 1\r\n")


    def test_no_git_setting_changes(self) -> None:
        self.commit({"a.py" : b"x = 1  \r\n"})
        places = [self.home / ".gitconfig", self.root / ".git" / "config"]
        before = [p.read_bytes() if p.exists() else b"" for p in places]
        self.full()
        text = self.call("machine")
        self.assertIn("git config --global core.autocrlf input", text)
        after = [p.read_bytes() if p.exists() else b"" for p in places]
        self.assertEqual(before, after)


    def test_the_mode_of_a_file_stays(self) -> None:
        if sys.platform == "win32":
            self.skipTest("Windows has no executable bit")
        self.put({"run.sh" : b"#!/bin/sh\r\necho 1  \r\n"})
        (self.root / "run.sh").chmod(0o755)
        self.git("add", ".")
        self.git("commit", "-qm", "x")
        self.full()
        self.assertEqual(self.disk("run.sh"), b"#!/bin/sh\necho 1\n")
        self.assertIn(b"100755", self.git("ls-files", "-s", "run.sh"))


class TestEndings(RepositoryTestCase):
    """
    LF everywhere, CRLF for Windows files, and binary data untouched.
    """

    def test_every_kind_of_file(self) -> None:
        self.git("config", "core.autocrlf", "false")
        same = {
            "icon.ico" : b"\x00\x01\r\n\n", "film.ts" : b"G\x00\r\n\r\x00",
            "wide.sql" : "a\r\nb\r\n".encode("utf-16"),
            "fix.patch" : b"-a\r\n+b  \r\n", "lone.py" : b"a = 1\rb = 2\n",
            "twice.py" : b"a = 1\r\r\nb = 2\r\r\n"
        }
        self.commit({
            **same, "a.py" : b"a = 1\r\n", "mixed.py" : b"a = 1\r\nb = 2\n",
            "run.bat" : b"dir\n", "UP.BAT" : b"dir\n",
            "s.ps1" : b"dir\r\n", "k.reg" : b"REGEDIT4\n"
        })
        self.full()
        for name, content in same.items():
            with self.subTest(file = name):
                self.assertEqual(self.stored(name), content)
                self.assertEqual(self.disk(name), content)
        for name in ("a.py", "mixed.py"):
            self.assertNotIn(b"\r", self.stored(name))
            self.assertNotIn(b"\r", self.disk(name))
        for name in ("run.bat", "UP.BAT", "s.ps1", "k.reg"):
            with self.subTest(file = name):
                self.assertNotIn(b"\r", self.stored(name))
                self.assertIn(b"\r\n", self.disk(name))
        self.assertEqual(self.status(), "")


    def test_a_doubled_cr_only_when_named(self) -> None:
        self.commit({"twice.py" : b"a = 1\r\r\nb = 2\r\r\n"})
        self.look()
        self.call("write", "--accept", "all")
        self.assertIn("Nothing", self.call("repair", "endings"))
        self.call("repair", "endings", "--include", "twice.py")
        self.assertEqual(self.stored("twice.py"), b"a = 1\nb = 2\n")


    def test_files_that_the_look_does_not_open(self) -> None:
        settings = b'{\r\n\t"a": 1  \r\n}\r\n'
        self.commit({
            ".vscode/settings.json" : settings,
            ".env.production" : b"A=1  \r\n",
            "big.sql" : b"SELECT 1;  \r\n" * 500_000
        })
        self.assertIn("1 file(s) over 5 MB", self.look())
        self.full(**{"ignore..env.*" : "keep"})
        self.assertEqual(self.stored(".vscode/settings.json"),
                         settings.replace(b"\r", b""))
        self.assertEqual(self.stored(".env.production"), b"A=1  \n")
        self.assertEqual(self.stored("big.sql")[:12], b"SELECT 1;  \n")
        self.call("check")


    def test_a_private_file_with_a_doubled_cr(self) -> None:
        self.commit({"a.py" : b"x = 1\n",
                     ".env.production" : b"A=1\r\nB=2\r\n"})
        self.look(**{"ignore..env.*" : "keep"})
        self.call("write", "--accept", "all")
        self.put({".env.production" : b"A=1\r\r\nB=2\r\n"})
        self.assertIn("holds a doubled CR",
                      self.call("repair", "endings", code = 2))
        self.call("repair", "endings", "--include", ".env.production")
        self.assertEqual(self.disk(".env.production"), b"A=1\nB=2\n")


    def test_present_settings_with_crlf(self) -> None:
        self.commit({
            "a.py" : b"x = 1\r\n", ".gitattributes" : b"*.png binary\r\n",
            ".editorconfig" : b"root = true\r\n\r\n[*.py]\r\n"
            b"indent_size = 4\r\n"
        })
        self.full()
        for name in ("a.py", ".gitattributes", ".editorconfig"):
            self.assertNotIn(b"\r", self.stored(name))
        self.call("check")


    def test_a_file_can_be_left_out(self) -> None:
        self.commit({"a.py" : b"a = 1\r\n", "b.py" : b"b = 1\r\n"})
        self.look()
        self.call("write", "--accept", "all")
        self.call("repair", "endings", "--except", "b.py")
        self.assertEqual(self.stored("a.py"), b"a = 1\n")
        self.assertEqual(self.stored("b.py"), b"b = 1\r\n")


    def test_a_windows_working_copy_is_no_edit(self) -> None:
        self.commit({"a.py" : b"a = 1\nb = 2\n"})
        self.put({"a.py" : b"a = 1\r\nb = 2\r\n"})
        self.full()
        self.assertEqual(self.disk("a.py"), b"a = 1\nb = 2\n")
        self.assertEqual(self.status(), "")


    def test_scripts_in_a_windows_clone(self) -> None:
        self.commit({
            "tools/deep/run" : b"#!/bin/sh\necho 1\n",
            "tools/x.ps1" : b"#!/usr/bin/env pwsh\ndir\n",
            "a b/y.ps1" : b"#!/usr/bin/env pwsh\ndir\n"
        })
        self.full()
        clone = self.root.parent / "clone"
        subprocess.run([
            "git", "clone", "-q", "-c", "core.autocrlf=true",
            str(self.root), str(clone)
        ], check = True)
        for name in ("tools/deep/run", "tools/x.ps1", "a b/y.ps1"):
            with self.subTest(file = name):
                self.assertNotIn(b"\r", (clone / name).read_bytes())


    def test_a_signed_script_is_never_rewritten(self) -> None:
        old = b"dir  \r\n# SIG # Begin signature block\r\n"
        self.commit({"s.ps1" : old})
        self.full()
        self.assertEqual(self.stored("s.ps1"), old)
        self.assertEqual(self.disk("s.ps1"), old)


    def test_exact_folders_keep_their_bytes(self) -> None:
        old = b"a = 1  \r\n"
        self.commit({"tests/fixtures/a.py" : old, "b.py" : b"b = 1\r\n"})
        self.assertIn("[exact]", self.look())
        self.full(exact = "tests/fixtures")
        self.assertEqual(self.stored("tests/fixtures/a.py"), old)
        self.assertEqual(self.stored("b.py"), b"b = 1\n")
        self.assertIn("/tests/fixtures/** -text",
                      self.disk(".gitattributes").decode())


class TestNamedFiles(RepositoryTestCase):
    """
    A file that was left alone is repaired once the user names it.
    """

    def test_include_as_an_answer_and_as_an_option(self) -> None:
        old = b"INSERT INTO t VALUES ('a  \n\tb');\n"
        new = b"INSERT INTO t VALUES ('a\n    b');\n"
        self.commit({"a.sql" : old, "b.sql" : old, "c.sql" : old})
        self.look(include = "a.sql")
        self.call("write", "--accept", "all")
        self.call("repair", "whitespace", "--include", "b.sql")
        self.assertEqual(self.stored("a.sql"), new)
        self.assertEqual(self.stored("b.sql"), new)
        self.assertEqual(self.stored("c.sql"), old)


class TestNotes(RepositoryTestCase):
    """
    What the user has to know before a repair.
    """

    def test_open_work_is_named(self) -> None:
        self.commit({"a.py" : b"a = 1\r\n"})
        self.git("branch", "other")
        self.git("remote", "add", "upstream", "https://example.org/a/b")
        self.assertNotIn("not merged", self.look())
        self.git("checkout", "-q", "other")
        self.commit({"b.py" : b"b = 1\n"})
        self.put({"b.py" : b"b = 2\n"})
        self.git("stash", "-q")
        self.git("checkout", "-q", "main")
        self.git("worktree", "add", "-q", str(self.root.parent / "more"),
                 "other")
        text = self.look()
        for part in ("branch(es) are not merged, for example other",
                     "1 stash(es)", "1 more worktree(s)", "a fork"):
            self.assertIn(part, " ".join(text.split()))


    def test_the_start_is_named(self) -> None:
        head = self.commit({"a.py" : b"a = 1\n"})
        self.look()
        self.assertIn(head[:12], self.call("write", "--accept", "all"))
        self.assertIn("were there already",
                      self.call("write", "--accept", "all"))


    def test_names_that_stop_pre_commit(self) -> None:
        self.commit({"re.py" : b"a = 1\n", "json/__init__.py" : b"",
                     "lib/ast.py" : b"a = 1\n", ".husky/x" : b"x\n"})
        text = " ".join(self.look(
            hooks = "pre-commit", secrets = "no"
        ).split())
        self.assertIn("json/, re.py at the root has the name", text)
        self.assertIn("its hooks stay", text)


    def test_a_text_whose_line_endings_change(self) -> None:
        self.commit({"a.sql" : b"SELECT 'a\r\nb';\r\n",
                     "b.sql" : b"SELECT 1;\r\n"})
        self.look()
        lines = self.call("show", "endings").replace("\n        ", " ")
        self.assertRegex(lines, r"a\.sql \(stores a text")
        self.assertNotRegex(lines, r"b\.sql \(")


    def test_binary_data_marked_as_text(self) -> None:
        self.commit({"x.dat" : b"a\0\r\n", "a.py" : b"a = 1\n"})
        self.commit({".gitattributes" : b"*.dat text\n"})
        self.assertIn("x.dat: holds binary data", self.call(
            "check", code = 1
        ))


class TestExistingRules(RepositoryTestCase):
    """
    What the project has already is kept.
    """

    def test_an_old_rule_keeps_working(self) -> None:
        self.commit({
            ".gitattributes" : b"*.dat -crlf\n*.sh text eol=lf\n",
            "a.py" : b"a = 1\n", "x.dat" : b"a\r\n"
        })
        report = self.look()
        self.assertIn("changes `*.dat -crlf` to `*.dat -text`", report)
        self.assertNotIn("[attributes]", report)
        self.full()
        text = self.disk(".gitattributes").decode()
        self.assertTrue(text.endswith("*.dat -text\n*.sh text eol=lf\n"))
        self.assertEqual(self.stored("x.dat"), b"a\r\n")


    def test_an_old_rule_that_was_dead_is_a_question(self) -> None:

        # ? beside `* text=auto`, git ignores `-crlf` already today
        self.commit({
            ".gitattributes" : b"* text=auto\n*.dat -crlf\n",
            "a.py" : b"a = 1\n", "x.dat" : b"a\r\n"
        })
        self.assertEqual(self.stored("x.dat"), b"a\n")
        self.assertIn("[attributes]", self.look())
        self.full(attributes = "yes")
        text = self.disk(".gitattributes").decode()
        self.assertEqual(text.count("* text=auto"), 1)


    def test_a_changed_rule_is_a_question(self) -> None:
        self.commit({
            ".gitattributes" : b"* -text\n", "a.py" : b"a = 1\r\n"
        })
        self.assertIn("[attributes]", self.look())
        self.look(attributes = "no", repair = "no")
        self.call("write", "--accept", "all")
        self.assertEqual(self.disk(".gitattributes"), b"* -text\n")


    def test_broken_markers_stop_the_run(self) -> None:
        self.commit({
            ".gitattributes" : b"# Created by code-environment-setup: x\n",
            "a.py" : b"a = 1\n"
        })
        self.assertIn("markers", self.call("look", code = 2))


    def test_an_existing_editorconfig_wins(self) -> None:
        self.commit({
            ".editorconfig" : b"root = true\n[*.py]\nindent_style = space\n"
            b"indent_size = 2\n", "a.py" : b"if 1:\n\ta = 1\n"
        })
        self.full()
        text = self.disk(".editorconfig").decode()
        self.assertEqual(text.count("indent_size = 2"), 1)
        self.assertNotIn("indent_size = 4", text.split("# Python")[1])
        self.assertEqual(self.disk("a.py"), b"if 1:\n  a = 1\n")


if __name__ == "__main__":
    unittest.main()
