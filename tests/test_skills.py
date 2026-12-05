import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from tools.skills import ROOT, build, check, check_skill


class SkillsTests(unittest.TestCase):
    def test_real_catalog_and_reproducible_archives(self):
        skills = check(ROOT)
        self.assertGreaterEqual(len(skills), 2)
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            build(ROOT, Path(first))
            build(ROOT, Path(second))
            for path in Path(first).iterdir():
                self.assertEqual(path.read_bytes(), (Path(second) / path.name).read_bytes())
                if path.suffix == ".zip":
                    with ZipFile(path) as archive:
                        self.assertIn("SKILL.md", archive.namelist())
                        self.assertIn("LICENSE", archive.namelist())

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
