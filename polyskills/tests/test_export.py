# -*- encoding: utf-8 -*-

"""
Validates :mod:`polyskills.apps.export` and the ``export`` subcommand
without a network. Every case builds a small extension in a temporary
folder:

  * :class:`TestConvertDocument` - what happens to each frontmatter
    key, and the limits of an upload.
  * :class:`TestExportExtension` - the ZIP file: its content, what it
    leaves out, and what a failure leaves behind.
  * :class:`TestExportCommand` - the command line around both.

:NOTE: That every extension of this repository can be exported is
checked in :mod:`polyskills.tests.test_extensions`.
"""

import contextlib
import io
import sys
import tempfile
import unittest
import zipfile

from pathlib import Path
from unittest import mock

from polyskills import cli
from polyskills.apps import export
from polyskills.error.exceptions import ValidationError


def document(*lines : str, name : str = "demo") -> str:
    """
    Build the text of a ``SKILL.md`` with a name, a description, and
    the frontmatter lines a case needs.

    :type  lines: str
    :param lines: More lines for the frontmatter.

    :type  name: str
    :param name: The value of the ``name`` key.

    :rtype:   str
    :returns: The text of the file.
    """

    return "\n".join([
        "---", f"name: {name}", "description: >-", "  Does one thing.",
        "  Use it for tests.", *lines, "---", "", "# Demo", "",
        "argument-hint: stays in the body", ""
    ])


class TestConvertDocument(unittest.TestCase):
    """
    Tests :func:`polyskills.apps.export.convert_document`.
    """

    def test_standard_document_is_unchanged(self) -> None:
        """
        A document that holds only standard keys comes back as it is.
        """

        text = document("license: MIT")
        self.assertEqual(
            export.convert_document(text, "demo"), (text, [])
        )


    def test_argument_hint_moves_to_metadata(self) -> None:
        """
        The hint becomes the entry ``usage``, and the body, which may
        name the key as well, is not touched.
        """

        text = document('argument-hint: "[--flag]"')
        converted, warnings = export.convert_document(text, "demo")

        self.assertEqual(
            converted, document("metadata:", '  usage: "[--flag]"')
        )
        self.assertEqual(warnings, [])


    def test_unquoted_hint_gets_quotes(self) -> None:
        """
        Without quotes ``[--flag]`` is a YAML list, which ``metadata``
        does not accept.
        """

        text = document("argument-hint: [--flag]")
        converted, _ = export.convert_document(text, "demo")
        self.assertIn('\n  usage: "[--flag]"\n', converted)


    def test_folded_hint_keeps_its_indentation(self) -> None:
        """
        A hint over several lines stays below its new key.
        """

        text = document("argument-hint: >-", "  [--one]", "  [--two]")
        converted, _ = export.convert_document(text, "demo")
        self.assertIn(
            "\n  usage: >-\n    [--one]\n    [--two]\n", converted
        )


    def test_existing_metadata_is_kept(self) -> None:
        """
        The hint joins the entries that are there, wherever the block
        stands, and never replaces one.
        """

        text = document(
            "metadata:", '  version: "1.0"', "argument-hint: '[--flag]'"
        )
        converted, _ = export.convert_document(text, "demo")
        self.assertIn(
            "\nmetadata:\n  version: \"1.0\"\n  usage: '[--flag]'\n---\n",
            converted
        )

        text = document(
            "metadata:", "  usage: mine", "argument-hint: '[--flag]'"
        )
        with self.assertRaisesRegex(ValidationError, "already has"):
            export.convert_document(text, "demo")


    def test_dropped_switch_warns(self) -> None:
        """
        The switch is dropped, with a warning only when it was on.
        """

        for value, count in (("true", 1), ("false", 0)):
            with self.subTest(value = value):
                converted, warnings = export.convert_document(
                    document(f"disable-model-invocation: {value}"), "demo"
                )
                self.assertEqual(converted, document())
                self.assertEqual(len(warnings), count)


    def test_unknown_key_stops_the_export(self) -> None:
        """
        A key that is neither standard nor known is never lost.
        """

        with self.assertRaisesRegex(ValidationError, "context, paths"):
            export.convert_document(
                document("paths: src", "context: fork"), "demo"
            )


    def test_every_broken_limit_is_named(self) -> None:
        """
        One message lists all problems of a document.
        """

        text = document(name = "Claude_Demo").replace(
            "Does one thing.", "Builds <div> tags. " + "x" * 1024
        )
        with self.assertRaises(ValidationError) as caught:
            export.convert_document(text, "demo")

        for problem in ("not the folder", "kebab-case", "over 1024",
                        "angle bracket"):
            with self.subTest(problem = problem):
                self.assertIn(problem, str(caught.exception))


    def test_reserved_name_is_refused(self) -> None:
        """
        An upload may not carry the name of the vendor or its product.
        """

        with self.assertRaisesRegex(ValidationError, "`anthropic`"):
            export.convert_document(
                document(name = "claude-demo"), "claude-demo"
            )


    def test_unreadable_frontmatter_is_refused(self) -> None:
        """
        A missing frontmatter, a repeated key, and a line that belongs
        to no key each stop the export.
        """

        cases = {
            "no frontmatter" : "# Demo\n",
            "is repeated"    : document("license: MIT", "license: BSD"),
            "Cannot read"    : document("license"),
        }
        for message, text in cases.items():
            with self.subTest(message = message):
                with self.assertRaisesRegex(ValidationError, message):
                    export.convert_document(text, "demo")


class TestExportExtension(unittest.TestCase):
    """
    Tests :func:`polyskills.apps.export.export_extension`.
    """

    def setUp(self) -> None:
        """
        Create an extension with a reference and leftovers.
        """

        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.output = Path(scratch.name) / "dist"
        self.folder = Path(scratch.name) / "demo"

        (self.folder / "references").mkdir(parents = True)
        (self.folder / "__pycache__").mkdir()
        (self.folder / "__pycache__" / "x.pyc").write_bytes(b"\x00")
        (self.folder / ".DS_Store").write_bytes(b"\x00")
        (self.folder / "references" / "a.md").write_text(
            "caf\u00e9\n", encoding = "utf-8"
        )
        self.source = document('argument-hint: "[--flag]"')
        (self.folder / "SKILL.md").write_text(
            self.source, encoding = "utf-8"
        )


    def test_archive_holds_the_converted_folder(self) -> None:
        """
        The folder is the root of the ZIP file, leftovers stay out, and
        the source is not changed.
        """

        result = export.export_extension(self.folder, self.output)
        names = ("demo/SKILL.md", "demo/references/a.md")
        self.assertEqual(result.path, self.output / "demo.zip")
        self.assertEqual(result.files, names)

        with zipfile.ZipFile(result.path) as archive:
            self.assertEqual(tuple(archive.namelist()), names)
            self.assertIn(b"  usage:", archive.read(names[0]))
            self.assertEqual(
                archive.read(names[1]), "caf\u00e9\n".encode("utf-8")
            )

        self.assertEqual(
            (self.folder / "SKILL.md").read_text(encoding = "utf-8"),
            self.source
        )
        self.assertEqual(list(self.output.iterdir()), [result.path])


    def test_existing_archive_is_replaced_only_on_request(self) -> None:
        """
        ``fail`` keeps the old ZIP file, and ``overwrite`` replaces it.
        """

        self.output.mkdir()
        target = self.output / "demo.zip"
        target.write_bytes(b"old")

        with self.assertRaisesRegex(ValidationError, "already exists"):
            export.export_extension(self.folder, self.output)
        self.assertEqual(target.read_bytes(), b"old")

        export.export_extension(self.folder, self.output, "overwrite")
        self.assertTrue(zipfile.is_zipfile(target))


    def test_failed_export_leaves_the_old_archive(self) -> None:
        """
        An error while writing removes the unfinished file and keeps
        the ZIP file of an earlier run.
        """

        self.output.mkdir()
        target = self.output / "demo.zip"
        target.write_bytes(b"old")

        with mock.patch.object(
            zipfile.ZipFile, "write", side_effect = OSError("disk full")
        ):
            with self.assertRaisesRegex(OSError, "disk full"):
                export.export_extension(
                    self.folder, self.output, "overwrite"
                )

        self.assertEqual(target.read_bytes(), b"old")
        self.assertEqual(list(self.output.iterdir()), [target])


    def test_symbolic_link_is_refused(self) -> None:
        """
        A link could pull a file from outside into the upload.
        """

        link = self.folder / "references" / "link.md"
        try:
            link.symlink_to(self.folder / "SKILL.md")
        except OSError:
            self.skipTest("this system does not allow symbolic links")

        with self.assertRaisesRegex(ValidationError, "symbolic link"):
            export.export_extension(self.folder, self.output)
        self.assertFalse(self.output.exists())


    def test_folder_without_skill_is_refused(self) -> None:
        """
        An agent suite or a hook holds no ``SKILL.md``.
        """

        with self.assertRaisesRegex(ValidationError, "holds no"):
            export.export_extension(
                self.folder / "references", self.output
            )


class TestExportCommand(unittest.TestCase):
    """
    Tests ``polyskills export`` through :func:`polyskills.cli.main`.
    """

    def run_main(self, *arguments : str) -> tuple[int, str, str]:
        """
        Run the command and capture what it prints.

        :type  arguments: str
        :param arguments: The arguments after ``polyskills export``.

        :rtype:   tuple[int, str, str]
        :returns: The exit status, the output, and the error output.
        """

        out, err, code = io.StringIO(), io.StringIO(), 0
        argv = ["polyskills", "export", *arguments]
        with mock.patch.object(sys, "argv", argv), \
                contextlib.redirect_stdout(out), \
                contextlib.redirect_stderr(err):
            try:
                cli.main()
            except SystemExit as status:
                code = int(status.code or 0)

        return code, out.getvalue(), err.getvalue()


    def test_command_reports_file_and_warning(self) -> None:
        """
        The path goes to the output and the warning to the error
        output. A second run fails with exit status 1.
        """

        with tempfile.TemporaryDirectory() as scratch:
            folder = Path(scratch) / "demo"
            folder.mkdir()
            (folder / "SKILL.md").write_text(
                document("disable-model-invocation: true"),
                encoding = "utf-8"
            )

            arguments = (str(folder), "-d", scratch)
            code, out, err = self.run_main(*arguments)
            self.assertEqual(code, 0)
            self.assertIn("demo.zip` (1 file)", out)
            self.assertIn("[WARNING] `demo` starts only by name", err)

            code, _, err = self.run_main(*arguments)
            self.assertEqual(code, 1)
            self.assertIn("[ERROR]", err)


if __name__ == "__main__":
    unittest.main()
