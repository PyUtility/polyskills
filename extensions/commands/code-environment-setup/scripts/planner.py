# -*- encoding: utf-8 -*-

"""
Works out everything a run would do, without doing it: the open
questions, the files to create, and the files to repair. The order
matters, because the generated files count as files in use, and the
hook has to know which files the repair leaves alone.
"""

from __future__ import annotations

import re

from dataclasses import dataclass, field, replace
from pathlib import Path

import attributes
import dotenv
import editorconfig
import extras
import github
import gitignore
import hooks
import linters
import versions
import vscode

from context import Context
from languages import (
    Catalogue, Language, measure_width, set_widths
)
from repository import Repository, SetupError
from survey import Endings, Survey
from templates import plain
from whitespace import Repair


@dataclass
class Plan:
    """
    The result of one look.

    :type  context: Context
    :param context: The questions, the files, and the notes.

    :type  rules: dict[str, dict[str, str]]
    :param rules: The git attributes per file after the run.

    :type  endings: Endings
    :param endings: The files with other line endings.

    :type  untidy: dict[str, Repair]
    :param untidy: The files with whitespace to repair or to list.

    :type  setup: str
    :param setup: The hook setup, or an empty string.
    """

    context : Context
    rules   : dict[str, dict[str, str]] = field(default_factory = dict)
    endings : Endings = field(default_factory = Endings)
    untidy  : dict[str, Repair] = field(default_factory = dict)
    setup   : str = ""


    @property
    def repairable(self) -> list[str]:
        """
        List the files whose whitespace the repair would change.

        :rtype:   list[str]
        :returns: The paths.
        """

        text = self.context.survey.text
        return sorted(
            path for path, one in self.untidy.items()
            if one.content != text(path)
        )


class Planner:
    """
    Looks at a repository and proposes a setup.

    :type  repository: Repository
    :param repository: The repository.

    :type  resources: pathlib.Path
    :param resources: The folder with the templates and the records.

    :type  answers: dict[str, str]
    :param answers: What the user has answered so far.

    :type  read_env: bool
    :param read_env: The user allowed it to open ``.env``.

    :type  offline: bool
    :param offline: Do not fetch anything, for ``check``.

    :type  read_settings: bool
    :param read_settings: The user allowed it to open the settings of
        VS Code.
    """

    def __init__(
        self, repository : Repository, resources : Path,
        answers : dict[str, str], read_env : bool = False,
        offline : bool = False, read_settings : bool = False
    ) -> None:
        self.catalogue = Catalogue(resources / "languages")
        self.survey    = Survey(repository, self.catalogue)
        self.survey.settings_allowed = read_settings
        self.context   = Context(self.survey, resources, answers)
        self.read_env  = read_env
        self.offline   = offline


    def look(self) -> Plan:
        """
        Work out the whole plan.

        :raises SetupError: When an answer or a present file makes it
            impossible to go on.

        :rtype:   Plan
        :returns: The questions, the files, and the repairs.
        """

        context, plan = self.context, Plan(self.context)
        context.languages = self._languages()
        if not context.languages:
            return plan

        context.languages = self._widths(context.languages)
        plan.setup = self._setup()
        parts = self._hook_parts(plan.setup)
        exact = self._exact()

        if not self.offline:
            gitignore.offer(context)
        if context.uses("python"):
            linters.offer_python(context, parts)
        versions.offer(context)
        vscode.offer(context)
        extras.offer(context)

        path = {"prek" : "prek.toml"}.get(
            plan.setup, ".pre-commit-config.yaml"
        )
        repair = context.answer("repair")
        github.offer_dependabot(context, plan.setup)
        github.offer_audit(context)

        # ? a file of this run can be the first one of a language, and
        # ? the settings of a linter are often the first YAML file
        written = [path, ".github/workflows/code-environment.yml"] \
            if plan.setup else []
        self._add_languages(written)
        linters.offer_others(context, parts)
        self._add_languages(written)
        linters.offer_yaml(context, parts)
        self._name_files(written)

        content = self._attributes(exact)
        self._editorconfig(exact)
        paths = [one.path for one in self.survey.entries]
        plan.rules = self.survey.repository.attributes_with(
            content, paths, ["text", "eol", "filter"]
        )
        forced = context.listed("include")
        plan.endings = self.survey.endings(plan.rules)
        plan.untidy  = self.survey.untidy(
            context.languages, plan.rules, forced
        )
        self._repair_question(plan)
        if plan.setup:
            self._hook(plan, path, parts, exact)
            declined = repair in ("no", "endings") and bool(
                plan.repairable or
                (repair == "no" and plan.endings.stored)
            )
            github.offer_check(
                context, plan.setup, "secrets" in parts, declined
            )
        dotenv.offer(context, self.read_env)
        self._notes(plan)
        return plan


    def _languages(self) -> list[Language]:
        """
        Find the languages in use, and ask where that is unclear.

        :raises SetupError: When the user names an unknown language.

        :rtype:   list[Language]
        :returns: The languages, or none while the question is open.
        """

        context = self.context
        named = []
        for name in context.listed("languages"):
            one = self.catalogue.get(name)
            if one is None:
                known = ", ".join(o.key for o in self.catalogue.languages)
                raise SetupError(
                    f"unknown language: {name}. Known: {known}"
                )
            named.append(one.key)

        keys = {one.key for one in self.catalogue.in_use(
            self.survey.visible
        )} | set(named)
        if not keys:
            context.ask(
                "languages", "Which languages will this project use? No"
                " known one was found. Several go with commas between"
                " them."
            )
            return []

        have = {
            re.sub(r"[^a-z]", "", title.lower())
            for title in gitignore.sections(context.current(".gitignore"))
        }
        for one in self.catalogue.languages:
            if one.key not in keys and have & set(one.gitignore) \
                    and context.ask(
                        f"planned.{one.key}", f".gitignore has a section for"
                        f" {one.title}, and no such file exists. Is it"
                        " planned?", ("yes", "no")
                    ) == "yes":
                keys.add(one.key)

        if not keys & {"cmd", "powershell", "windows"} and context.ask(
            "windows", "No Windows scripts were found. Are .bat, .cmd, or"
            " PowerShell files expected? Without the rule, git would check"
            " the first one out with LF, which cmd.exe can misread.",
            ("yes", "no")
        ) == "yes":
            keys |= {"cmd", "powershell"}

        return [
            one for one in self.catalogue.languages if one.key in keys
        ]


    def _name_files(self, paths : list[str]) -> None:
        """
        Leave out the names of tools that the project does not use,
        such as ``.flake8`` where no Python file exists.

        :type  paths: list[str]
        :param paths: The hook file and its workflow, when wanted.
        """

        context = self.context
        used = {
            path.rpartition("/")[2] for path in [
                *self.survey.visible, *paths,
                *(one.path for one in context.offers)
            ]
        }
        context.languages = [
            replace(one, names = tuple(
                name for name in one.names
                if not name.startswith(".") or name in used
            )) for one in context.languages
        ]


    def _add_languages(self, paths : list[str]) -> None:
        """
        Count the files this run would write as files in use.

        :type  paths: list[str]
        :param paths: The hook file and its workflow, when wanted.
        """

        context = self.context
        paths = [*paths, *(one.path for one in context.offers)]
        have = {one.key for one in context.languages}
        more = [
            one for one in self.catalogue.in_use(paths)
            if one.key not in have
        ]
        context.languages = sorted(
            [*context.languages, *self._widths(more)],
            key = lambda one : one.order
        )


    def _widths(self, languages : list[Language]) -> list[Language]:
        """
        Use the indentation of the project: from ``.editorconfig``
        when it says so, or else after a question when most files
        differ from the default.

        :type  languages: list[Language]
        :param languages: The languages with their defaults.

        :rtype:   list[Language]
        :returns: The languages with the widths to use.
        """

        context, widths = self.context, {}
        text = context.current(".editorconfig")
        for one in languages:
            if not isinstance(one.indent, int):
                continue

            have = editorconfig.effective(text, editorconfig.sample(one))
            size = have.get("indent_size", "")
            if have.get("indent_style") == "tab":
                context.notes.append(
                    f".editorconfig asks for tabs in {one.title}; the"
                    " command keeps that and leaves its tabs alone"
                )
                widths[one.key] = "tab"
            elif size.isdigit():
                widths[one.key] = int(size)
            elif one.reader != "markdown":
                files = self.survey.of(one.key)[:200]
                width, share = measure_width(
                    [self.survey.text(path) for path in files]
                )
                if width and width != one.indent and share >= 60:
                    reply = context.ask(
                        f"width.{one.key}", f"{share} percent of the"
                        f" {one.title} files indent with {width} spaces, and"
                        f" the default is {one.indent}. Which width should"
                        " apply?", (str(width), str(one.indent)), str(width)
                    )
                    widths[one.key] = int(reply or width)

        return set_widths(languages, widths)


    def _exact(self) -> list[str]:
        """
        Ask which folders have to keep their exact bytes.

        :rtype:   list[str]
        :returns: The folders the user picked.
        """

        tracked = [
            one for one in self.survey.vendored if any(
                self.survey.inside(path, [one])
                for path in self.survey.tracked
            )
        ]
        found = [*self.survey.exact, *tracked]
        if not found:
            return []

        reply = self.context.ask(
            "exact", "Tests or other projects may need the exact bytes of"
            f" files in: {', '.join(found)}. Which folders should never be"
            " converted? Several go with commas between them; `none` for"
            " none.", suggested = ",".join(tracked) or "none"
        )
        picked = [] if not reply else self.context.listed("exact")
        for one in picked:
            if not self.survey.inside(f"{one}/x", [one]) or not any(
                self.survey.inside(path, [one])
                for path in self.survey.tracked
            ):
                raise SetupError(f"no tracked file lies in: {one}")

        return picked


    def _setup(self) -> str:
        """
        Ask for the hook setup. The two setups never exist together.

        :rtype:   str
        :returns: ``pre-commit``, ``prek``, or an empty string.
        """

        context, survey = self.context, self.survey
        have = "prek" if survey.has("prek.toml") else ""
        if survey.has(".pre-commit-config.yaml"):
            if have:
                context.notes.append(
                    "both .pre-commit-config.yaml and prek.toml exist, and"
                    " prek reads only prek.toml. Keep one of them"
                )
            have = have or "pre-commit"

        reply = context.ask(
            "hooks", "Which commit hook should repair pasted tabs and"
            " spaces before a commit? `pre-commit` writes"
            " .pre-commit-config.yaml, which both programs read, and is"
            " recommended. `prek` writes prek.toml, which only prek reads."
            + (f" The project uses {have} today." if have else ""),
            ("pre-commit", "prek", "none"), have or "pre-commit"
        )
        if reply in ("", "none"):
            return ""
        if have and have != reply:
            context.manual.append(
                f"The project has a hook file for {have}. With both files,"
                " prek reads only prek.toml, so none is written. Move the"
                " present hooks first"
            )
            return ""

        inside = re.search(
            r"(?m)^\[(tool|workspace\.metadata|package\.metadata)\.prek",
            context.current("pyproject.toml")
            + "\n" + context.current("Cargo.toml")
        )
        if inside and reply == "pre-commit":
            context.manual.append(
                "prek is configured in pyproject.toml or Cargo.toml, and a"
                " new .pre-commit-config.yaml would switch that off. Move"
                " it first; no hook file is written"
            )
            return ""

        if reply == "prek" and have != "prek":
            sure = context.ask(
                "prek-confirmed", "prek.toml has gaps: whoever runs"
                " pre-commit gets no hooks at all; a repair, also inside a"
                " docstring or a text over several lines, goes into the"
                " commit without being seen; a UTF-16 file is committed"
                " without a notice; it needs prek 0.6.2, and versions"
                " below 1.0 may change their behaviour; Dependabot does not"
                " update it. Write it anyway?", ("yes", "no"), "no"
            )
            return "prek" if sure == "yes" else ""

        return reply


    def _hook_parts(self, setup : str) -> set[str]:
        """
        Ask for the hooks that are a choice of their own.

        :type  setup: str
        :param setup: The hook setup, or an empty string.

        :rtype:   set[str]
        :returns: ``secrets`` and ``notebooks``, where wanted.
        """

        context, parts = self.context, set()
        if not setup:
            return parts

        if context.ask(
            "secrets", "Add gitleaks, which stops a commit that holds a"
            " password or a key, and a scan of the pushed commits in CI?"
            " Limits: false alarms happen; simple passwords such as"
            " DB_PASSWORD=summer are missed; lock files, SVG, Office, PDF,"
            " and UTF-16 files are skipped; the first run may download Go."
            " GitHub's own push protection is worth switching on as well.",
            ("yes", "no"), "yes"
        ) == "yes":
            parts.add("secrets")
            context.manual.append(
                "To scan the whole history once: gitleaks git --redact"
            )

        books = self._notebooks()
        if books and context.ask(
            "notebooks", f"{len(books)} notebook(s) hold outputs, for"
            f" example {books[0]}. Clear outputs before each commit with"
            " nbstripout? It clears them in your own copy too. Projects"
            " that publish outputs should answer no, or name those"
            " notebooks with --set keep-outputs=PATH,PATH.",
            ("yes", "no")
        ) == "yes":
            parts.add("notebooks")

        return parts


    def _notebooks(self) -> list[str]:
        """
        List the tracked notebooks that hold outputs.

        :rtype:   list[str]
        :returns: The paths.
        """

        filled = re.compile(
            rb"\"outputs\"\s*:\s*\[\s*[^\s\]]|\"execution_count\"\s*:\s*\d"
        )
        return [
            path for path in self.survey.tracked
            if path.endswith(".ipynb") and filled.search(
                self.survey.text(path)
            )
        ]


    def _hook(
        self, plan : Plan, path : str, parts : set[str],
        exact : list[str]
    ) -> None:
        """
        Offer the hook file, or the hooks a present one lacks.

        :type  plan: Plan
        :param plan: The plan so far.

        :type  path: str
        :param path: The name of the file.

        :type  parts: set[str]
        :param parts: The optional hooks.

        :type  exact: list[str]
        :param exact: The folders with exact bytes.
        """

        context = self.context
        context.programs = sorted(parts & {"mypy", "prettier"})
        alone = {name for name, one in plan.untidy.items() if one.left}
        folders = sorted({*self.survey.vendored, *exact})
        files = [
            one for one in sorted({*self.survey.fragile(), *alone})
            if not self.survey.inside(one, folders)
        ]
        new = hooks.build(
            context.resources / "hooks", plan.setup, hooks.HookOptions(
                context.languages, parts, folders, files,
                context.listed("keep-outputs")
            )
        )

        current, notes = context.current(path), []
        if files:
            notes.append(
                f"leaves {len(files)} file(s) alone, because whitespace in"
                f" them is content: {', '.join(files[:5])}"
                + (" and more" if len(files) > 5 else "")
            )
        if current:
            merged, added = hooks.merge(current, new, plan.setup)
            if not added:
                return
            if re.search(r"(?m)^exclude\s*[:=]", current):
                notes.append(
                    "the file has an `exclude` for every hook, which also"
                    " hides files from the new ones, the secret scanner"
                    " included"
                )
            if not merged:
                lines, _ = hooks.missing(current, new, plan.setup)
                context.manual.append(
                    f"{path} has a layout that allows no safe addition."
                    f" Paste this under `repos`:\n{lines}"
                )
                return
            new = merged
            notes.append(f"adds {', '.join(added)}; the rest stays")

        context.offer(
            path, new, "repairs tabs, spaces, and final newlines, and"
            " stops large files, conflict markers, and keys", notes
        )
        context.manual.append(
            "Every clone needs the hook once. A note to paste into"
            " README.md or CONTRIBUTING.md:\n"
            f"  Install the commit hook once in each clone, with"
            f" {plan.setup}:\n  {plan.setup} install"
            " --allow-missing-config"
        )


    def _attributes(self, exact : list[str]) -> bytes:
        """
        Offer ``.gitattributes``.

        :type  exact: list[str]
        :param exact: The folders with exact bytes.

        :rtype:   bytes
        :returns: The content that applies after the run.
        """

        context, survey = self.context, self.survey
        path  = ".gitattributes"
        lines = [
            f"{attributes.escape(one)} text=auto eol=lf"
            for one in survey.of("powershell")
            if survey.text(one).startswith(b"#!")
        ]
        stored = {one.path : one.index for one in survey.entries}
        lines += [
            f"{attributes.escape(one)} -text" for one in survey.signed()
            if stored.get(one) == "crlf"
        ]
        lines += [
            attributes.escape(f"{one}/x")[:-1] + "** -text"
            if not attributes.escape(one).startswith('"')
            else attributes.escape(one)[:-1] + '/**" -text'
            for one in exact
        ]

        current  = survey.repository.read(path)
        proposed = attributes.propose(
            current, context.languages, lines, self.catalogue
        )
        if not context.wants(path):
            return current

        changes = attributes.compare(
            survey.repository, proposed.content, survey.tracked
        ) if current else []
        if changes and context.ask(
            "attributes", f"The new .gitattributes changes the rule of"
            f" {len(changes)} file(s) that have one today, for example"
            f" {'; '.join(changes[:3])}. Is that wanted?", ("yes", "no")
        ) == "no":
            return current

        context.offer(
            path, proposed.content, "stores text with LF and checks it out"
            " with the right ending, whichever tool wrote it",
            proposed.notes
        )
        return proposed.content


    def _editorconfig(self, exact : list[str]) -> None:
        """
        Offer ``.editorconfig``.

        :type  exact: list[str]
        :param exact: The folders with exact bytes.
        """

        context, survey = self.context, self.survey
        singles = {
            one : {"end_of_line" : "lf"} for one in survey.of("powershell")
            if survey.text(one).startswith(b"#!")
        }
        text, notes = editorconfig.propose(
            survey.repository.read(".editorconfig"), context.languages,
            sorted({*survey.vendored, *exact}), singles
        )
        context.offer(
            ".editorconfig", text, "gives every editor the same"
            " indentation, endings, and trimming", notes
        )


    def _repair_question(self, plan : Plan) -> None:
        """
        Ask for the repair when something is wrong.

        :type  plan: Plan
        :param plan: The plan so far.
        """

        stored, disk = plan.endings.stored, plan.endings.disk
        tidy = plan.repairable
        if not stored and not disk and not tidy:
            return

        self.context.ask(
            "repair", f"{len(stored)} file(s) are stored with the wrong"
            f" line endings, {len(disk)} have them only on this disk, and"
            f" {len(tidy)} have tabs or trailing whitespace to repair. The"
            " repair comes after the files, in commits of its own, and"
            " never changes code. `endings` repairs the line endings only."
            " After a no, an old CRLF file changes completely the first"
            " time an editor saves it.", ("yes", "endings", "no"), "yes"
        )


    def _module_names(self) -> list[str]:
        """
        Find files at the root that hide a module ``pre-commit``
        needs, because it starts with the root on its search path.

        :rtype:   list[str]
        :returns: The names of the files and folders.
        """

        needed = set((
            "argparse ast base64 collections concurrent contextlib copy"
            " ctypes dataclasses datetime enum errno functools hashlib"
            " importlib inspect io itertools json logging math"
            " multiprocessing operator os pathlib platform queue random re"
            " selectors shlex shutil signal sqlite3 string struct"
            " subprocess tempfile textwrap threading time token tokenize"
            " traceback types typing urllib uuid warnings weakref yaml"
            " zipfile"
        ).split())
        found = set()
        for path in self.survey.of("python"):
            first, _, rest = path.partition("/")
            if not rest and first.rpartition(".")[0] in needed:
                found.add(first)
            elif rest == "__init__.py" and first in needed:
                found.add(f"{first}/")

        return sorted(found)


    def _notes(self, plan : Plan) -> None:
        """
        Add what the report has to mention and the command never
        changes by itself.

        :type  plan: Plan
        :param plan: The finished plan.
        """

        context, survey = self.context, self.survey
        notes = context.notes
        if plan.endings.stored or plan.repairable:
            notes += [
                f"{line}. Merge or close it before the repair"
                if "fork" not in line else line
                for line in survey.repository.open_work()
            ]
        odd = plan.endings.odd
        if odd:
            notes.append(
                f"{len(odd)} file(s) hold a lone or a doubled CR and are"
                " not converted. Name them with --include to repair them:"
                f" {', '.join(sorted(odd)[:5])}"
            )
        large = survey.large
        if large:
            notes.append(
                f"{len(large)} file(s) over {survey.limit // 1_000_000} MB"
                " are not checked for tabs and trailing whitespace:"
                f" {', '.join(large[:5])}"
            )
        other = survey.not_utf8()
        if other:
            names = ", ".join(sorted(other)[:5])
            notes.append(
                f"{len(other)} text file(s) are not UTF-8, and the secret"
                f" scanner skips the UTF-16 ones: {names}"
            )
        taken = self._module_names() if plan.setup == "pre-commit" else []
        if taken:
            notes.append(
                f"{', '.join(taken)} at the root has the name of a Python"
                " module, and pre-commit cannot start in such a project."
                " Run the same file with prek"
            )
        if survey.path_exists(".husky") or survey.has(
            "lefthook.yml", "lefthook.yaml", ".lefthook.yml"
        ):
            notes.append("Husky or Lefthook is in use, and its hooks stay")

        unknown = self.catalogue.unknown(survey.visible)
        if unknown:
            kinds = ", ".join(f".{one}" for one in list(unknown)[:8])
            notes.append(
                f"file types without a rule of their own: {kinds}. They"
                " get LF and nothing else"
            )

        strange = len(survey.visible) - len(plain(survey.visible))
        if strange:
            notes.append(
                f"{strange} file name(s) hold a quote, a dollar sign, a"
                " backslash, or a control character. The workflows,"
                " .editorconfig, and the linters do not mention them"
            )
        for path in survey.tracked:
            if survey.private(path) and survey.catalogue.of(path):
                notes.append(f"{path} was not opened, so its tabs and"
                             " trailing whitespace are not checked")
            if path.endswith("/.gitattributes"):
                notes.append(f"{path} can override the rules at the root")
            if path.endswith("/.editorconfig") and re.search(
                r"(?mi)^\s*root\s*=\s*true", context.current(path)
            ):
                notes.append(f"{path} switches the .editorconfig at the"
                             " root off for its folder")
        if survey.repository.git_path("info/attributes").is_file():
            notes.append(".git/info/attributes can override the rules")

        hidden = gitignore.still_tracked(survey.repository)
        if hidden:
            context.manual.append(
                f"{len(hidden)} file(s) are ignored but still tracked, for"
                f" example {hidden[0]}. `git rm --cached -- PATH` stops"
                " that, and deletes the file for everyone else on their"
                " next pull. Replace a leaked secret first"
            )

        for name in ("SECURITY.md", "CONTRIBUTING.md"):
            if not survey.has(name, f".github/{name}", f"docs/{name}"):
                notes.append(f"{name} is missing; its content is a decision"
                             " of the project")
        locks = [
            name for name in ("package-lock.json", "pnpm-lock.yaml",
                              "yarn.lock", "bun.lock") if survey.has(name)
        ]
        if len(locks) > 1:
            notes.append(f"competing lock files: {', '.join(locks)}")
        elif not locks and survey.has("package.json"):
            notes.append("package.json has no lock file beside it")

        breaks = sum(len(one.breaks) for one in plan.untidy.values())
        if breaks:
            notes.append(
                f"{breaks} line break(s) in Markdown depend on trailing"
                " spaces and go away with the repair. A backslash at the"
                " end of the line keeps one"
            )
