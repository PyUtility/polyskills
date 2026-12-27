# -*- encoding: utf-8 -*-

"""
Exports a local skill or command as a ZIP file that claude.ai, the
Skills API, and other strict readers of the Agent Skills format accept.

The Agent Skills standard names six frontmatter keys, and an upload with
any other key is refused. Claude Code reads two more, ``argument-hint``
and ``disable-model-invocation``, and reads them only at the top level,
so no single ``SKILL.md`` serves both. The source therefore keeps the
keys, and the export converts a copy:

  * ``argument-hint`` moves to ``metadata`` under the name ``usage``,
    where every reader accepts it and none acts on it.
  * ``disable-model-invocation`` is dropped with a warning, as an upload
    has no such switch.
  * Any other key stops the export, so that nothing is lost unnoticed.

The limits checked are those of the upload: the name, the description,
the compatibility note, and the size of all files.

:NOTE: The source folder is only read. The ZIP file is written next to
its destination first and moved into place once it is complete.
"""

import os
import re
import json
import tempfile
import zipfile

from pathlib import Path
from dataclasses import dataclass

from polyskills.error.exceptions import ValidationError


@dataclass(frozen = True)
class ExportResult:
    """
    The outcome of :func:`export_extension`.

    :type  path: pathlib.Path
    :param path: The ZIP file that was written.

    :type  files: tuple[str, ...]
    :param files: The names inside the ZIP file, in their order.

    :type  warnings: tuple[str, ...]
    :param warnings: What the uploaded copy can no longer do.
    """

    path     : Path
    files    : tuple[str, ...]
    warnings : tuple[str, ...]


def _split_document(text : str) -> tuple[dict[str, list[str]], str]:
    """
    Split a ``SKILL.md`` into the blocks of its frontmatter and its
    body. A block is the line of a top-level key with the indented
    lines below it, kept as written, so that a value in any YAML style
    survives without a YAML parser.

    :type  text: str
    :param text: The text of the file, with LF line endings.

    :raises ValidationError: If there is no frontmatter, or if it holds
        a repeated key or a line that belongs to no key.

    :rtype:   tuple[dict[str, list[str]], str]
    :returns: The lines of each key in their order, and the text that
        follows the frontmatter.
    """

    match = re.match(r"---\n(.*?)\n---[ \t]*(?:\n|\Z)", text, re.S)
    if match is None:
        raise ValidationError("`SKILL.md` opens with no frontmatter.")

    blocks : dict[str, list[str]] = {}
    key = ""
    for line in match.group(1).split("\n"):
        found = re.match(r"([A-Za-z0-9_-]+):(?:\s|$)", line)
        if found:
            key = found.group(1)
            if key in blocks:
                raise ValidationError(f"The key `{key}` is repeated.")
            blocks[key] = [line]
        elif key and (not line.strip() or line[0] in " \t"):
            blocks[key].append(line)
        elif not line.lstrip().startswith("#"):
            raise ValidationError(
                f"Cannot read this line of the frontmatter: {line!r}"
            )

    return blocks, text[match.end():]


def _plain_value(block : list[str]) -> str:
    """
    Read the value of a frontmatter block as one line of text, with the
    quotes and the marker of a folded or literal block removed.

    :type  block: list[str]
    :param block: The lines of one key, from :func:`_split_document`.

    :rtype:   str
    :returns: The value, with every run of whitespace as one space.
    """

    first = block[0].split(":", 1)[1].strip()
    if re.fullmatch(r"[>|][+-]?\d?", first):
        first = ""

    value = " ".join(" ".join([first, *block[1:]]).split())
    if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'":
        value = value[1:-1]
    return value


def _check_limits(blocks : dict[str, list[str]], folder : str) -> None:
    """
    Check the name, the description, and the compatibility note against
    the limits of an upload.

    :type  blocks: dict[str, list[str]]
    :param blocks: The frontmatter, from :func:`_split_document`.

    :type  folder: str
    :param folder: The name of the extension folder, which the ``name``
        key has to repeat.

    :raises ValidationError: If a value breaks a limit. The message
        lists every problem, so that one run shows all of them.
    """

    values = {key : _plain_value(block) for key, block in blocks.items()}
    name = values.get("name", "")
    description = values.get("description", "")
    problems : list[str] = []

    if name != folder:
        problems.append(f"the name `{name}` is not the folder `{folder}`")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name):
        problems.append("the name is not in lowercase kebab-case")
    if len(name) > 64:
        problems.append("the name is over 64 characters")
    if re.search(r"claude|anthropic", name):
        problems.append("the name holds `claude` or `anthropic`")

    if not description:
        problems.append("the description is empty")
    if len(description) > 1024:
        problems.append(
            f"the description has {len(description)} characters, over 1024"
        )
    if re.search(r"[<>]", description):
        problems.append("the description holds an angle bracket")
    if len(values.get("compatibility", "")) > 500:
        problems.append("the compatibility note is over 500 characters")

    if problems:
        raise ValidationError(
            f"`{folder}` cannot be uploaded: {'; '.join(problems)}."
        )


def _as_metadata(name : str, block : list[str]) -> list[str]:
    """
    Turn the block of a top-level key into an entry of ``metadata``. An
    unquoted value on one line gets quotes, because ``metadata`` holds
    text only and ``[--flag]`` would be read as a list.

    :type  name: str
    :param name: The name of the entry.

    :type  block: list[str]
    :param block: The lines of the key, from :func:`_split_document`.

    :rtype:   list[str]
    :returns: The lines of the entry, indented by two spaces.
    """

    value = block[0].split(":", 1)[1].strip()
    if value and value[0] not in "\"'>|":
        value = json.dumps(value, ensure_ascii = False)

    return [f"  {name}: {value}"] + [
        f"  {line}" if line.strip() else line for line in block[1:]
    ]


def convert_document(text : str, folder : str) -> tuple[str, list[str]]:
    """
    Convert the text of a ``SKILL.md`` so that a strict reader accepts
    its frontmatter. The body stays as it is.

    A key that a marketplace refuses in the future is one more entry in
    ``moved`` or ``dropped`` below.

    :type  text: str
    :param text: The text of the file, with LF line endings.

    :type  folder: str
    :param folder: The name of the extension folder.

    :raises ValidationError: If the frontmatter cannot be read, holds an
        unknown key, or breaks a limit of an upload.

    :rtype:   tuple[str, list[str]]
    :returns: The converted text, and one warning for each switch that
        the converted copy no longer has.
    """

    standard = (
        "name", "description", "license", "compatibility",
        "allowed-tools", "metadata"
    )
    moved = {"argument-hint" : "usage"}
    dropped = {
        "disable-model-invocation" : (
            f"`{folder}` starts only by name in Claude Code. The "
            "uploaded copy has no such switch, so the assistant may "
            "start it on its own."
        )
    }

    blocks, body = _split_document(text)
    unknown = sorted(set(blocks) - {*standard, *moved, *dropped})
    if unknown:
        raise ValidationError(
            f"`{folder}` holds keys that an upload refuses and this "
            f"command does not know: {', '.join(unknown)}."
        )
    _check_limits(blocks, folder)

    metadata = blocks.pop("metadata", ["metadata:"])
    if metadata[0].split(":", 1)[1].strip():
        raise ValidationError(
            "Write `metadata` with one entry per line to export it."
        )
    taken = {line.split(":", 1)[0].strip() for line in metadata[1:]}
    for key, name in moved.items():
        if key not in blocks:
            continue
        if name in taken:
            raise ValidationError(
                f"`metadata` already has `{name}`, the place of `{key}`."
            )
        metadata += _as_metadata(name, blocks.pop(key))

    warnings = [
        message for key, message in dropped.items()
        if key in blocks and _plain_value(blocks.pop(key)) == "true"
    ]

    lines = [line for block in blocks.values() for line in block]
    lines += metadata if len(metadata) > 1 else []
    return "\n".join(["---", *lines, "---", ""]) + body, warnings


def _collect_files(folder : Path) -> list[Path]:
    """
    List the files of an extension that belong into an upload, without
    what an operating system or Python leaves behind.

    :type  folder: pathlib.Path
    :param folder: The folder of the extension.

    :raises ValidationError: If the folder holds a symbolic link, which
        could pull in a file from outside, or is over 30 MB.

    :rtype:   list[pathlib.Path]
    :returns: The files, sorted by path.
    """

    skipped = {"__pycache__", "node_modules", ".git", ".DS_Store"}
    files : list[Path] = []
    for path in sorted(folder.rglob("*")):
        if skipped & set(path.relative_to(folder).parts):
            continue
        if path.is_symlink():
            raise ValidationError(
                f"`{path}` is a symbolic link and cannot be exported."
            )
        if path.is_file() and path.suffix != ".pyc":
            files.append(path)

    if sum(path.stat().st_size for path in files) > 30 * 1000 ** 2:
        raise ValidationError(f"`{folder.name}` is over 30 MB.")
    return files


def export_extension(
    folder : Path, destination : Path, exists : str = "fail"
) -> ExportResult:
    """
    Write a skill or a command as ``<name>.zip``, ready to be uploaded.

    The folder of the extension is the root of the ZIP file. Every file
    is copied as it is, apart from ``SKILL.md``, whose frontmatter goes
    through :func:`convert_document`.

    :type  folder: pathlib.Path
    :param folder: The local folder that holds the ``SKILL.md``.

    :type  destination: pathlib.Path
    :param destination: The directory for the ZIP file, created when it
        does not exist.

    :type  exists: str
    :param exists: What to do when the ZIP file is there already:
        ``fail`` raises, and ``overwrite`` replaces it.

    **Example Usage**

    .. code-block:: python

        from pathlib import Path
        from polyskills.apps.export import export_extension

        result = export_extension(
            Path("extensions/skills/humanize-text"), Path("dist")
        )
        print(result.path, *result.warnings, sep = "\\n")

    :raises ValidationError: If the folder holds no ``SKILL.md``, if an
        upload would refuse it, or if the ZIP file exists and ``exists``
        is ``fail``.

    :rtype:   ExportResult
    :returns: The path of the ZIP file, its content, and the warnings.
    """

    folder = folder.resolve()
    document = folder / "SKILL.md"
    if not document.is_file():
        raise ValidationError(
            f"`{folder}` holds no `SKILL.md`. Only a skill or a command "
            "can be exported."
        )

    if exists not in ("fail", "overwrite"):
        raise ValidationError(f"Unknown value for `exists`: {exists!r}")
    target = destination / f"{folder.name}.zip"
    if target.exists() and exists == "fail":
        raise ValidationError(
            f"`{target}` already exists. Pass `--exists overwrite` to "
            "replace it."
        )

    files = _collect_files(folder)
    text, warnings = convert_document(
        document.read_text(encoding = "utf-8-sig"), folder.name
    )

    destination.mkdir(parents = True, exist_ok = True)
    handle, staged = tempfile.mkstemp(
        prefix = ".polyskills-", suffix = ".zip", dir = destination
    )
    os.close(handle)
    try:
        names : list[str] = []
        with zipfile.ZipFile(
            staged, "w", zipfile.ZIP_DEFLATED, strict_timestamps = False
        ) as archive:
            for path in files:
                name = path.relative_to(folder.parent).as_posix()
                if path == document:
                    archive.writestr(name, text)
                else:
                    archive.write(path, name)
                names.append(name)
        # ? a temporary file is private, unlike a file the user creates
        os.chmod(staged, 0o644)
        os.replace(staged, target)
    except BaseException:
        Path(staged).unlink(missing_ok = True)
        raise

    return ExportResult(target, tuple(names), tuple(warnings))
