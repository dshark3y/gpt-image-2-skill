from __future__ import annotations

import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))

import package_skill  # noqa: E402


class PackageTests(unittest.TestCase):
    def test_archive_is_deterministic_and_allowlisted(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            first = Path(directory) / "first.skill"
            second = Path(directory) / "second.zip"
            package_skill.build_archive(first)
            package_skill.build_archive(second)
            self.assertEqual(first.read_bytes(), second.read_bytes())

            with zipfile.ZipFile(first) as archive:
                expected = [f"gpt-image/{path}" for path in package_skill.PACKAGE_FILES]
                self.assertEqual(archive.namelist(), sorted(expected))
                self.assertEqual(archive.testzip(), None)
                self.assertNotIn("gpt-image/.env", archive.namelist())

    def test_refuses_unknown_extension_and_existing_output(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "bundle.tar"
            with self.assertRaisesRegex(ValueError, "end in"):
                package_skill.build_archive(output)
            output = Path(directory) / "bundle.skill"
            output.write_bytes(b"existing")
            with self.assertRaisesRegex(ValueError, "Refusing to replace"):
                package_skill.build_archive(output)

    def test_packaged_sources_contain_no_high_confidence_secret(self) -> None:
        entries = package_skill.package_entries()
        self.assertTrue(entries)
        for path, data in entries:
            with self.subTest(path=path):
                for pattern in package_skill.SECRET_RULES.values():
                    self.assertIsNone(pattern.search(data))


if __name__ == "__main__":
    unittest.main()
