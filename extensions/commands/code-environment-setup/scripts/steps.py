# -*- encoding: utf-8 -*-

"""
The steps that write: the files, the two repairs, the list for
``git blame``, and the hook. Each one runs only when the user said
yes to it, checks first that nothing changed since the look, stages
exactly its own files, and proves its result. A repair that cannot
reach its end puts every file back.
"""

from __future__ import annotations

import base64
import contextlib
import hashlib
import json
import re
import subprocess

from collections.abc import Iterator
from pathlib import Path

import whitespace

from languages import Catalogue, set_widths
from planner import Plan
from repository import Repository, SetupError
from survey import Survey


class State:
    """
    What one call of the script leaves for the next one. It lives in
    the git folder, so it is never committed and never in the way.

    :type  repository: Repository
    :param repository: The repository.
    """

    def __init__(self, repository : Repository) -> None:
        self.path = repository.git_path("code-environment-setup.json")
        self.answers   : dict[str, str] = {}
        self.offers    : list[dict] = []
        self.languages : dict[str, int | str | None] = {}
        self.commits   : dict[str, str] = {}
        self.files     : dict[str, str] = {}
        self.untidy    : list[str] = []

        if self.path.is_file():
            try:
                saved = json.loads(self.path.read_text("utf-8"))
                for name in self._names():
                    setattr(self, name, saved[name])
            except (ValueError, KeyError):
                pass


    @staticmethod
    def _names() -> tuple[str, ...]:
        """
        Name what is saved.

        :rtype:   tuple[str, ...]
        :returns: The names of the attributes.
        """

        return (
            "answers", "offers", "languages", "commits", "files",
            "untidy"
        )


    def remember(self, plan : Plan) -> None:
        """
        Take over the result of a look. A file to repair is known by
        the object that git holds, so a private or a very large file
        does not have to be opened for it.

        :type  plan: Plan
        :param plan: The plan.
        """

        survey = plan.context.survey
        self.answers = dict(plan.context.answers)
        self.offers  = [
            {
                "path" : one.path, "before" : digest(one.before),
                "content" : base64.b64encode(one.content).decode("ascii")
            } for one in plan.context.offers
        ]
        self.languages = {
            one.key : one.indent for one in plan.context.languages
        }
        self.untidy = sorted(plan.untidy)
        listed = {
            *plan.endings.stored, *plan.endings.disk,
            *plan.endings.odd, *plan.untidy
        }
        self.files = {
            one.path : one.blob for one in survey.entries
            if one.path in listed
        }


    def follow(self, repository : Repository, paths : list[str]) -> None:
        """
        Take over what a step of the run did to files on the list, so
        that the next step does not see it as a change from outside.

        :type  repository: Repository
        :param repository: The repository, after the commit.

        :type  paths: list[str]
        :param paths: The files the step wrote.
        """

        mine = self.files.keys() & set(paths)
        self.files.update({
            one.path : one.blob for one in repository.entries()
            if one.path in mine
        })


    def save(self) -> None:
        """
        Write the state.
        """

        saved = {name : getattr(self, name) for name in self._names()}
        self.path.write_text(
            json.dumps(saved, indent = 1), encoding = "utf-8"
        )


def digest(content : bytes | None) -> str:
    """
    Make a fingerprint of a file.

    :type  content: bytes | None
    :param content: The content, or nothing for a missing file.

    :rtype:   str
    :returns: The fingerprint, empty for a missing file.
    """

    return "" if content is None else hashlib.sha256(content).hexdigest()


def require_ready(
    repository : Repository, allowed : set[str] | None = None
) -> None:
    """
    Stop unless the repository is in a state where a step is safe.

    :type  repository: Repository
    :param repository: The repository.

    :type  allowed: set[str] | None
    :param allowed: Files that may be staged, because an earlier try
        of the same step staged them.

    :raises SetupError: With the reason.
    """

    reason = repository.blocked()
    if reason:
        raise SetupError(f"{reason}; finish it first")

    staged = set(repository.staged()) - (allowed or set())
    if staged:
        raise SetupError(
            f"{len(staged)} file(s) are staged, for example"
            f" {sorted(staged)[0]}; commit or unstage them first"
        )

    edited = set(repository.edited()) - (allowed or set())
    if edited:
        raise SetupError(
            f"{len(edited)} file(s) have uncommitted edits, for example"
            f" {sorted(edited)[0]}; commit or stash them first"
        )


def write_files(
    repository : Repository, state : State, accepted : list[int],
    message : str, skip_hooks : bool = False
) -> list[str]:
    """
    Write the accepted files and commit them.

    :type  repository: Repository
    :param repository: The repository.

    :type  state: State
    :param state: The result of the last look.

    :type  accepted: list[int]
    :param accepted: The numbers of the files, from 1.

    :type  message: str
    :param message: The commit message.

    :type  skip_hooks: bool
    :param skip_hooks: Leave out the hooks of the project.

    :raises SetupError: When a file changed since the look.

    :rtype:   list[str]
    :returns: The paths.
    """

    if not state.offers:
        raise SetupError("nothing is on the list; look first")
    if any(not 1 <= one <= len(state.offers) for one in accepted):
        raise SetupError(f"the list has the numbers 1 to"
                         f" {len(state.offers)}")

    chosen = [state.offers[one - 1] for one in sorted(set(accepted))]
    paths  = [one["path"] for one in chosen]
    require_ready(repository, set(paths))

    todo = []
    for one in chosen:
        place = repository.path(one["path"])
        now   = repository.read(one["path"]) if place.exists() else None
        new   = base64.b64decode(one["content"])
        if now != new:
            if digest(now) != one["before"]:
                raise SetupError(
                    f"{one['path']} changed since the look; look again"
                )
            todo.append((one["path"], new))

    for path, content in todo:
        repository.write(path, content)
    repository.stage(paths)

    if repository.has_commit and repository.staged():
        state.commits["files"] = repository.commit(message, skip_hooks)

    state.follow(repository, paths)
    return paths


def _require_known(
    state : State, survey : Survey, paths : list[str]
) -> None:
    """
    Stop when git holds another version of a file than at the look.

    :type  state: State
    :param state: The result of the last look.

    :type  survey: Survey
    :param survey: The present files.

    :type  paths: list[str]
    :param paths: The files of the step.

    :raises SetupError: With the first file that changed, or that was
        not on the list.
    """

    now = {one.path : one.blob for one in survey.entries}
    for path in paths:
        if state.files.get(path) != now[path]:
            raise SetupError(f"{path} changed since the look; look again")


@contextlib.contextmanager
def _all_or_nothing(
    repository : Repository, paths : list[str]
) -> Iterator[dict[str, bytes]]:
    """
    Put the files and the index back when a repair does not reach its
    end, whatever the reason: a failed proof, a full disk, a hook of
    the project, or a key press.

    :type  repository: Repository
    :param repository: The repository.

    :type  paths: list[str]
    :param paths: The files of the step.

    :raises SetupError: With the reason.

    :rtype:   collections.abc.Iterator[dict[str, bytes]]
    :returns: An empty dictionary. The step enters the old content of
        each file into it before it writes the file.
    """

    old : dict[str, bytes] = {}
    try:
        yield old
    except BaseException as error:
        for path, content in old.items():
            if repository.read(path) != content:
                repository.write(path, content)
        for idx in range(0, len(paths), 100):
            repository.run("reset", "-q", "--", *paths[idx:idx + 100])
        if isinstance(error, (SetupError, OSError)):
            raise SetupError(f"{error}; every file was put back") from None
        raise


def _rewrite(
    repository : Repository, path : str, seen : bytes, new : bytes,
    old : dict[str, bytes]
) -> None:
    """
    Write one file of a repair, unless another program changed it
    since it was read.

    :type  repository: Repository
    :param repository: The repository.

    :type  path: str
    :param path: The path.

    :type  seen: bytes
    :param seen: The content the repair was worked out from.

    :type  new: bytes
    :param new: The new content.

    :type  old: dict[str, bytes]
    :param old: Where the old content is kept.

    :raises SetupError: When the file changed.
    """

    if repository.read(path) != seen:
        raise SetupError(f"{path} changed during the repair")

    # ? also for a file that is right on disk: a hook may change it
    old[path] = seen
    if new != seen:
        repository.write(path, new)


def _commit_repair(
    repository : Repository, message : str, skip_hooks : bool
) -> str:
    """
    Commit a proven repair, and check that the commit holds exactly
    what was proven. A hook of the project, such as a formatter, can
    change files inside a commit.

    :type  repository: Repository
    :param repository: The repository.

    :type  message: str
    :param message: The commit message.

    :type  skip_hooks: bool
    :param skip_hooks: Leave out the hooks of the project.

    :raises SetupError: When a hook changed something. The commit is
        undone then, and no file on disk is lost by that.

    :rtype:   str
    :returns: The full hash.
    """

    start  = repository.text("rev-parse", "HEAD")
    proven = repository.text("write-tree")
    commit = repository.commit(message, skip_hooks)
    if repository.text("rev-parse", "HEAD^{tree}") != proven:
        repository.run("reset", "-q", start)
        raise SetupError(
            "a hook of the project changed files inside the repair, so its"
            " commit was undone"
        )

    return commit


def repair_endings(
    repository : Repository, state : State, resources : Path,
    message : str, include : list[str], leave : list[str],
    skip_hooks : bool = False
) -> list[str]:
    """
    Convert the line endings of the listed files and commit them.
    For each file it proves that the stored text is the same as
    before once CRLF counts as LF, and that its mode did not change.

    :type  repository: Repository
    :param repository: The repository.

    :type  state: State
    :param state: The result of the last look.

    :type  resources: pathlib.Path
    :param resources: The folder with the records.

    :type  message: str
    :param message: The commit message.

    :type  include: list[str]
    :param include: Files with a lone or doubled CR to repair too.

    :type  leave: list[str]
    :param leave: Files to leave alone.

    :type  skip_hooks: bool
    :param skip_hooks: Leave out the hooks of the project.

    :raises SetupError: When a proof fails, or a hook of the project
        stops or changes the commit; the files are put back.

    :rtype:   list[str]
    :returns: The paths that git now stores differently.
    """

    if not repository.has_commit:
        raise SetupError("make the first commit before a repair")

    require_ready(repository)
    survey = Survey(repository, Catalogue(resources / "languages"))
    rules  = repository.attributes(
        survey.tracked, ["text", "eol", "filter"]
    )
    found  = survey.endings(rules)
    before = {one.path : one for one in survey.entries}
    paths  = [
        path for path in [
            *found.stored, *found.disk,
            *(one for one in found.odd if one in include)
        ] if path not in leave
    ]

    _require_known(state, survey, paths)

    seen, new, expected = {}, {}, {}
    for path in paths:
        seen[path] = text = repository.read(path)
        blob = repository.stored(path)

        # ? the look does not open a private or a very large file
        kind = whitespace.odd_endings(text)
        if kind and path not in include:
            raise SetupError(
                f"{path} holds a {kind}; name it with --include to repair"
                " it, or with --except to leave it alone"
            )
        if kind:
            text = re.sub(rb"\r+\n|\r", b"\n", text)
            blob = re.sub(rb"\r+\n|\r", b"\n", blob)
        new[path] = whitespace.repair_endings(
            text, "crlf" if rules[path].get("eol") == "crlf" else "lf"
        )
        expected[path] = whitespace.to_lf(blob)

    with _all_or_nothing(repository, paths) as old:
        for path in paths:
            _rewrite(repository, path, seen[path], new[path], old)
        repository.stage(paths, renormalize = True)

        after = {one.path : one for one in repository.entries()}
        for path in paths:
            if repository.stored(path) != expected[path] \
                    or after[path].mode != before[path].mode:
                raise SetupError(f"the proof failed for {path}")

        staged = repository.staged()
        if staged:
            state.commits["endings"] = _commit_repair(
                repository, message, skip_hooks
            )

    state.follow(repository, paths)
    return staged


def repair_whitespace(
    repository : Repository, state : State, resources : Path,
    message : str, include : list[str], leave : list[str],
    skip_hooks : bool = False
) -> list[str]:
    """
    Repair tabs, trailing whitespace, and final newlines, and commit
    the files. The proof is :func:`whitespace.only_whitespace` and,
    for Python and JSON, an equal meaning.

    :type  repository: Repository
    :param repository: The repository.

    :type  state: State
    :param state: The result of the last look.

    :type  resources: pathlib.Path
    :param resources: The folder with the records.

    :type  message: str
    :param message: The commit message.

    :type  include: list[str]
    :param include: Files whose text over several lines the user
        wants repaired as well.

    :type  leave: list[str]
    :param leave: Files to leave alone.

    :type  skip_hooks: bool
    :param skip_hooks: Leave out the hooks of the project.

    :raises SetupError: When a proof fails, or a hook of the project
        stops or changes the commit; the files are put back.

    :rtype:   list[str]
    :returns: The changed paths.
    """

    if not repository.has_commit:
        raise SetupError("make the first commit before a repair")

    require_ready(repository)
    catalogue = Catalogue(resources / "languages")
    survey    = Survey(repository, catalogue)

    # ? a private file is on this list only when the look opened it
    survey.settings_allowed = any(
        survey.private(path) for path in state.untidy
    )
    used      = set_widths(
        [one for one in catalogue.languages if one.key in state.languages],
        {k : v for k, v in state.languages.items() if v is not None}
    )
    rules = repository.attributes(
        survey.tracked, ["text", "eol", "filter"]
    )
    found = survey.untidy(used, rules, include)
    paths = sorted(
        path for path, one in found.items()
        if one.content != survey.text(path) and path not in leave
        and path in state.untidy
    )
    _require_known(state, survey, paths)

    for path in paths:
        language = catalogue.of(path)
        width = next(o.width for o in used if o.key == language.key)
        if not whitespace.only_whitespace(
            survey.text(path), found[path].content, width
        ):
            raise SetupError(f"the proof failed for {path}")

    with _all_or_nothing(repository, paths) as old:
        for path in paths:
            _rewrite(
                repository, path, survey.text(path), found[path].content,
                old
            )
        repository.stage(paths)

        for path in paths:
            if whitespace.to_lf(repository.stored(path)) \
                    != whitespace.to_lf(found[path].content):
                raise SetupError(f"git stored something else for {path}")

        staged = repository.staged()
        if staged:
            state.commits["whitespace"] = _commit_repair(
                repository, message, skip_hooks
            )

    state.follow(repository, paths)
    return staged


def list_for_blame(
    repository : Repository, state : State, message : str,
    skip_hooks : bool = False
) -> list[str]:
    """
    Add the repair commits to ``.git-blame-ignore-revs``.

    :type  repository: Repository
    :param repository: The repository.

    :type  state: State
    :param state: The state with the hashes.

    :type  message: str
    :param message: The commit message.

    :type  skip_hooks: bool
    :param skip_hooks: Leave out the hooks of the project.

    :rtype:   list[str]
    :returns: The hashes that were added.
    """

    path  = ".git-blame-ignore-revs"
    require_ready(repository, {path})
    now   = repository.read(path).decode("utf-8").replace("\r\n", "\n")
    names = {
        "endings" : "Line endings only",
        "whitespace" : "Indentation and trailing whitespace only"
    }
    known = [
        (names[key], state.commits[key]) for key in names
        if key in state.commits
    ]
    more = [(title, commit) for title, commit in known if commit not in now]

    # ? a hook of the project may have stopped an earlier try after it
    # ? had written and staged the file
    if not more and path not in repository.staged():
        return []

    text = now or (
        "# Commits that changed only whitespace, for git blame. Never\n"
        "# squash or rebase them: that changes the hashes\n"
    )
    for title, commit in more:
        text += f"\n# {title}\n{commit}\n"

    repository.write(path, text.encode("utf-8"))
    repository.stage([path])
    repository.commit(message, skip_hooks)
    return [commit for _, commit in more or known]


def install_hook(repository : Repository) -> str:
    """
    Install the commit hook in this clone, or say what is in the way.

    :type  repository: Repository
    :param repository: The repository.

    :rtype:   str
    :returns: What happened, or what the user has to do.
    """

    prek  = repository.path("prek.toml").is_file()
    names = ["prek"] if prek else ["pre-commit", "prek"]
    if not prek and not repository.path(
        ".pre-commit-config.yaml"
    ).is_file():
        return "No hook file exists, so there is nothing to install."

    own = repository.text("config", "--get", "core.hooksPath")
    if own:
        return (
            "core.hooksPath is set, so the present hooks stay and nothing"
            " was installed. Add this line to the pre-commit script there:"
            f" {names[0]} run"
        )

    for name in names:
        try:
            program = repository.find_program(name)
        except SetupError:
            continue

        present = repository.git_path("hooks/pre-commit")
        kept = present.is_file() and b"pre-commit" not in \
            present.read_bytes()
        done = subprocess.run(
            [program, "install", "--allow-missing-config"],
            cwd = repository.root, stdin = subprocess.DEVNULL,
            stdout = subprocess.PIPE, stderr = subprocess.STDOUT
        )
        if done.returncode:
            return f"{name} could not install the hook. Run it by hand:" \
                f" {name} install --allow-missing-config"

        extra = (
            " The hook that was there is kept as pre-commit.legacy and"
            " still runs." if kept else ""
        )
        return f"The hook is installed with {name}.{extra}"

    if prek:
        return (
            "prek is not on this machine, so nothing was installed. Run"
            " `uv tool install prek`, then"
            " `prek install --allow-missing-config`."
        )

    return (
        "Neither program is on this machine, so nothing was installed."
        " Choose one. For pre-commit (Python 3.11 or later), run"
        " `pipx install pre-commit`, then"
        " `pre-commit install --allow-missing-config`. For prek, run"
        " `uv tool install prek`, then"
        " `prek install --allow-missing-config`."
    )
