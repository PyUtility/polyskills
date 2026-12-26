# -*- encoding: utf-8 -*-

"""
What the tests share: a throwaway git repository, cut off from the
git settings of the machine, and a way to run the command in it.
"""

from __future__ import annotations

import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from pathlib import Path
from unittest import mock

ROOT : Path = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import environment  # noqa: E402


class RepositoryTestCase(unittest.TestCase):
    """
    A test with a repository of its own in a temporary folder.
    """

    def setUp(self) -> None:
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder, ignore_errors = True)

        self.home = Path(folder) / "home"
        self.root = Path(folder) / "project"
        self.home.mkdir()
        self.root.mkdir()

        settings = {
            "HOME" : str(self.home), "USERPROFILE" : str(self.home),
            "APPDATA" : str(self.home / "AppData"),
            "XDG_CONFIG_HOME" : str(self.home / ".config"),
            "GIT_CONFIG_GLOBAL" : str(self.home / ".gitconfig"),
            "GIT_CONFIG_NOSYSTEM" : "1",
            "GIT_AUTHOR_NAME" : "t", "GIT_COMMITTER_NAME" : "t",
            "GIT_AUTHOR_EMAIL" : "t@example.invalid",
            "GIT_COMMITTER_EMAIL" : "t@example.invalid"
        }
        patch = mock.patch.dict(os.environ, settings)
        patch.start()
        self.addCleanup(patch.stop)
        self.git("init", "-q", "-b", "main")


    def git(self, *arguments : str, data : bytes | None = None) -> bytes:
        """
        Run git in the repository, as another tool would.

        :type  data: bytes | None
        :param data: The standard input.

        :rtype:   bytes
        :returns: The standard output.
        """

        done = subprocess.run(
            ["git", *arguments], cwd = self.root, input = data,
            stdout = subprocess.PIPE, stderr = subprocess.PIPE
        )
        self.assertEqual(done.returncode, 0, done.stderr.decode())
        return done.stdout


    def put(self, files : dict[str, bytes | str]) -> None:
        """
        Write files without staging them.

        :type  files: dict[str, bytes | str]
        :param files: The content by path.
        """

        for name, content in files.items():
            path = self.root / name
            path.parent.mkdir(parents = True, exist_ok = True)
            path.write_bytes(
                content if isinstance(content, bytes) else content.encode()
            )


    def commit(self, files : dict[str, bytes | str]) -> str:
        """
        Commit files with exactly the given bytes.

        :type  files: dict[str, bytes | str]
        :param files: The content by path.

        :rtype:   str
        :returns: The hash of the commit.
        """

        self.put(files)
        self.git("add", "-f", "--", *files)
        self.git("commit", "-q", "--no-verify", "-m", "files")
        return self.git("rev-parse", "HEAD").decode().strip()


    def stored(self, name : str) -> bytes:
        """
        Read what git stores for a file.

        :type  name: str
        :param name: The path.

        :rtype:   bytes
        :returns: The content in the index.
        """

        return self.git("cat-file", "blob", f":{name}")


    def disk(self, name : str) -> bytes:
        """
        Read a file on disk.

        :type  name: str
        :param name: The path.

        :rtype:   bytes
        :returns: The content.
        """

        return (self.root / name).read_bytes()


    def status(self) -> str:
        """
        Read the short status, without new files.

        :rtype:   str
        :returns: The output of ``git status``.
        """

        return self.git("status", "--short", "-uno").decode()


    def call(self, *arguments : str, code : int | None = 0) -> str:
        """
        Run the command in the repository.

        :type  code: int | None
        :param code: The expected exit code, or nothing for any.

        :rtype:   str
        :returns: Everything it printed.
        """

        output = io.StringIO()
        with contextlib.redirect_stdout(output), \
                contextlib.redirect_stderr(output):
            result = environment.main([
                arguments[0], "--repository", str(self.root),
                *arguments[1:]
            ])
        if code is not None:
            self.assertEqual(result, code, output.getvalue())

        return output.getvalue()


    def look(self, **answers : str) -> str:
        """
        Look with the usual answers: nothing optional, no network.

        :rtype:   str
        :returns: The report.
        """

        usual = {
            "gitignore" : "no", "hooks" : "none", "windows" : "no",
            "vscode" : "no", "sql" : "none", "hook.all" : "no",
            "repair" : "yes", "skip" : ".python-version,.nvmrc,"
            ".flake8,mypy.ini,.markdownlint-cli2.yaml,.yamllint"
        }
        usual.update({
            key.replace("__", ".").replace("_", "-") : value
            for key, value in answers.items()
        })
        return self.call("look", *(
            part for key, value in usual.items()
            for part in ("--set", f"{key}={value}")
        ))


    def full(self, **answers : str) -> None:
        """
        Run every step except the installation of the hook.
        """

        report = self.look(**answers)
        self.assertNotIn("Open questions", report)
        self.call("write", "--accept", "all")
        self.call("repair", "endings")
        self.call("repair", "whitespace")
        self.call("blame")
