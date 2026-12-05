import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path, PureWindowsPath
from unittest.mock import patch
from zipfile import ZipFile

from tools.skills import ROOT, build, check, check_skill
from tools.references import load_references


class SkillsTests(unittest.TestCase):
    def write_skill(self, folder, body, license_field=""):
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "SKILL.md").write_text(
            f"---\nname: {folder.name}\ndescription: Example\n{license_field}---\n{body}\n",
            encoding="utf-8",
        )

    def test_real_catalog_and_reproducible_archives(self):
        skills = check(ROOT)
        self.assertGreaterEqual(len(skills), 2)
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            with patch("subprocess.run", side_effect=AssertionError("offline build must not run Git")):
                build(ROOT, Path(first))
                build(ROOT, Path(second))
            index = json.loads((Path(first) / "references.json").read_text(encoding="utf-8"))
            self.assertEqual(index["schema_version"], 1)
            self.assertEqual({item["id"] for item in index["references"]}, set(load_references(ROOT)))
            self.assertEqual(
                {path.stem for path in Path(first).glob("*.zip")}, {folder.name for folder in skills}
            )
            for path in Path(first).iterdir():
                self.assertEqual(path.read_bytes(), (Path(second) / path.name).read_bytes())
                if path.name != "SHA256SUMS":
                    checksum = hashlib.sha256(path.read_bytes()).hexdigest()
                    self.assertIn(f"{checksum}  {path.name}", (Path(first) / "SHA256SUMS").read_text())
                if path.suffix == ".zip":
                    with ZipFile(path) as archive:
                        self.assertIn("SKILL.md", archive.namelist())
                        self.assertIn("LICENSE", archive.namelist())

    def test_archive_member_order_uses_case_sensitive_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            folder = root / "skills" / "sample"
            self.write_skill(folder, "See [notes](references/notes.md).")
            (folder / "references").mkdir()
            (folder / "references" / "notes.md").write_text("Reference text.\n", encoding="utf-8")
            (root / "LICENSE").write_text("Sample license.\n", encoding="utf-8")

            def windows_order(left, right):
                return PureWindowsPath(str(left)) < PureWindowsPath(str(right))

            with patch.object(type(folder), "__lt__", windows_order):
                build(root, root / "dist")
            with ZipFile(root / "dist" / "sample.zip") as archive:
                self.assertEqual(archive.namelist(), ["SKILL.md", "references/notes.md", "LICENSE"])

    def test_invalid_skill_cannot_start_a_build(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            folder = root / "skills" / "sample"
            folder.mkdir(parents=True)
            (folder / "SKILL.md").write_text(
                "---\nname: sample\nname: sample\ndescription: Test\n---\nInstructions.\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "duplicate"):
                build(root, root / "dist")
            self.assertFalse((root / "dist").exists())

    def test_rejects_unsafe_links_and_host_permissions(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory) / "sample"
            folder.mkdir()
            file = folder / "SKILL.md"
            header = "---\nname: sample\ndescription: Test fixture\n"
            file.write_text(header + "---\n[Outside](../outside.md)\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "outside"):
                check_skill(folder)
            file.write_text(header + "allowed-tools: Read\n---\nInstructions.\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "allowed-tools"):
                check_skill(folder)

    def test_validates_commonmark_links_in_packaged_content(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory) / "example"
            self.write_skill(folder, '[Read][note]\n\n[note]: <A note.md> "Title"\n\n```md\n[example](missing.md)\n```')
            (folder / "A note.md").write_text("Reference text.", encoding="utf-8")
            self.assertIn("A note.md", check_skill(folder))
            (folder / "A note.md").unlink()
            with self.assertRaisesRegex(ValueError, "missing or outside"):
                check_skill(folder)
            self.write_skill(folder, '![Example](missing.png "Example title")')
            with self.assertRaisesRegex(ValueError, "missing or outside"):
                check_skill(folder)
            (folder / "empty").mkdir()
            self.write_skill(folder, "[Empty](empty/)")
            with self.assertRaisesRegex(ValueError, "missing or outside"):
                check_skill(folder)

    def test_build_validates_the_final_license_and_member_names(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            folder = root / "example"
            self.write_skill(folder, "Example.")
            (folder / "license").write_text("Example license.", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "matching case"):
                check_skill(folder)
            (folder / "license").unlink()
            self.write_skill(folder, "Example.", "license: Apache-2.0\n")
            with self.assertRaisesRegex(ValueError, "bundle a license"):
                check_skill(folder)
            (folder / "LICENSE.txt").write_text("License from this skill.", encoding="utf-8")
            self.assertEqual(set(check_skill(folder)), {"SKILL.md", "LICENSE.txt"})
            if os.name != "nt":
                (folder / "con.txt").touch()
                with self.assertRaisesRegex(ValueError, "incompatible with Windows"):
                    check_skill(folder)

    def test_stale_build_does_not_overwrite_previous_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            folder = root / "skills" / "example"
            self.write_skill(folder, "Example.")
            (root / "LICENSE").write_text("License.", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "outside the skills"):
                build(root, root / "skills" / "out")
            output = root / "dist"
            build(root, output)
            old_checksums = (output / "SHA256SUMS").read_bytes()
            self.write_skill(root / "skills" / "another", "Another example.")
            (folder / "SKILL.md").unlink()
            folder.rmdir()
            with self.assertRaisesRegex(ValueError, "stale"):
                build(root, output)
            self.assertEqual((output / "SHA256SUMS").read_bytes(), old_checksums)
