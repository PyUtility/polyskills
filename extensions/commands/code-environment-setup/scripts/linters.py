# -*- encoding: utf-8 -*-

"""
Offers the configuration of linters. The command writes a file after
a yes, never runs a linter, and never changes code because of one.
Whether a linter also joins the commit hook is a question of its own.
"""

from __future__ import annotations

import re

from pathlib import PurePosixPath

from context import Context
from templates import fill, plain


def _hooked(context : Context, name : str, title : str, files : int) -> bool:
    """
    Ask whether a linter joins the commit hook.

    :type  context: Context
    :param context: The state of the look.

    :type  name: str
    :param name: The name of the linter.

    :type  title: str
    :param title: The name and what it checks.

    :type  files: int
    :param files: The number of files it would check today.

    :rtype:   bool
    :returns: ``True`` after a yes.
    """

    if context.answer("hooks") not in ("pre-commit", "prek"):
        return False
    if context.answer("hook.all") and not context.answer(f"hook.{name}"):
        return context.answer("hook.all") == "yes"

    reason = (
        f"{files} file(s) exist already, and the hook would stop each"
        " commit that touches one with a finding, also in CI" if files
        else "there is no such code yet"
    )
    return context.ask(
        f"hook.{name}", f"Add {title} to the commit hook? It only"
        f" reports. Here {reason}.", ("yes", "no"),
        "no" if files else "yes"
    ) == "yes"


def python_packages(context : Context) -> list[str]:
    """
    Find the packages: folders with an ``__init__.py`` at the root or
    under ``src/``.

    :type  context: Context
    :param context: The state of the look.

    :rtype:   list[str]
    :returns: The paths, without test folders.
    """

    found = set()
    for path in context.survey.named("__init__.py"):
        parts = PurePosixPath(path).parts
        if len(parts) == 2 or (len(parts) == 3 and parts[0] == "src"):
            if parts[-2] not in ("tests", "test", "docs"):
                found.add("/".join(parts[:-1]))

    return sorted(found)


def lowest_python(context : Context) -> str:
    """
    Read the lowest Python version of the project.

    :type  context: Context
    :param context: The state of the look.

    :rtype:   str
    :returns: ``MAJOR.MINOR``, or an empty string.
    """

    match = re.search(
        r"(?m)^requires-python\s*=\s*[\"'][^\"']*>=\s*(\d+\.\d+)",
        context.current("pyproject.toml")
    )
    return match.group(1) if match else ""


def _imports(context : Context, name : str) -> bool:
    """
    Check whether the Python code imports a library.

    :type  context: Context
    :param context: The state of the look.

    :type  name: str
    :param name: The name of the library.

    :rtype:   bool
    :returns: ``True`` when a file does.
    """

    form = re.compile(
        rf"(?m)^\s*(?:from|import)\s+{name}\b".encode("ascii")
    )
    return any(
        form.search(context.survey.text(path))
        for path in context.survey.of("python")
    )


def offer_python(context : Context, parts : set[str]) -> None:
    """
    Offer ``.flake8`` and ``mypy.ini`` in the house style.

    :type  context: Context
    :param context: The state of the look.

    :type  parts: set[str]
    :param parts: The hooks so far. Chosen linters are added.
    """

    survey  = context.survey
    project = context.current("pyproject.toml")
    others  = [
        name for name, on in {
            "Ruff" : "[tool.ruff" in project or survey.has(
                "ruff.toml", ".ruff.toml"
            ),
            "Black" : "[tool.black" in project,
            "Pyright" : "[tool.pyright" in project or survey.has(
                "pyrightconfig.json"
            )
        }.items() if on
    ]
    wanted = {".flake8", "mypy.ini"}
    if "Ruff" in others:
        wanted.discard(".flake8")
        context.notes.append("Ruff is in use, so .flake8 is not offered")
    if others and context.ask(
        "python-linters", f"The project uses {', '.join(others)}. Offer"
        f" {' and '.join(sorted(wanted))} in the house style of this"
        " library as well?", ("yes", "no"), "no"
    ) != "yes":
        return

    package = context.answer("package")
    packages = python_packages(context)
    needed = [name for name in wanted if not survey.has(name)]
    if not package and needed:
        if len(packages) == 1:
            package = packages[0]
        elif context.wants(".flake8") or context.wants("mypy.ini"):
            package = context.ask(
                "package", "Which folder holds the Python package? It is"
                " needed for .flake8 and mypy.ini. Found:"
                f" {', '.join(packages) or 'none'}. Answer a dot for"
                " files at the root."
            )

    count = len(survey.of("python"))
    if ".flake8" in wanted:
        _offer_flake8(context, package)
        if survey.has(".flake8", "tox.ini", "setup.cfg") or package:
            if _hooked(context, "flake8", "flake8 (Python style)", count):
                parts.add("flake8")
    _offer_mypy(context, package, project)
    if survey.has("mypy.ini") or package:
        if _hooked(
            context, "mypy", "mypy (Python types), which needs the"
            " installed project and its active environment", count
        ):
            parts.add("mypy")


def _offer_flake8(context : Context, package : str) -> None:
    """
    Offer ``.flake8``, or list the ignore codes it does not hold.

    :type  context: Context
    :param context: The state of the look.

    :type  package: str
    :param package: The folder of the package.
    """

    template = context.template("linters", ".flake8.template").read_text(
        encoding = "utf-8"
    )
    current = context.current(".flake8")
    if current:
        codes = re.findall(
            r"(?m)^\s+([A-Z]\d+),?$", template.split("extend-ignore")[1]
        )
        have = set(re.findall(r"\b[A-Z]\d{3}\b", re.sub(
            r"(?m)#.*$", "", current
        )))
        lacking = [code for code in codes if code not in have]
        if lacking:
            context.notes.append(
                ".flake8 exists and stays as it is. The house style also"
                f" ignores: {', '.join(lacking)}"
            )
        return

    for name in ("setup.cfg", "tox.ini"):
        if re.search(r"(?m)^\[flake8\]", context.current(name)):
            context.notes.append(
                f"{name} configures flake8, which would ignore a .flake8"
            )
            return
    if not package:
        return

    text = template
    folder = package.rstrip("/")
    if folder == ".":
        text = text.replace("<package>/__init__.py", "__init__.py")
    text = text.replace("<package>", folder)
    extra = plain(context.survey.vendored)
    if extra:
        text = text.replace("<additional-directory>/", ",\n        ".join(
            f"{one}/" for one in extra
        ))
    else:
        text = re.sub(
            r"venv/,\n\n[^\n]*\n\s+<additional-directory>/", "venv/", text
        )

    width = next(
        (one.indent for one in context.languages if one.key == "python"), 4
    )
    if width != 4:
        text = text.replace(
            "    max-line-length = 88\n",
            f"    max-line-length = 88\n\n    # The project indents with"
            f" {width} spaces\n    indent-size = {width}\n"
        )
    context.offer(
        ".flake8", text, "the style check for Python, in the house style"
        " of this library"
    )


def _offer_mypy(context : Context, package : str, project : str) -> None:
    """
    Offer ``mypy.ini``.

    :type  context: Context
    :param context: The state of the look.

    :type  package: str
    :param package: The folder of the package.

    :type  project: str
    :param project: The text of ``pyproject.toml``.
    """

    if context.survey.has("mypy.ini") or not package \
            or not context.wants("mypy.ini"):
        return

    places = {
        "pyproject.toml" : "[tool.mypy" in project,
        "setup.cfg" : re.search(
            r"(?m)^\[mypy", context.current("setup.cfg")
        ), ".mypy.ini" : context.survey.has(".mypy.ini")
    }
    found = [name for name, on in places.items() if on]
    if found:
        context.notes.append(
            f"{found[0]} configures mypy, and a mypy.ini would silently"
            " replace it, so none is offered"
        )
        return

    version = lowest_python(context) or context.ask(
        "python", "Which Python version does the project support at"
        " least, as MAJOR.MINOR?"
    )
    if not re.fullmatch(r"3\.\d+", version):
        return

    text = context.template("linters", "mypy.ini.template").read_text(
        encoding = "utf-8"
    )
    text = text.replace("<x.y>", version).replace("<package>", package)
    extra = plain(context.survey.vendored)
    if extra:
        text = text.replace("| ^<additional-directory>/", "\n            ".join(
            f"| ^{re.escape(one)}/" for one in extra
        ))
    else:
        text = re.sub(
            r"\n\n[^\n]*\n\s+\| \^<additional-directory>/", "", text
        )
    if not _imports(context, "pydantic"):
        text = re.sub(
            r"\n\n    # List a plugin only when[\s\S]*?plugins = "
            r"pydantic\.mypy\n", "\n", text
        )
        text = re.sub(
            r"\n# Settings of the pydantic\.mypy plugin[\s\S]*?"
            r"(?=\n# One section for each)", "", text
        )
    if not _imports(context, "asyncpg"):
        text = re.sub(r"\n# One section for each[\s\S]*\Z", "", text)

    notes = []
    if tuple(map(int, version.split("."))) < (3, 10):
        notes.append(
            f"mypy 2.5 supports Python 3.10 and later, not {version}"
        )
    context.offer(
        "mypy.ini", text, "the type check for Python, in the house style"
        " of this library", notes
    )


def offer_others(context : Context, parts : set[str]) -> None:
    """
    Offer the linters of the other languages.

    :type  context: Context
    :param context: The state of the look.

    :type  parts: set[str]
    :param parts: The hooks so far. Chosen linters are added.
    """

    survey  = context.survey
    skipped = plain([*survey.vendored, *context.listed("exact")])
    ignores = "\n".join(f'  - "{one}/"' for one in skipped)
    ignored = {"ignored"} if skipped else set()

    def configured(*names : str) -> bool:
        """Check for a configuration of the same linter."""
        return survey.has(*names)


    if context.uses("sql") and not configured(".sqlfluff"):
        dialect = context.ask(
            "sql", "Which database is the SQL for? It is needed for the"
            " SQL linter; `none` leaves the linter out.",
            ("postgres", "tsql", "mysql", "none")
        )
        if dialect and dialect != "none":
            context.offer(".sqlfluff", fill(
                context.template("linters", ".sqlfluff.template"),
                {"dialect" : dialect}
            ), "checks the case of keywords and other plain rules in SQL")
    if context.uses("sql") and context.answer("sql") != "none" and _hooked(
        context, "sqlfluff", "SQLFluff (SQL)", len(survey.of("sql"))
    ):
        parts.add("sqlfluff")

    if context.uses("js", "html", "css"):
        package = context.current("package.json")
        other = "eslint" in package or "biome" in package or configured(
            "biome.json", "biome.jsonc", "eslint.config.js",
            "eslint.config.mjs", "eslint.config.ts", ".eslintrc.json",
            ".eslintrc.js", ".eslintrc.cjs", ".eslintrc.yml"
        )
        prettier = '"prettier"' in package or configured(
            ".prettierrc", ".prettierrc.json", ".prettierrc.yaml",
            ".prettierrc.yml", ".prettierrc.js", "prettier.config.js",
            "prettier.config.mjs"
        )
        if "biome" not in package and not prettier:
            context.offer(".prettierrc.json", fill(
                context.template("linters", ".prettierrc.json.template")
            ), "stays empty, so Prettier takes the widths from"
               " .editorconfig")
        if "biome" not in package and not configured(".prettierignore"):
            context.offer(".prettierignore", fill(
                context.template("linters", ".prettierignore.template"),
                {"folders" : "\n".join(f"{one}/" for one in skipped)}
            ), "keeps Prettier away from Markdown and lock files")
        count = len(survey.of("js", "html", "css"))
        if "biome" not in package and _hooked(
            context, "prettier", "Prettier (layout, `--check` only, in the"
            " version of the project)", count
        ):
            parts.add("prettier")

        if context.uses("js") and not other:
            if not configured(".oxlintrc.json"):
                folders = ", ".join(f'"{one}/"' for one in skipped)
                context.offer(".oxlintrc.json", fill(
                    context.template("linters", ".oxlintrc.json.template"),
                    {"ignored" : f',\n  "ignorePatterns": [{folders}]'
                     if folders else ""}
                ), "finds plain mistakes in JavaScript and TypeScript")
            if _hooked(context, "oxlint", "Oxlint (JavaScript mistakes)",
                       len(survey.of("js"))):
                parts.add("oxlint")

    if context.uses("shell"):
        files = [one for one in survey.of("shell")
                 if not one.endswith(".zsh")]
        if _hooked(context, "shellcheck", "ShellCheck (shell scripts, no"
                   " zsh)", len(files)):
            parts.add("shellcheck")

    if context.uses("powershell") and not configured(
        "PSScriptAnalyzerSettings.psd1"
    ):
        context.offer("PSScriptAnalyzerSettings.psd1", fill(context.template(
            "linters", "PSScriptAnalyzerSettings.psd1.template"
        )), "used by editors and CI; no maintained commit hook exists")

    if context.uses("markdown"):
        if not configured(
            ".markdownlint-cli2.yaml", ".markdownlint-cli2.jsonc",
            ".markdownlint.json", ".markdownlint.yaml", ".markdownlint.yml",
            ".markdownlint.jsonc", ".markdownlint-cli2.mjs"
        ):
            context.offer(".markdownlint-cli2.yaml", fill(
                context.template("linters",
                                 ".markdownlint-cli2.yaml.template"),
                {"ignores" : ignores}, ignored
            ), "checks the structure of Markdown files")
        if _hooked(context, "markdownlint", "markdownlint (Markdown)",
                   len(survey.of("markdown"))):
            parts.add("markdownlint")

    flows = [
        path for path in survey.visible
        if path.startswith(".github/workflows/")
    ]
    if flows or survey.repository.remote()[0] == "github.com":
        if _hooked(context, "zizmor", "zizmor (security of GitHub"
                   " workflows)", len(flows)):
            parts.add("zizmor")


def offer_yaml(context : Context, parts : set[str]) -> None:
    """
    Offer the linter for YAML. It comes after every other offer,
    because the files of this run are often the first YAML ones.

    :type  context: Context
    :param context: The state of the look.

    :type  parts: set[str]
    :param parts: The hooks so far. A chosen linter is added.
    """

    survey = context.survey
    if not context.uses("yaml"):
        return

    if not survey.has(".yamllint", ".yamllint.yaml", ".yamllint.yml"):
        width = next(
            one.indent for one in context.languages if one.key == "yaml"
        )
        skipped = plain([*survey.vendored, *context.listed("exact")])
        context.offer(".yamllint", fill(
            context.template("linters", ".yamllint.template"), {
                "ignores" : "\n".join(f'  - "{one}/"' for one in skipped),
                "width" : str(width)
            }, {"ignored"} if skipped else set()
        ), "finds duplicate keys and wrong indentation in YAML")
    if _hooked(context, "yamllint", "yamllint (YAML)",
               len(survey.of("yaml"))):
        parts.add("yamllint")
