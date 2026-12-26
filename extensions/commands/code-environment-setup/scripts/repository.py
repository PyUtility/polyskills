# -*- encoding: utf-8 -*-

"""
Access to one git repository. Every other module goes through
:class:`Repository`, so the safety rules live in one place: git is
started by its full path, never from inside the repository, a file
is only read or written when it lies inside the repository, and no
git setting is ever changed.

:NOTE: The repository is not trusted. File names are passed to git
    as literal paths, separated by NUL, and never through a shell.
"""

from __future__ import annotations

import os
import re
import stat
import subprocess
import tempfile

from dataclasses import dataclass
from pathlib import Path


class SetupError(Exception):
    """
    A problem the user has to solve before the run can go on. The
    message is safe to print: it never holds a line of a file.
    """


@dataclass(frozen = True)
class Entry:
    """
    One tracked file, with what git knows about its line endings.

    :type  path: str
    :param path: The path in the repository, with forward slashes.

    :type  mode: str
    :param mode: The mode in the index, such as ``100644``.

    :type  blob: str
    :param blob: The object that the index holds.

    :type  index: str
    :param index: The endings in the index: ``lf``, ``crlf``,
        ``mixed``, ``none``, or ``-text`` for binary content.

    :type  worktree: str
    :param worktree: The endings on disk, in the same words, or an
        empty string when the file is missing.
    """

    path     : str
    mode     : str
    blob     : str
    index    : str
    worktree : str


    @property
    def regular(self) -> bool:
        """
        Tell a regular file from a link and from a submodule.

        :rtype:   bool
        :returns: ``True`` for a regular file.
        """

        return self.mode.startswith("100")


class Repository:
    """
    One git repository, found from any folder inside it.

    :type  start: str | pathlib.Path
    :param start: A folder of the repository.

    :raises SetupError: When git is missing or too old, or when the
        folder is not in a git repository.
    """

    def __init__(self, start : str | Path = ".") -> None:
        folder = Path(start).resolve()
        if not folder.is_dir():
            raise SetupError(f"not a folder: {folder}")

        self.root = folder
        self._git = self.find_program("git")

        found = self._start(["rev-parse", "--show-toplevel"], None)
        if found.returncode:
            raise SetupError("this folder is not in a git repository")

        top = found.stdout.decode("utf-8", "surrogateescape")
        self.root = Path(top.rstrip("\r\n")).resolve()

        version = self.text("--version")
        number  = re.search(r"(\d+)\.(\d+)", version)
        if number and tuple(map(int, number.groups())) < (2, 16):
            raise SetupError("git 2.16 or later is needed")


    def find_program(self, name : str) -> str:
        """
        Find a program on the search path without the entries that
        would let the repository supply its own: the current folder,
        a relative path, or a folder inside the repository.

        :type  name: str
        :param name: The name, without an extension.

        :raises SetupError: When it is not installed.

        :rtype:   str
        :returns: The full path.
        """

        top = next(
            (up for up in [self.root, *self.root.parents]
             if (up / ".git").exists()), self.root
        )
        names = [f"{name}.exe"] if os.name == "nt" else [name]
        for part in os.environ.get("PATH", "").split(os.pathsep):
            if not part or not os.path.isabs(part):
                continue

            place = Path(part).resolve()
            if place == top or top in place.parents:
                continue

            for one in names:
                program = Path(part) / one
                if program.is_file() and os.access(program, os.X_OK):
                    return str(program)

        raise SetupError(f"{name} was not found on the search path")


    def _start(
        self, arguments : list[str], data : bytes | None,
        index : Path | None = None
    ) -> subprocess.CompletedProcess:
        """
        Start git without a shell, a pager, a prompt, or a file
        system monitor of the repository.

        :type  arguments: list[str]
        :param arguments: The command and its arguments.

        :type  data: bytes | None
        :param data: The standard input.

        :type  index: pathlib.Path | None
        :param index: Another index file to use, for a trial.

        :rtype:   subprocess.CompletedProcess
        :returns: The finished process, with bytes as output.
        """

        settings = [
            "-c", "core.fsmonitor=false", "-c", "core.quotepath=off",
            "-c", "color.ui=false", "-c", "core.safecrlf=false"
        ]
        environment = {
            **os.environ, "GIT_OPTIONAL_LOCKS" : "0",
            "GIT_TERMINAL_PROMPT" : "0", "GIT_PAGER" : "",
            "LC_ALL" : "C", "GIT_LITERAL_PATHSPECS" : "1"
        }
        if "check-ignore" in arguments:
            # ! it takes paths only, and refuses to run with this one
            del environment["GIT_LITERAL_PATHSPECS"]
        if index is not None:
            environment["GIT_INDEX_FILE"] = str(index)

        return subprocess.run(
            [self._git, *settings, *arguments], cwd = self.root,
            input = data, stdin = None if data is not None
            else subprocess.DEVNULL, env = environment,
            stdout = subprocess.PIPE, stderr = subprocess.PIPE
        )


    def run(
        self, *arguments : str, data : bytes | None = None,
        index : Path | None = None
    ) -> bytes:
        """
        Run git and return what it prints.

        :type  data: bytes | None
        :param data: The standard input.

        :type  index: pathlib.Path | None
        :param index: Another index file to use, for a trial.

        :raises SetupError: When git reports an error.

        :rtype:   bytes
        :returns: The standard output.
        """

        done = self._start(list(arguments), data, index)
        if done.returncode:
            reason = done.stderr.decode("utf-8", "replace").strip()
            first  = reason.splitlines()[0] if reason else "no reason"
            if arguments[0] == "commit":
                # ! a hook of the project may print lines of a file
                first = "a hook of the project stopped it, or git has" \
                    " no user name and email"
            raise SetupError(f"git {arguments[0]} failed: {first}")

        return done.stdout


    def ok(self, *arguments : str) -> bool:
        """
        Run git for its answer only.

        :rtype:   bool
        :returns: ``True`` when git ends without an error.
        """

        return self._start(list(arguments), None).returncode == 0


    def text(self, *arguments : str) -> str:
        """
        Run git and return its output as one trimmed string.

        :rtype:   str
        :returns: The output, or an empty string after an error.
        """

        done = self._start(list(arguments), None)
        if done.returncode:
            return ""

        return done.stdout.decode("utf-8", "surrogateescape").strip()


    def paths(self, *arguments : str, **options) -> list[str]:
        """
        Run a git command that prints paths separated by NUL.

        :rtype:   list[str]
        :returns: The paths, in the order git prints them.
        """

        found = self.run(*arguments, **options)
        return [os.fsdecode(part) for part in found.split(b"\0") if part]


    @property
    def has_commit(self) -> bool:
        """
        Tell a repository with history from an empty one.

        :rtype:   bool
        :returns: ``True`` when ``HEAD`` names a commit.
        """

        return self.ok("rev-parse", "--verify", "-q", "HEAD^{commit}")


    def git_path(self, name : str) -> Path:
        """
        Find a file in the git folder, also in a linked worktree.

        :type  name: str
        :param name: The name under the git folder.

        :rtype:   pathlib.Path
        :returns: The full path.
        """

        return self.root / self.text("rev-parse", "--git-path", name)


    def entries(self) -> list[Entry]:
        """
        List every tracked file with its mode and line endings.

        :raises SetupError: When a merge left a file unresolved.

        :rtype:   list[Entry]
        :returns: The files, sorted by path.
        """

        modes : dict[str, tuple[str, str]] = {}
        for line in self.paths("ls-files", "-s", "-z"):
            head, path = line.split("\t", 1)
            mode, blob, stage = head.split(" ")
            if stage != "0":
                raise SetupError("a merge is not finished")
            modes[path] = (mode, blob)

        found = []
        for line in self.paths("ls-files", "--eol", "-z"):
            head, path = line.split("\t", 1)
            index, worktree = head.split()[:2]
            if path in modes:
                found.append(Entry(
                    path, *modes[path], index[2:], worktree[2:]
                ))

        return sorted(found, key = lambda entry : entry.path)


    def untracked(self) -> list[str]:
        """
        List the new files that no ignore rule hides.

        :rtype:   list[str]
        :returns: The paths.
        """

        return self.paths("ls-files", "-o", "--exclude-standard", "-z")


    def staged(self) -> list[str]:
        """
        List the files with staged changes. Before the first commit,
        everything is staged, so nothing is listed.

        :rtype:   list[str]
        :returns: The paths.
        """

        if not self.has_commit:
            return []

        return self.paths("diff", "--cached", "--name-only", "-z")


    def edited(self) -> list[str]:
        """
        List the files whose content on disk differs from the index
        in more than its line endings. A file that a Windows tool
        saved with CRLF is not an edit.

        :rtype:   list[str]
        :returns: The paths, missing files included.
        """

        changed = []
        for entry in self.entries():
            if not entry.regular:
                continue
            if not self.path(entry.path).is_file():
                changed.append(entry.path)

        listed = self.paths("diff-files", "--name-only", "-z")
        for path in listed:
            if path in changed or not self.path(path).is_file():
                continue

            disk   = self.read(path).replace(b"\r", b"")
            stored = self.stored(path).replace(b"\r", b"")
            if disk != stored:
                changed.append(path)

        return sorted(set(changed))


    def blocked(self) -> str:
        """
        Find the operation that makes a repair unsafe right now.

        :rtype:   str
        :returns: What is in progress, or an empty string.
        """

        states = {
            "MERGE_HEAD" : "a merge", "rebase-merge" : "a rebase",
            "rebase-apply" : "a rebase", "REVERT_HEAD" : "a revert",
            "CHERRY_PICK_HEAD" : "a cherry-pick",
            "BISECT_LOG" : "a bisect"
        }
        for name, title in states.items():
            if self.git_path(name).exists():
                return f"{title} is in progress"

        if self.text("config", "--bool", "core.sparseCheckout") == "true":
            return "this is a sparse checkout"

        return ""


    def open_work(self) -> list[str]:
        """
        Name the work that a repair makes harder to merge.

        :rtype:   list[str]
        :returns: One line for branches, stashes, worktrees, and the
            original project of a fork, where there are any.
        """

        if not self.has_commit:
            return []

        found = []
        names = [
            one for one in self.text(
                "for-each-ref", "--no-merged", "HEAD",
                "--format=%(refname:short)", "refs/heads", "refs/remotes"
            ).splitlines() if one
        ]
        if names:
            found.append(f"{len(names)} branch(es) are not merged, for"
                         f" example {names[0]}")

        stashes = len(self.text("stash", "list").splitlines())
        if stashes:
            found.append(f"{stashes} stash(es) hold parked changes")

        trees = self.text("worktree", "list", "--porcelain")
        more  = trees.count("worktree ") - 1
        if more > 0:
            found.append(f"{more} more worktree(s) share this repository")

        if "upstream" in self.text("remote").splitlines():
            found.append("this looks like a fork, and later merges from the"
                         " original project will conflict")

        return found


    def attributes(
        self, paths : list[str], names : list[str]
    ) -> dict[str, dict[str, str]]:
        """
        Ask git which attributes apply to each path.

        :type  paths: list[str]
        :param paths: The paths to look up.

        :type  names: list[str]
        :param names: The attributes, such as ``text`` and ``eol``.

        :rtype:   dict[str, dict[str, str]]
        :returns: For each path, the value of each attribute.
        """

        found : dict[str, dict[str, str]] = {p : {} for p in paths}
        if not paths:
            return found

        data  = b"\0".join(os.fsencode(p) for p in paths) + b"\0"
        parts = self.run(
            "check-attr", "-z", "--stdin", *names, data = data
        ).split(b"\0")
        for idx in range(0, len(parts) - 2, 3):
            path, name, value = map(os.fsdecode, parts[idx:idx + 3])
            found[path][name] = value

        return found


    def attributes_with(
        self, content : bytes, paths : list[str], names : list[str]
    ) -> dict[str, dict[str, str]]:
        """
        Ask which attributes would apply with another
        ``.gitattributes`` at the root. The answer comes from an
        empty trial repository in a temporary folder, so nothing in
        this repository changes. Files with the same name in
        subfolders are copied along, because they win over the root.

        :type  content: bytes
        :param content: The proposed file at the root.

        :type  paths: list[str]
        :param paths: The paths to look up.

        :type  names: list[str]
        :param names: The attributes to look up.

        :rtype:   dict[str, dict[str, str]]
        :returns: For each path, the value of each attribute.
        """

        with tempfile.TemporaryDirectory() as folder:
            place = Path(folder)
            subprocess.run(
                [self._git, "init", "-q", folder], check = True,
                stdout = subprocess.DEVNULL, stderr = subprocess.DEVNULL
            )
            (place / ".gitattributes").write_bytes(content)
            for path in paths:
                if path.endswith("/.gitattributes") and self.safe(path):
                    target = place / path
                    target.parent.mkdir(parents = True, exist_ok = True)
                    target.write_bytes(self.read(path))

            own = self.git_path("info/attributes")
            if own.is_file():
                (place / ".git" / "info").mkdir(exist_ok = True)
                (place / ".git" / "info" / "attributes").write_bytes(
                    own.read_bytes()
                )

            trial = Repository(folder)
            return trial.attributes(paths, names)


    def ignored_by(
        self, rules : str, paths : list[str]
    ) -> dict[str, str]:
        """
        Ask git which ignore rule hides each path, with extra rules
        from a temporary file.

        :type  rules: str
        :param rules: The content of an ignore file.

        :type  paths: list[str]
        :param paths: The paths to look up, tracked files included.

        :raises SetupError: When git cannot answer.

        :rtype:   dict[str, str]
        :returns: The rule per hidden path.
        """

        if not paths:
            return {}

        with tempfile.TemporaryDirectory() as folder:
            place = Path(folder) / "rules"
            place.write_bytes(rules.encode("utf-8", "surrogateescape"))
            data = b"\0".join(
                os.fsencode(f"./{path}") for path in paths
            ) + b"\0"
            done = self._start(
                ["-c", f"core.excludesFile={place}", "check-ignore",
                 "-v", "--no-index", "-z", "--stdin"], data
            )

        # ? 1 only says that no path is hidden
        if done.returncode > 1:
            raise SetupError("git check-ignore failed")

        parts = [os.fsdecode(one) for one in done.stdout.split(b"\0")]
        return {
            parts[idx + 3][2:] : parts[idx + 2]
            for idx in range(0, len(parts) - 3, 4)
            if not parts[idx + 2].startswith("!")
        }


    def remote(self) -> tuple[str, str, str]:
        """
        Read the host, the owner, and the name of the ``origin``
        remote. The rest of the address is dropped at once, because
        it can hold a user name or a token.

        :rtype:   tuple[str, str, str]
        :returns: Three strings, all empty without a known remote.
        """

        address = self.text("config", "--get", "remote.origin.url")
        match = re.match(
            r"^(?:[a-z+]+://)?(?:[^@/]*@)?([\w.-]+)(?::\d+)?[:/]"
            r"(?:.*/)?([\w.-]+)/([\w.-]+?)(?:\.git)?/?$", address
        )
        return match.groups() if match else ("", "", "")


    def path(self, name : str) -> Path:
        """
        Turn a path of the repository into a full path.

        :type  name: str
        :param name: The path, with forward slashes.

        :rtype:   pathlib.Path
        :returns: The full path. The file may be missing.
        """

        return self.root / name


    def safe(self, name : str) -> bool:
        """
        Check that a file lies inside the repository and is not
        reached through a link.

        :type  name: str
        :param name: The path, with forward slashes.

        :rtype:   bool
        :returns: ``True`` when it may be read and written.
        """

        path, here = self.root, Path(name)
        if here.is_absolute() or ".." in here.parts:
            return False

        for part in here.parts:
            path = path / part
            if path.is_symlink():
                return False

        return not path.exists() or path.is_file()


    def read(self, name : str) -> bytes:
        """
        Read a file of the working tree.

        :type  name: str
        :param name: The path, with forward slashes.

        :raises SetupError: When a link leads to the file.

        :rtype:   bytes
        :returns: The content, empty when the file is missing.
        """

        if not self.safe(name):
            raise SetupError(f"a link or folder is in the way: {name}")

        path = self.path(name)
        return path.read_bytes() if path.is_file() else b""


    def stored(self, name : str) -> bytes:
        """
        Read the content that the index holds for a file.

        :type  name: str
        :param name: The path, with forward slashes.

        :rtype:   bytes
        :returns: The stored content.
        """

        return self.run("cat-file", "blob", f":{name}")


    def write(self, name : str, content : bytes) -> None:
        """
        Write a file through a temporary file beside it, and keep the
        mode of the file it replaces.

        :type  name: str
        :param name: The path, with forward slashes.

        :type  content: bytes
        :param content: The whole new content.

        :raises SetupError: When a link leads to the file.
        """

        if not self.safe(name):
            raise SetupError(f"a link or folder is in the way: {name}")

        path = self.path(name)
        path.parent.mkdir(parents = True, exist_ok = True)
        mode = stat.S_IMODE(path.stat().st_mode) if path.exists() else None

        handle, spare = tempfile.mkstemp(dir = path.parent)
        try:
            with os.fdopen(handle, "wb") as file:
                file.write(content)

            if mode is None:
                mask = os.umask(0)
                os.umask(mask)
                mode = 0o666 & ~mask
            os.chmod(spare, mode)
            os.replace(spare, path)
        except BaseException:
            os.unlink(spare)
            raise


    def stage(self, names : list[str], renormalize : bool = False) -> None:
        """
        Stage exactly the named files.

        :type  names: list[str]
        :param names: The paths, with forward slashes.

        :type  renormalize: bool
        :param renormalize: Apply the line ending rules again to
            files that are tracked already.
        """

        options = ["--renormalize"] if renormalize else ["-f"]
        for idx in range(0, len(names), 100):
            self.run("add", *options, "--", *names[idx:idx + 100])


    def commit(self, message : str, skip_hooks : bool = False) -> str:
        """
        Commit what is staged.

        :type  message: str
        :param message: The whole commit message.

        :type  skip_hooks: bool
        :param skip_hooks: Leave out the hooks of the project, only
            after the user agreed.

        :rtype:   str
        :returns: The full hash of the new commit.
        """

        options = ["--no-verify"] if skip_hooks else []
        self.run(
            "commit", "-q", *options, "-F", "-",
            data = message.encode("utf-8")
        )
        return self.text("rev-parse", "HEAD")
