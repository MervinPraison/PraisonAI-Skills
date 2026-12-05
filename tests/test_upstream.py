"""Offline tests for staging and comparing pinned Git trees."""

import os
import shutil
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from tools import upstream


@unittest.skipUnless(shutil.which("git"), "Git is required for upstream tests")
class UpstreamTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.git("init", "--quiet", "--initial-branch=main", "--template=")
        self.git("config", "user.name", "Skill Provider Tests")
        self.git("config", "user.email", "tests@example.invalid")
        self.git("config", "core.autocrlf", "false")
        self.git("config", "core.ignorecase", "false")
        self.folder = self.repo / "packages" / "skills" / "source-folder"
        (self.folder / "references").mkdir(parents=True)
        self.instructions = b"---\r\nname: test-skill\r\ndescription: Test description\r\n---\r\nUse these instructions.\r\n"
        (self.folder / "SKILL.md").write_bytes(self.instructions)
        (self.folder / "references" / "notes.md").write_bytes(b"Exact reference bytes.\n")
        (self.repo / "LICENSE").write_bytes(b"Original license\n")
        (self.repo / "outside.txt").write_bytes(b"Unrelated content\n")
        self.output = self.root / "staged"
        self.reference = {
            "id": "test-reference", "title": "Test Skill", "description": "A fixture skill.",
            "repository": "example/skills", "path": "packages/skills/source-folder",
            "skill_name": "test-skill", "commit": self.commit(), "branch": "main",
            "license": "MIT", "license_path": "LICENSE",
        }
        remote = patch.object(upstream, "_remote_url", return_value=self.repo.as_uri())
        self.addCleanup(remote.stop)
        self.remote = remote.start()

    def git(self, *args, text=True, input=None):
        return subprocess.run(
            ["git", *args], cwd=self.repo, check=True, capture_output=True, text=text, input=input,
        ).stdout.strip()

    def commit(self):
        self.git("add", "--all")
        return self.commit_index()

    def commit_index(self):
        self.git("commit", "--quiet", "-m", "Verify upstream objects")
        return self.git("rev-parse", "HEAD")

    def index_file(self, name, mode, object_id):
        relative = self.folder.relative_to(self.repo) / name
        self.git("update-index", "--add", "--cacheinfo", f"{mode},{object_id},{relative.as_posix()}")

    def test_stage_preserves_exact_bytes_and_only_the_pinned_folder(self):
        (self.folder / "SKILL.md").write_bytes(b"A later upstream revision\n")
        self.commit()
        staged = upstream.stage(self.reference, self.output)
        self.assertEqual(staged, self.output / "test-skill")
        self.assertEqual((staged / "SKILL.md").read_bytes(), self.instructions)
        self.assertEqual((staged / "references" / "notes.md").read_bytes(), b"Exact reference bytes.\n")
        self.assertEqual({item.name for item in staged.iterdir()}, {"SKILL.md", "references"})
        self.remote.assert_called_once_with("example/skills")

    def test_status_ignores_unrelated_commits_and_detects_license_or_skill_changes(self):
        (self.repo / "outside.txt").write_bytes(b"Unrelated change\n")
        latest = self.commit()
        result = upstream.status(self.reference)
        self.assertEqual(result, {
            "id": "test-reference", "status": "current", "commit": self.reference["commit"],
            "latest_commit": latest,
        })
        (self.repo / "LICENSE").write_bytes(b"Different license\n")
        latest = self.commit()
        result = upstream.status(self.reference)
        self.assertEqual(result["status"], "update-available")
        self.assertEqual(result["latest_commit"], latest)
        (self.repo / "LICENSE").write_bytes(b"Original license\n")
        (self.folder / "references" / "notes.md").write_bytes(b"Changed reference\n")
        self.commit()
        self.assertEqual(upstream.status(self.reference)["status"], "update-available")

    def test_status_reports_removal_without_changing_pinned_stage(self):
        shutil.rmtree(self.folder)
        latest = self.commit()
        result = upstream.status(self.reference)
        self.assertEqual(result["status"], "unavailable")
        self.assertEqual(result["latest_commit"], latest)
        self.assertEqual((upstream.stage(self.reference, self.output) / "SKILL.md").read_bytes(), self.instructions)

    def test_status_all_shares_fetches_and_keeps_individual_failures(self):
        second = self.folder.with_name("another-folder")
        shutil.copytree(self.folder, second)
        pin = self.commit()
        first = {**self.reference, "commit": pin}
        unavailable = {**first, "id": "missing-skill", "path": "missing"}
        other = {**first, "id": "other-skill", "path": second.relative_to(self.repo).as_posix()}
        missing_branch = {**first, "id": "missing-branch", "branch": "missing"}
        offline = {**first, "id": "offline-repo", "repository": "example/offline"}
        self.remote.side_effect = lambda repo: (
            self.repo.as_uri() if repo == "example/skills" else (self.root / "missing").as_uri()
        )
        fetches = []
        original = upstream._Git.fetch

        def fetch(git, ref):
            fetches.append((git.url, ref))
            return original(git, ref)

        with patch.object(upstream._Git, "fetch", fetch):
            results = upstream.status_all([first, unavailable, offline, other, missing_branch])
        self.assertEqual([result["id"] for result in results], [
            "test-reference", "missing-skill", "offline-repo", "other-skill", "missing-branch",
        ])
        self.assertEqual([result["status"] for result in results], [
            "current", "unavailable", "unavailable", "current", "unavailable",
        ])
        self.assertIn("Pinned commit is missing", results[1]["reason"])
        self.assertIn("Could not fetch pinned commit", results[2]["reason"])
        self.assertIn("Could not fetch tracking branch", results[4]["reason"])
        self.assertEqual(fetches, [
            (self.repo.as_uri(), pin), (self.repo.as_uri(), "refs/heads/main"),
            (self.repo.as_uri(), "refs/heads/missing"), ((self.root / "missing").as_uri(), pin),
        ])

    def test_refuses_existing_output_and_invalid_reference_before_git(self):
        target = self.output / "Test-Skill"
        target.mkdir(parents=True)
        marker = target / "keep.txt"
        marker.write_bytes(b"Keep this\n")
        with self.assertRaisesRegex(ValueError, "already exists"):
            upstream.stage(self.reference, self.output)
        self.assertEqual(marker.read_bytes(), b"Keep this\n")
        for field, value in (("path", "packages/../outside"), ("license_path", "../../LICENSE"),
                             ("skill_name", "con"), ("repository", "https://example.invalid/repo"),
                             ("commit", "main"), ("branch", "--upload-pack=unsafe")):
            with self.subTest(field=field), self.assertRaises(ValueError):
                upstream.stage({**self.reference, field: value}, self.root / "other")
        self.remote.assert_not_called()

    def test_rejects_name_mismatch_and_script_suffix(self):
        with self.assertRaisesRegex(ValueError, "name must match"):
            upstream.stage({**self.reference, "skill_name": "different-name"}, self.output)
        (self.folder / "helper.py").write_bytes(b"raise RuntimeError\n")
        pin = self.commit()
        with self.assertRaisesRegex(ValueError, "Unsupported file type"):
            upstream.stage({**self.reference, "commit": pin}, self.output)
        self.assertFalse(self.output.exists())

    def test_rejects_host_directives_and_incompatible_metadata(self):
        for field, reason in (
            (b"allowed-tools: Read", "allowed-tools"),
            (b"hooks: {}", "hooks"),
            (b"command-dispatch: tool", "command-dispatch"),
            (b"metadata: {openclaw: {install: []}}", "portable string values"),
            (b"metadata: '{\"openclaw\": {\"install\": []}}'", "portable string values"),
            (b"metadata: {openclaw: '{}'}", "host-specific installer metadata"),
            (b"compatibility: [unix]", "invalid compatibility"),
        ):
            with self.subTest(field=field):
                (self.folder / "SKILL.md").write_bytes(
                    self.instructions.replace(b"\r\n---\r\n", b"\r\n" + field + b"\r\n---\r\n")
                )
                pin = self.commit()
                with self.assertRaisesRegex(ValueError, reason):
                    upstream.stage({**self.reference, "commit": pin}, self.output)
                self.assertFalse((self.output / "test-skill").exists())

    def test_checks_relative_links_in_primary_instructions(self):
        for target in ("references/notes.md", "references/missing.md", "../../../outside.txt"):
            with self.subTest(target=target):
                content = self.instructions + f"[Notes]({target})\n".encode()
                (self.folder / "SKILL.md").write_bytes(content)
                pin = self.commit()
                reference = {**self.reference, "commit": pin}
                if target == "references/notes.md":
                    staged = upstream.stage(reference, self.output)
                    self.assertEqual((staged / "SKILL.md").read_bytes(), content)
                    shutil.rmtree(staged)
                else:
                    with self.assertRaisesRegex(ValueError, "link is missing or outside the skill"):
                        upstream.stage(reference, self.output)
                    self.assertFalse((self.output / "test-skill").exists())

    def test_tree_paths_enforce_component_byte_limits(self):
        git = upstream._Git(self.root, self.repo.as_uri())
        long_name = "é" * 126 + ".md"
        self.assertEqual(len(long_name.encode()), 255)
        listing = f"100644 blob {'a' * 40} 0\t{long_name}\0".encode()
        with patch.object(git, "run", return_value=listing):
            self.assertIn(Path(long_name).as_posix(), [path.as_posix() for path in upstream._stageable_files(git, "tree")])
        with patch.object(git, "run", return_value=listing.replace(b".md", b"x.md")):
            with self.assertRaisesRegex(ValueError, "Invalid portable upstream path"):
                upstream._stageable_files(git, "tree")

    def test_rejects_unsupported_git_modes_and_case_collisions(self):
        blob = self.git("hash-object", "-w", "--stdin", text=False, input=b"reference data\n").decode("ascii")
        modes = (
            ("link.md", "120000", blob, "regular nonexecutable"),
            ("execute.md", "100755", blob, "regular nonexecutable"),
            ("component", "160000", self.reference["commit"], "regular nonexecutable"),
            ("References/other.md", "100644", blob, "filename collision"),
        )
        for name, mode, object_id, error in modes:
            with self.subTest(mode=mode, name=name):
                self.git("read-tree", self.reference["commit"])
                self.index_file(name, mode, object_id)
                pin = self.commit_index()
                with self.assertRaisesRegex(ValueError, error):
                    upstream.stage({**self.reference, "commit": pin}, self.output)
                self.assertFalse(self.output.exists())

    def test_enforces_file_count_and_size_limits(self):
        for variable, limit in (("_MAX_FILES", 1), ("_MAX_FILE_BYTES", 10), ("_MAX_TOTAL_BYTES", 105)):
            with self.subTest(variable=variable), patch.object(upstream, variable, limit):
                with self.assertRaisesRegex(ValueError, "size limit"):
                    upstream.stage(self.reference, self.output)
                self.assertFalse(self.output.exists())

    def test_cleans_destination_on_publication_failure(self):
        original_rename = Path.rename
        published = []

        def rename(path, target):
            if published:
                raise OSError("simulated publication failure")
            published.append(original_rename(path, target))
            return published[-1]

        with patch.object(Path, "rename", rename), self.assertRaisesRegex(OSError, "publication failure"):
            upstream.stage(self.reference, self.output)
        self.assertEqual(len(published), 1)
        self.assertEqual(published[0].name, "references")
        self.assertEqual(list(self.output.iterdir()), [])

    def test_rejects_script_content_and_git_lfs_pointer(self):
        data = self.folder / "references" / "extra.txt"
        for text, error in ((b"#!/bin/sh\n", "executable content"),
                            (b"version https://git-lfs.github.com/spec/v1\n", "Git LFS")):
            with self.subTest(error=error):
                data.write_bytes(text)
                pin = self.commit()
                with self.assertRaisesRegex(ValueError, error):
                    upstream.stage({**self.reference, "commit": pin}, self.output)
                self.assertFalse((self.output / "test-skill").exists())

    def test_ignores_inherited_git_commands_and_redirect_configuration(self):
        poisoned = {
            "GIT_DIR": str(self.root / "unrelated"),
            "GIT_EXEC_PATH": str(self.root / "unrelated"),
            "GIT_CONFIG_COUNT": "1",
            "GIT_CONFIG_KEY_0": "protocol.file.allow",
            "GIT_CONFIG_VALUE_0": "never",
        }
        # Windows normalizes os.environ keys to uppercase.
        proxy_key = "HTTPS_PROXY" if os.name == "nt" else "https_proxy"
        network = {
            proxy_key: "http://proxy.example.invalid:8080",
            "SSL_CERT_FILE": str(self.root / "ca.pem"),
        }
        with patch.dict(os.environ, {**poisoned, **network}):
            env = upstream._Git(self.root, self.repo.as_uri()).env
            self.assertEqual({key: env[key] for key in network}, network)
            self.assertTrue(poisoned.keys().isdisjoint(env))
            self.assertEqual(upstream.status(self.reference)["status"], "current")
