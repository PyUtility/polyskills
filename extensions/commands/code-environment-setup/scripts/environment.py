# -*- encoding: utf-8 -*-

"""
Sets up line endings, whitespace rules, and configuration files in a
git repository. It runs from a terminal, or through a coding
assistant that passes the answers of the user on.

.. code-block:: shell

    $ python environment.py run
    $ python environment.py look --set languages=python,sql
    $ python environment.py show 2
    $ python environment.py write --accept all
    $ python environment.py repair endings
    $ python environment.py repair whitespace
    $ python environment.py blame
    $ python environment.py install
    $ python environment.py check
    $ python environment.py machine

``look``, ``show``, ``check``, and ``machine`` change nothing in the
repository. ``run`` asks every question in the terminal and then does
the other steps in their order.

:NOTE: No call changes a git setting or an editor setting, and none
    pushes.
"""

from __future__ import annotations

import argparse
import platform
import re
import sys

from pathlib import Path

import planner
import report
import steps
import vscode

from context import Context
from repository import Repository, SetupError
from steps import State


def resources() -> Path:
    """
    Find the folder with the templates and the language records.

    :raises SetupError: When it is missing.

    :rtype:   pathlib.Path
    :returns: The folder ``resources`` beside ``scripts``.
    """

    folder = Path(__file__).resolve().parent.parent / "resources"
    if not (folder / "languages").is_dir():
        raise SetupError("the folder resources/ of this command is missing")

    return folder


def messages() -> dict[str, str]:
    """
    Give the default commit message of each step.

    :rtype:   dict[str, str]
    :returns: The messages, used when the user gives none.
    """

    return {
        "files" : "Add configuration files for the code environment",
        "endings" : "Normalize line endings\n\nOnly line endings change.",
        "whitespace" : "Repair indentation and trailing whitespace\n\nOnly"
        " tabs at the start of a line, trailing whitespace, and final\n"
        "newlines change.",
        "blame" : "List the repair commits for git blame"
    }


def parse_answers(pairs : list[str]) -> dict[str, str]:
    """
    Read ``key=value`` pairs.

    :type  pairs: list[str]
    :param pairs: What the user or the assistant typed.

    :raises SetupError: When a pair has no equals sign.

    :rtype:   dict[str, str]
    :returns: The answers.
    """

    found = {}
    for pair in pairs:
        # ? a rule of .gitignore in a key never holds an equals sign
        key, sign, value = pair.partition("=")
        if not sign or not key.strip():
            raise SetupError(f"write an answer as key=value: {pair}")
        found[key.strip()] = value.strip()

    return found


def make_plan(
    repository : Repository, state : State, args : argparse.Namespace,
    offline : bool = False
) -> planner.Plan:
    """
    Look at the repository with the answers so far.

    :type  repository: Repository
    :param repository: The repository.

    :type  state: State
    :param state: The answers of earlier calls.

    :type  args: argparse.Namespace
    :param args: The options of this call.

    :type  offline: bool
    :param offline: Do not fetch anything.

    :rtype:   planner.Plan
    :returns: The plan.
    """

    return planner.Planner(
        repository, resources(), state.answers,
        read_env = args.read_env, offline = offline,
        read_settings = args.read_editor_settings
    ).look()


def editor_report(plan : planner.Plan, allowed : bool) -> None:
    """
    Print the check of the VS Code settings, or how to get it.

    :type  plan: planner.Plan
    :param plan: The plan.

    :type  allowed: bool
    :param allowed: The user allowed it to read the settings.
    """

    report.say("\nVS Code settings")
    if allowed:
        for line in vscode.check(plan.context):
            report.say(f"- {line}", 2)
        return

    names = ", ".join(title for title, _ in vscode.files(plan.context))
    report.say(
        "Not opened. With --read-editor-settings, these are read and never"
        f" changed: {names or 'none found'}. To check by hand:", 2
    )
    for line in vscode.manual_list():
        report.say(f"- {line}", 2)


def look(repository : Repository, args : argparse.Namespace) -> int:
    """
    Show what a run would do, and save the list for the next call.

    :type  repository: Repository
    :param repository: The repository.

    :type  args: argparse.Namespace
    :param args: The options of this call.

    :rtype:   int
    :returns: ``0``.
    """

    state = State(repository)
    if args.fresh:
        state.answers = {}
    state.answers.update(parse_answers(args.set))

    plan = make_plan(repository, state, args)
    report.show_plan(plan)
    editor_report(plan, args.read_editor_settings)
    state.remember(plan)
    state.save()

    if plan.context.questions:
        report.say("\nAnswer the open questions and look again. Nothing was"
                   " written.")
    else:
        report.say("\nNothing was written. `show NUMBER` shows a file,"
                   " `write --accept all` or `--accept 1,2` writes them.")
    return 0


def show(repository : Repository, args : argparse.Namespace) -> int:
    """
    Show one file of the list, or the full list of a repair.

    :type  repository: Repository
    :param repository: The repository.

    :type  args: argparse.Namespace
    :param args: The options of this call.

    :raises SetupError: When there is no such number.

    :rtype:   int
    :returns: ``0``.
    """

    plan = make_plan(repository, State(repository), args)
    if args.what in ("endings", "whitespace"):
        report.show_repairs(plan, args.what)
        return 0

    offers = plan.context.offers
    if not args.what.isdigit() or not 1 <= int(args.what) <= len(offers):
        raise SetupError(
            f"show a number from 1 to {len(offers)}, `endings`, or"
            " `whitespace`"
        )
    report.show_offer(offers[int(args.what) - 1])
    return 0


def accepted_numbers(text : str, count : int) -> list[int]:
    """
    Read the numbers after ``--accept``.

    :type  text: str
    :param text: ``all`` or numbers between commas.

    :type  count: int
    :param count: The number of files on the list.

    :raises SetupError: When it is neither.

    :rtype:   list[int]
    :returns: The numbers.
    """

    if text == "all":
        return list(range(1, count + 1))
    if not re.fullmatch(r"\d+(,\d+)*", text):
        raise SetupError("accept `all`, or numbers such as 1,2,5")

    return [int(one) for one in text.split(",")]


def write(repository : Repository, args : argparse.Namespace) -> int:
    """
    Write and commit the accepted files.

    :type  repository: Repository
    :param repository: The repository.

    :type  args: argparse.Namespace
    :param args: The options of this call.

    :raises SetupError: While a question is open.

    :rtype:   int
    :returns: ``0``.
    """

    state = State(repository)
    plan  = make_plan(repository, state, args, offline = True)
    if plan.context.questions:
        names = ", ".join(one.key for one in plan.context.questions)
        raise SetupError(f"open questions: {names}; answer them with look")

    start = repository.text("rev-parse", "-q", "--verify", "HEAD")
    paths = steps.write_files(
        repository, state, accepted_numbers(args.accept, len(state.offers)),
        args.message or messages()["files"], args.skip_hooks
    )
    state.save()
    if not repository.has_commit:
        done = "staged for your first commit"
    elif start == repository.text("rev-parse", "HEAD"):
        done = "were there already"
    else:
        done = f"committed. Before this run, the branch was at {start[:12]}"
    report.say(f"{len(paths)} file(s): {', '.join(paths)}")
    report.say(f"They are {done}")
    return 0


def repair(repository : Repository, args : argparse.Namespace) -> int:
    """
    Run one of the two repairs.

    :type  repository: Repository
    :param repository: The repository.

    :type  args: argparse.Namespace
    :param args: The options of this call.

    :rtype:   int
    :returns: ``0``.
    """

    state = State(repository)
    run = {
        "endings" : steps.repair_endings,
        "whitespace" : steps.repair_whitespace
    }[args.kind]
    named = state.answers.get("include", "").split(",")
    changed = run(
        repository, state, resources(),
        args.message or messages()[args.kind],
        [*args.include, *(one.strip() for one in named if one.strip())],
        getattr(args, "except"), args.skip_hooks
    )
    state.save()
    if changed:
        report.say(f"{len(changed)} file(s) repaired and committed as"
                   f" {state.commits[args.kind][:12]}. Proven: nothing but"
                   " the allowed whitespace changed")
    else:
        report.say("Nothing to repair in git.")
    return 0


def blame(repository : Repository, args : argparse.Namespace) -> int:
    """
    List the repair commits for ``git blame``.

    :type  repository: Repository
    :param repository: The repository.

    :type  args: argparse.Namespace
    :param args: The options of this call.

    :rtype:   int
    :returns: ``0``.
    """

    state = State(repository)
    added = steps.list_for_blame(
        repository, state, args.message or messages()["blame"],
        args.skip_hooks
    )
    if not added:
        report.say("No new repair commit to list.")
        return 0

    number = re.search(r"(\d+)\.(\d+)", repository.text("--version"))
    recent = tuple(map(int, number.groups())) >= (2, 52)
    value  = ":(optional).git-blame-ignore-revs" if recent \
        else ".git-blame-ignore-revs"
    report.say(
        f"{len(added)} commit(s) listed. Never squash or rebase them."
        " GitHub reads the file by itself. For your own git, run:\n"
        f"  git config blame.ignoreRevsFile \"{value}\""
    )
    if not recent:
        report.say("With this git version, `git blame` then fails on a"
                   " branch without the file.")
    return 0


def install(repository : Repository, args : argparse.Namespace) -> int:
    """
    Install the commit hook in this clone.

    :type  repository: Repository
    :param repository: The repository.

    :type  args: argparse.Namespace
    :param args: The options of this call.

    :rtype:   int
    :returns: ``0``.
    """

    report.say(steps.install_hook(repository))
    return 0


def check(repository : Repository, args : argparse.Namespace) -> int:
    """
    Report what is wrong, without a question and without a change.

    :type  repository: Repository
    :param repository: The repository.

    :type  args: argparse.Namespace
    :param args: The options of this call.

    :rtype:   int
    :returns: ``1`` when something is wrong, or ``0``.
    """

    plan = make_plan(repository, State(repository), args, offline = True)
    context, errors = plan.context, []
    for path in plan.endings.stored:
        errors.append(f"{path}: stored with the wrong line endings")
    for path in plan.endings.disk:
        errors.append(f"{path}: wrong line endings on this disk")
    for path in plan.repairable:
        errors.append(f"{path}: tabs, trailing whitespace, or final newline")
    errors += contradictions(plan)

    for line in errors:
        report.say(line)
    if errors:
        report.say()

    missing = [
        ("no " if one.before is None else "incomplete: ") + one.path
        for one in context.offers
    ]
    for line in dict.fromkeys([*missing, *context.notes, *context.manual]):
        report.say(f"note: {line}")
    if args.read_editor_settings:
        editor_report(plan, True)

    report.say(f"{len(errors)} problem(s)" if errors else "No problem found")
    return 1 if errors else 0


def contradictions(plan : planner.Plan) -> list[str]:
    """
    Find rules that work against each other.

    :type  plan: planner.Plan
    :param plan: The plan.

    :rtype:   list[str]
    :returns: One line per contradiction.
    """

    survey, found = plan.context.survey, []
    if survey.has("prek.toml") and survey.has(".pre-commit-config.yaml"):
        found.append(".pre-commit-config.yaml: prek ignores it, because"
                     " prek.toml exists as well")

    for one in survey.entries:
        if one.index == "-text" and b"\0" in survey.text(one.path) \
                and plan.rules.get(one.path, {}).get("text") == "set":
            found.append(f"{one.path}: holds binary data, and a rule in"
                         " .gitattributes marks it as text")

    for path in survey.scripts():
        if plan.rules.get(path, {}).get("eol") == "crlf":
            found.append(f"{path}: starts with #! but is checked out with"
                         " CRLF, so it cannot start on Linux and macOS")

    text = plan.context.current(".editorconfig")
    seen = set()
    for one in survey.regular:
        language = survey.catalogue.of(one.path)
        wanted = plan.rules.get(one.path, {}).get("eol")
        kind = Path(one.path).suffix
        if not text or not language or kind in seen:
            continue
        have = planner.editorconfig.effective(text, one.path)
        have = have.get("end_of_line", "unset")
        if wanted in ("lf", "crlf") and have not in ("unset", wanted):
            seen.add(kind)
            found.append(f"{one.path}: git wants {wanted} and .editorconfig"
                         f" says {have}")

    return found


def machine(repository : Repository, args : argparse.Namespace) -> int:
    """
    Explain the git settings of this machine. It prints the command
    that changes one, and never runs it.

    :type  repository: Repository
    :param repository: The repository.

    :type  args: argparse.Namespace
    :param args: The options of this call.

    :rtype:   int
    :returns: ``0``.
    """

    say, system = report.say, platform.system()
    names = {"Darwin" : "macOS"}
    say(f"Operating system: {names.get(system, system)}")
    for name in ("core.autocrlf", "core.safecrlf", "init.templateDir"):
        places = []
        for place in ("system", "global", "local"):
            value = repository.text("config", f"--{place}", "--get", name)
            if value:
                value = value.replace(str(Path.home()), "~")
                places.append(f"{value} ({place})")
        say(f"{name}: {', '.join(places) or 'not set'}")

    value = repository.text("config", "--get", "core.autocrlf").lower()
    effects = {
        "true" : "git writes CRLF to this disk in repositories without"
        " rules, and stores LF",
        "input" : "git stores LF in repositories without rules, and never"
        " writes CRLF to this disk"
    }
    say("\nIn a repository without a .gitattributes, " + effects.get(
        value, "git stores whatever each tool writes, so CRLF and LF get"
        " mixed"
    ) + ". In a repository with one, its rules win, and this setting"
        " makes no difference.")

    if value != "input":
        back = f"git config --global core.autocrlf {value}" if value \
            else "git config --global --unset core.autocrlf"
        say(
            "\nRecommended for a machine whose repositories use LF. Run it"
            " yourself; this command never does:\n"
            "  git config --global core.autocrlf input\n"
            f"The way back:\n  {back}"
        )
        if system == "Windows":
            say("GitHub recommends `true` for Windows. That gives CRLF on"
                " disk in repositories without rules.")

    say(
        "\nOptional: put the commit hook into every new clone. It replaces a"
        " template folder that is set above:\n"
        "  pre-commit init-templatedir ~/.git-template\n"
        "  git config --global init.templateDir ~/.git-template\n"
        "With prek, the first line is:"
        " prek util init-template-dir ~/.git-template"
    )
    return 0


def run(repository : Repository, args : argparse.Namespace) -> int:
    """
    Do a full run in a terminal: look, ask, write, repair, finish.

    :type  repository: Repository
    :param repository: The repository.

    :type  args: argparse.Namespace
    :param args: The options of this call.

    :raises SetupError: When there is no terminal to ask in.

    :rtype:   int
    :returns: ``0`` at the end, or ``1`` when the user stops.
    """

    if not sys.stdin.isatty():
        raise SetupError("`run` asks questions and needs a terminal; use"
                         " `look` and the steps instead")

    def sure(text : str) -> bool:
        """Ask for a yes; anything else is a no."""
        return input(f"{text} [y/N] ").strip().lower() in ("y", "yes")


    context = Context(planner.Planner(
        repository, resources(), {}, offline = True
    ).survey, resources(), {})
    found = [title for title, _ in vscode.files(context)]
    if found:
        args.read_editor_settings = sure(
            f"May it read, and never change: {', '.join(found)}?"
        )
    if context.survey.has(".env"):
        args.read_env = sure("May it read the names, never the values, in"
                             " .env?")

    state = State(repository)
    state.answers = parse_answers(args.set)
    plan  = make_plan(repository, state, args)
    while plan.context.questions:
        for one in plan.context.questions:
            report.say(f"\n{one.text}")
            tail = f"[{' | '.join(one.options)}]" if one.options else ""
            if one.suggested:
                tail += f" (Enter for {one.suggested})"
            reply = input(f"{tail} > ").strip() or one.suggested
            while not reply or (one.options and reply not in one.options):
                reply = input("Please answer: ").strip()
            state.answers[one.key] = reply
        plan = make_plan(repository, state, args)

    report.show_plan(plan)
    editor_report(plan, args.read_editor_settings)
    state.remember(plan)
    state.save()

    if plan.context.offers:
        reply = input("\nWrite which files? [all | 1,2,5 | none] ").strip()
        if reply in ("", "none"):
            report.say("Nothing was written.")
            return 1
        args.accept = reply
        write(repository, args)

    wanted = state.answers.get("repair", "no")
    if repository.has_commit:
        for kind in ("endings", "whitespace"):
            if wanted == "yes" or wanted == kind:
                if sure(f"\nRepair the {kind} now, in a commit of its own?"):
                    args.kind = kind
                    repair(repository, args)
        blame(repository, args)

    if plan.setup and sure("\nInstall the commit hook in this clone?"):
        install(repository, args)
    return 0


def arguments() -> argparse.ArgumentParser:
    """
    Describe the command line.

    :rtype:   argparse.ArgumentParser
    :returns: The parser.
    """

    parser = argparse.ArgumentParser(
        prog = "environment.py", description = "Set up line endings,"
        " whitespace rules, and configuration files in a git repository."
    )
    shared = argparse.ArgumentParser(add_help = False)
    shared.add_argument("--repository", default = ".", metavar = "FOLDER",
                        help = "a folder of the repository")
    reading = argparse.ArgumentParser(add_help = False)
    reading.add_argument("--read-env", action = "store_true", help = "read"
                         " the names in .env, after the user said yes")
    reading.add_argument("--read-editor-settings", action = "store_true",
                         help = "read the VS Code settings, after the user"
                         " said yes")
    asking = argparse.ArgumentParser(add_help = False)
    asking.add_argument("--set", action = "append", default = [],
                        metavar = "KEY=VALUE", help = "an answer")
    saving = argparse.ArgumentParser(add_help = False)
    saving.add_argument("--message", default = "", help = "the commit"
                        " message")
    saving.add_argument("--skip-hooks", action = "store_true", help =
                        "leave out the hooks of the project for this"
                        " commit, after the user said yes")
    picking = argparse.ArgumentParser(add_help = False)
    picking.add_argument("--include", action = "append", default = [],
                         metavar = "PATH", help = "repair this listed file"
                         " as well")
    picking.add_argument("--except", action = "append", default = [],
                         metavar = "PATH", help = "leave this file alone")

    names = parser.add_subparsers(dest = "command", required = True)
    one = names.add_parser("look", parents = [shared, reading, asking],
                           help = "show what a run would do")
    one.add_argument("--fresh", action = "store_true",
                     help = "forget the earlier answers")
    one = names.add_parser("show", parents = [shared, reading],
                           help = "show one file or a full list")
    one.add_argument("what", help = "a number, endings, or whitespace")
    one = names.add_parser("write", parents = [shared, reading, saving],
                           help = "write and commit accepted files")
    one.add_argument("--accept", required = True, metavar = "all|1,2",
                     help = "the numbers of the files")
    one = names.add_parser("repair", parents = [shared, saving, picking],
                           help = "repair existing files")
    one.add_argument("kind", choices = ("endings", "whitespace"))
    names.add_parser("blame", parents = [shared, saving],
                     help = "list the repair commits for git blame")
    names.add_parser("install", parents = [shared],
                     help = "install the commit hook in this clone")
    names.add_parser("check", parents = [shared, reading],
                     help = "report problems and change nothing")
    names.add_parser("machine", parents = [shared],
                     help = "explain the git settings of this machine")
    names.add_parser(
        "run", parents = [shared, reading, asking, saving, picking],
        help = "ask in this terminal and do every step"
    )
    return parser


def main(given : list[str] | None = None) -> int:
    """
    Run one call.

    :type  given: list[str] | None
    :param given: The arguments, or those of the process.

    :rtype:   int
    :returns: ``0`` for success, ``1`` for problems found by
        ``check``, and ``2`` when a call cannot go on.
    """

    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors = "backslashreplace")

    args  = arguments().parse_args(given)
    calls = {
        "look" : look, "show" : show, "write" : write, "repair" : repair,
        "blame" : blame, "install" : install, "check" : check,
        "machine" : machine, "run" : run
    }
    try:
        return calls[args.command](Repository(args.repository), args)
    except SetupError as error:
        print(f"Stopped: {report.clean(str(error))}", file = sys.stderr)
        return 2
    except (KeyboardInterrupt, EOFError):
        print("\nStopped. Finished steps stay.", file = sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
