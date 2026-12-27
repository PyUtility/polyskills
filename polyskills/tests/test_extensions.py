# -*- encoding: utf-8 -*-

"""
Validates the files under ``extensions/`` without a network and
without a coding assistant. The checks guard what a loader or a user
would otherwise find the hard way:

  * The frontmatter of every skill, command, and agent: the allowed
    keys, the name rules, the 1,024-character description limit of
    the Agent Skills standard, and no ``---`` inside a value, which
    some loaders read as the end of the frontmatter.
  * Explicit-invoke skills carry both switches, the Claude Code key
    and the Codex ``agents/openai.yaml`` policy.
  * Every relative link resolves inside its own extension folder, so
    an extension installed alone keeps working.
  * Every resource, reference, rule, and script is named somewhere in
    its extension, so none is left behind unused.
  * The copies that two extensions keep of one template, and the
    sentences mirrored from ``.claude/docs/extensions/layout.md``,
    are identical.
  * The two copies of the ``ARCHITECTURE.md`` and ``PRODUCT.md``
    templates share the headings of the layout contract, and neither
    of the two extensions names the other.
  * Every skill and command can be exported for an upload.
  * No em dash or en dash appears outside code, the dash rule of the
    house style.

:NOTE: The checks read files only; they never run an extension.
"""

import re
import unittest

from pathlib import Path
from urllib.parse import unquote

from polyskills.apps.export import convert_document

ROOT       : Path = Path(__file__).resolve().parents[2]
EXTENSIONS : Path = ROOT / "extensions"
LAYOUT     : Path = ROOT / ".claude" / "docs" / "extensions" / "layout.md"

# ? the six Agent Skills fields, plus the two documented Claude Code
# ? keys that every other tool ignores
SKILL_KEYS : frozenset[str] = frozenset({
    "name", "description", "license", "compatibility", "metadata",
    "allowed-tools", "disable-model-invocation", "argument-hint"
})

AGENT_KEYS : frozenset[str] = frozenset({
    "name", "description", "tools", "model", "color"
})

DESCRIPTION_LIMIT : int = 1024
NAME_LIMIT        : int = 64

NAME_RE   : re.Pattern[str] = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
LINK_RE   : re.Pattern[str] = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
FENCE_RE  : re.Pattern[str] = re.compile(
    r"^\s*```.*?^\s*```", re.M | re.S
)
INLINE_RE : re.Pattern[str] = re.compile(r"`+[^`\n]*`+")
DASHES    : tuple[str, ...] = ("—", "–")

# ? folders whose files must be named somewhere in their extension
SUPPORT_DIRS : tuple[str, ...] = (
    "resources", "references", "reference", "rules", "scripts"
)

# ? one template kept by two extensions, owner first, copy second
MIRRORED_TEMPLATES : tuple[tuple[str, str], ...] = (
    (
        "skills/make-adr/resources/README.md.template",
        "commands/vendor-agnostic/resources/docs/decisions/"
        "README.md.template"
    ),
    (
        "skills/make-adr/resources/XXXXX-imperative-title.md.template",
        "commands/vendor-agnostic/resources/docs/decisions/"
        "XXXXX-imperative-title.md.template"
    ),
    (
        "skills/python-code-format/resources/.flake8.template",
        "commands/code-environment-setup/resources/linters/"
        ".flake8.template"
    ),
    (
        "skills/python-code-format/resources/mypy.ini.template",
        "commands/code-environment-setup/resources/linters/"
        "mypy.ini.template"
    ),
)


def read(path : Path) -> str:
    """
    Read a text file as UTF-8 with universal newlines, so a file with
    CRLF line endings reads the same as one with LF line endings.

    :type  path: pathlib.Path
    :param path: The file to read.

    :rtype:   str
    :returns: The text of the file.
    """

    return path.read_text(encoding = "utf-8")


def frontmatter(text : str) -> tuple[str, dict[str, str]]:
    """
    Split the YAML frontmatter off a Markdown file and parse its
    top-level keys. A folded (``>-``, ``>``) or literal (``|``) block
    is joined into one line, which is enough for the plain scalar
    values that skills and agents use.

    :type  text: str
    :param text: The text of a ``SKILL.md`` or an agent file.

    :rtype:   tuple[str, dict[str, str]]
    :returns: The raw frontmatter block, and its keys with values.
        Both are empty when the file has no frontmatter.
    """

    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return "", {}

    try:
        end = lines.index("---", 1)
    except ValueError:
        return "", {}

    block, values, key = lines[1:end], {}, ""
    for line in block:
        match = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if match:
            key, value = match.groups()
            values[key] = "" if value in (">-", ">", "|", "|-") else value
        elif key and line.startswith(" "):
            values[key] = f"{values[key]} {line.strip()}".strip()

    clean = {
        key : value.strip().strip("\"'") for key, value in values.items()
    }
    return "\n".join(block), clean


def extension_roots() -> list[Path]:
    """
    List the folder of every extension: one per skill and command, one
    per agent suite, and one per hook.

    :rtype:   list[pathlib.Path]
    :returns: The extension folders, sorted by path.
    """

    kinds = ("skills", "commands", "agents", "hooks")
    return sorted(
        path for kind in kinds for path in (EXTENSIONS / kind).iterdir()
        if path.is_dir() and path.name != "__pycache__"
    )


def skill_files() -> list[Path]:
    """
    List the ``SKILL.md`` of every skill and every command.

    :rtype:   list[pathlib.Path]
    :returns: The ``SKILL.md`` files, sorted by path.
    """

    return sorted(
        list((EXTENSIONS / "skills").glob("*/SKILL.md"))
        + list((EXTENSIONS / "commands").glob("*/SKILL.md"))
    )


def agent_files() -> list[Path]:
    """
    List every agent definition of the agent suites.

    :rtype:   list[pathlib.Path]
    :returns: The agent files, sorted by path.
    """

    return sorted((EXTENSIONS / "agents").glob("*/*.md"))


def without_code(text : str) -> str:
    """
    Remove fenced code blocks and inline code spans from Markdown, so
    a check sees only the prose and the links.

    :type  text: str
    :param text: Markdown text.

    :rtype:   str
    :returns: The text without any code.
    """

    return INLINE_RE.sub("", FENCE_RE.sub("", text))


def squash(text : str) -> str:
    """
    Collapse every run of whitespace into one space, so a sentence
    compares equal however its lines were wrapped.

    :type  text: str
    :param text: Any text.

    :rtype:   str
    :returns: The text on one line.
    """

    return re.sub(r"\s+", " ", text).strip()


class TestFrontmatter(unittest.TestCase):
    """
    Checks the frontmatter of skills, commands, and agents against the
    Agent Skills standard and the keys each tool documents.
    """

    def test_skill_frontmatter(self) -> None:
        """
        A skill or command names its folder, uses only standard or
        documented keys, and keeps its description within the limit.
        """

        for path in skill_files():
            with self.subTest(skill = path.parent.name):
                block, values = frontmatter(read(path))
                self.assertTrue(values, "no frontmatter")
                self.assertEqual(values.get("name"), path.parent.name)
                self.assertRegex(values["name"], NAME_RE)
                self.assertLessEqual(len(values["name"]), NAME_LIMIT)

                description = values.get("description", "")
                self.assertTrue(description, "empty description")
                self.assertLessEqual(len(description), DESCRIPTION_LIMIT)
                self.assertNotIn("---", block)
                self.assertLessEqual(set(values), SKILL_KEYS)


    def test_every_extension_can_be_exported(self) -> None:
        """
        The converted ``SKILL.md`` holds only the standard keys, keeps
        its body, and carries the ``argument-hint`` as ``usage``.
        """

        standard = SKILL_KEYS - {
            "disable-model-invocation", "argument-hint"
        }
        for path in skill_files():
            with self.subTest(skill = path.parent.name):
                source = read(path)
                text, _ = convert_document(source, path.parent.name)
                block, values = frontmatter(text)
                self.assertLessEqual(set(values), standard)
                self.assertEqual(
                    text.split("\n---\n", 1)[1],
                    source.split("\n---\n", 1)[1]
                )

                hint = frontmatter(source)[1].get("argument-hint")
                if hint:
                    self.assertIn(f'  usage: "{hint}"', block)


    def test_explicit_invoke_switches(self) -> None:
        """
        A Codex policy file that stops implicit invocation goes with
        the Claude Code key, and the key goes with the policy file
        unless the skill declares that it needs Claude Code.
        """

        for path in skill_files():
            with self.subTest(skill = path.parent.name):
                _, values = frontmatter(read(path))
                policy = path.parent / "agents" / "openai.yaml"

                claude = values.get("disable-model-invocation") == "true"
                codex = policy.is_file() and bool(re.search(
                    r"allow_implicit_invocation:\s*false", read(policy)
                ))
                only_claude = "claude code" in values.get(
                    "compatibility", ""
                ).lower()

                if codex:
                    self.assertTrue(claude, "policy file without the key")
                if claude and not only_claude:
                    self.assertTrue(codex, "key without the policy file")


    def test_agent_frontmatter(self) -> None:
        """
        An agent is named after its file, uses only the keys Claude
        Code reads, has a unique name, and never claims every change.
        """

        names : dict[str, Path] = {}
        for path in agent_files():
            with self.subTest(agent = path.name):
                block, values = frontmatter(read(path))
                self.assertTrue(values, "no frontmatter")
                self.assertEqual(values.get("name"), path.stem)
                self.assertNotIn(values["name"], names)
                names[values["name"]] = path

                description = values.get("description", "")
                self.assertTrue(description, "empty description")
                self.assertLessEqual(len(description), DESCRIPTION_LIMIT)
                self.assertNotIn("---", block)
                self.assertNotIn("MUST BE USED", description)
                self.assertLessEqual(set(values), AGENT_KEYS)


class TestSelfContained(unittest.TestCase):
    """
    Checks that every extension holds what it links and links only
    what it holds.
    """

    def test_links_stay_inside_the_extension(self) -> None:
        """
        A relative link in a Markdown file resolves to a file or folder
        inside the extension that holds it, or inside its kind folder
        for the ``README.md`` index of a kind.
        """

        indexes = [
            (path, path.parent)
            for path in EXTENSIONS.glob("*/README.md")
        ]
        members = [
            (path, root)
            for root in extension_roots()
            for path in root.rglob("*.md")
        ]

        for path, root in indexes + members:
            for target in LINK_RE.findall(without_code(read(path))):
                if re.match(r"^(https?:|mailto:|#)", target):
                    continue
                if any(mark in target for mark in "{}<>"):
                    continue

                relative = unquote(target.split("#", 1)[0])
                resolved = (path.parent / relative).resolve()
                with self.subTest(file = str(path), link = target):
                    self.assertTrue(resolved.exists(), "missing target")
                    self.assertTrue(
                        resolved.is_relative_to(root.resolve()),
                        "link leaves the extension folder"
                    )


    def test_no_unused_support_file(self) -> None:
        """
        Every file in a support folder of a skill or command is named,
        by its file name or its folder path, in another file of the
        same extension.
        """

        roots = sorted(
            path.parent for path in skill_files()
        )
        for root in roots:
            texts = {
                path : read(path)
                for path in root.rglob("*")
                if path.is_file() and path.suffix != ".pyc"
                and path.name != ".DS_Store"
            }

            for folder in SUPPORT_DIRS:
                for path in sorted((root / folder).rglob("*")):
                    if path not in texts:
                        continue

                    parent = path.parent.relative_to(root).as_posix()
                    named = any(
                        path.name in text or f"{parent}/" in text
                        for other, text in texts.items() if other != path
                    )
                    with self.subTest(file = str(path.relative_to(root))):
                        self.assertTrue(named, "named nowhere")


class TestMirrors(unittest.TestCase):
    """
    Checks the text that two or more extensions keep in identical
    copies, so the shared layout stays in sync.
    """

    def test_mirrored_templates_are_identical(self) -> None:
        """
        The decision templates of ``/vendor-agnostic`` are byte-for-byte
        copies of the ``make-adr`` templates, and the two Python
        templates of ``/code-environment-setup`` of those of
        ``python-code-format``.
        """

        for owner, copy in MIRRORED_TEMPLATES:
            with self.subTest(template = Path(owner).name):
                self.assertEqual(
                    (EXTENSIONS / owner).read_bytes(),
                    (EXTENSIONS / copy).read_bytes()
                )


    def test_mirrored_sentences(self) -> None:
        """
        Each sentence of the layout contract stands word for word in
        every file the contract lists for it.
        """

        text = read(LAYOUT).split("## Mirrored Sentences", 1)[1]
        text = text.split("\n## ", 1)[0]
        sections = re.split(r"^### ", text, flags = re.M)[1:]
        self.assertTrue(sections, "the contract lists no sentence")

        for section in sections:
            title = section.split("\n", 1)[0].strip()
            sentence = re.search(r"```text\n(.*?)\n```", section, re.S)
            files = re.findall(r"^\s*\*\s+`([^`]+)`", section, re.M)
            self.assertTrue(sentence and files, f"malformed: {title}")

            for name in files:
                expected = squash(sentence.group(1))
                with self.subTest(sentence = title, file = name):
                    self.assertIn(expected, squash(read(ROOT / name)))


    def test_shared_headings(self) -> None:
        """
        Both copies of a shared page template hold the headings of the
        contract in its order. A heading that the contract gives to one
        extension only is absent from the other copy.
        """

        text = read(LAYOUT).split("## Shared Headings", 1)[1]
        text = re.split(r"^## ", text, flags = re.M)[0]
        sections = re.split(r"^### ", text, flags = re.M)[1:]
        self.assertTrue(sections, "the contract lists no template")

        for section in sections:
            title = section.split("\n", 1)[0].strip()
            copies = re.findall(r"`(extensions/[^`]+\.template)`", section)
            rows = re.findall(
                r"^\s*\d+\. `(#+ [^`]+)`(?:, only in `/?([^`]+)`)?$",
                section, re.M
            )
            self.assertEqual(len(copies), 2, f"malformed: {title}")
            self.assertTrue(rows, f"malformed: {title}")

            for name in copies:
                owner = name.split("/")[2]
                expected = [
                    head for head, only in rows if only in ("", owner)
                ]
                found = re.findall(
                    r"^#{2,} .+$", read(ROOT / name), re.M
                )
                with self.subTest(page = title, extension = owner):
                    self.assertEqual(found, expected)


    def test_template_owners_do_not_name_each_other(self) -> None:
        """
        ``humanize-text`` and ``/vendor-agnostic`` share headings and
        stay independent, so neither folder names the other.
        """

        pairs = (
            ("skills/humanize-text", "vendor-agnostic"),
            ("commands/vendor-agnostic", "humanize-text"),
        )
        for folder, other in pairs:
            for path in sorted((EXTENSIONS / folder).rglob("*")):
                if not path.is_file() or path.name == ".DS_Store":
                    continue
                with self.subTest(file = str(path), other = other):
                    self.assertNotIn(other, read(path))


    def test_assistant_folders_are_excluded(self) -> None:
        """
        Both ``python-code-format`` lint templates exclude every coding
        assistant folder that the layout contract lists.
        """

        text = read(LAYOUT).split("## Coding Assistant Folders", 1)[1]
        text = text.split("\n## ", 1)[0]
        folders = re.findall(r"`(\.[a-z]+/)`", text)
        self.assertTrue(folders, "the contract lists no folder")

        skill = EXTENSIONS / "skills" / "python-code-format"
        flake8 = read(skill / "resources" / ".flake8.template")
        mypy = read(skill / "resources" / "mypy.ini.template")
        for folder in folders:
            with self.subTest(folder = folder):
                self.assertIn(f"{folder},", flake8)
                self.assertIn(f"^\\{folder}", mypy)


class TestHouseStyle(unittest.TestCase):
    """
    Checks the rules of the house style that a tool can verify.
    """

    def test_no_em_or_en_dash_outside_code(self) -> None:
        """
        No Markdown file or Markdown template uses an em dash or an en
        dash outside code; the rule itself names them in backticks.
        """

        paths = sorted(
            path for path in EXTENSIONS.rglob("*")
            if path.is_file() and path.name.endswith((".md", ".md.template"))
        )
        for path in paths:
            prose = without_code(read(path))
            with self.subTest(file = str(path.relative_to(EXTENSIONS))):
                for dash in DASHES:
                    self.assertNotIn(dash, prose)


if __name__ == "__main__":
    unittest.main()
