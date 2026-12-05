import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from types import ModuleType
from unittest.mock import Mock, patch

from tools import references


class ReferenceTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.source = self.root / "upstreams"
        self.source.mkdir()
        self.record = {
            "id": "review-code",
            "title": "Review code",
            "description": "Review a code change against its requirements.",
            "repository": "Example-Org/Agent.Skills",
            "path": "skills/.curated/code-review",
            "skill_name": "reviewer",
            "commit": "a" * 40,
            "branch": "release/stable-v1.2",
            "license": "Apache-2.0",
            "license_path": "LICENSE.txt",
        }

    def write(self, record, name=None):
        target = self.source / (name or f"{record['id']}.json")
        target.write_text(json.dumps(record), encoding="utf-8")
        return target

    def cli(self, *arguments):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with (
            patch.object(references, "ROOT", self.root),
            patch.object(sys, "argv", ["references", *arguments]),
            redirect_stdout(stdout),
            redirect_stderr(stderr),
        ):
            code = references.main()
        return code, stdout.getvalue(), stderr.getvalue()

    def test_catalog_is_empty_without_source_and_stable_with_sources(self):
        self.source.rmdir()
        self.assertEqual(references.load_references(self.root), {})
        self.source.mkdir()
        self.write({**self.record, "id": "zeta", "path": "skills/Review"})
        self.write(self.record)
        loaded = references.load_references(self.root)
        self.assertEqual(list(loaded), ["review-code", "zeta"])
        index = references.reference_index(loaded)
        self.assertEqual(index, references.reference_index(dict(reversed(loaded.items()))))
        data = json.loads(index)
        self.assertEqual(data["schema_version"], 1)
        self.assertEqual(data["references"][0], {
            **self.record,
            "review_url": f"https://github.com/Example-Org/Agent.Skills/tree/{'a' * 40}/skills/.curated/code-review",
            "license_url": f"https://github.com/Example-Org/Agent.Skills/blob/{'a' * 40}/LICENSE.txt",
        })
        self.assertEqual(loaded["review-code"], self.record)

    def test_duplicate_source_identity_is_independent_of_revision_and_repo_case(self):
        self.write(self.record)
        other = self.write({
            **self.record, "id": "review-code-alt", "repository": "example-org/agent.skills", "commit": "b" * 40,
        })
        with self.assertRaisesRegex(ValueError, r"review-code-alt\.json.*already registered"):
            references.load_references(self.root)
        other.unlink()
        self.write({**self.record, "id": "review-case", "path": "skills/.curated/Code-Review"})
        self.assertEqual(len(references.load_references(self.root)), 2)

    def test_structural_errors_include_the_manifest_and_field(self):
        target = self.write(self.record)
        for payload, reason in (
            ({**self.record, "title": ""}, "title"),
            ({**self.record, "description": False}, "description"),
            ({**self.record, "title": "title\ncommand"}, "title"),
            ({**self.record, "license_path": None}, "license_path"),
            ({**self.record, "id": "some-other-id"}, "match the reference filename"),
            ({**self.record, "skill_name": "Bad-Name"}, "skill_name"),
            ({**self.record, "skill_name": "con"}, "skill_name"),
            ({**self.record, "extra": "spam"}, "unexpected fields"),
            ({key: value for key, value in self.record.items() if key != "license"}, "missing fields"),
            ([], "JSON object"),
        ):
            with self.subTest(reason=reason):
                target.write_text(json.dumps(payload), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, rf"review-code\.json.*{reason}"):
                    references.load_references(self.root)
        target.write_text('{"id":"review-code","id":"again"}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "duplicate JSON field"):
            references.load_references(self.root)

    def test_invalid_locations_fail_validation(self):
        cases = {
            "repository": ("https://github.com/org/repo", "org/..", "-org/repo", "org/repo/extra"),
            "path": (
                "../skill", "skills//skill", "skills/", "/skills/test", "skills\\test", "skills/./test",
                "skills/%2e%2e/test", "skills/-test", "skills/aux.txt", "skills/.git/test", "skills/test.",
                "skills/test&echo", "skills/.gitmodules/test", "/".join(["a" * 180] * 3),
            ),
            "license_path": ("../LICENSE", "C:/LICENSE", "LICENSE?raw=true", "docs/.GITMODULES"),
            "commit": ("main", "1234abc", "A" * 40, "g" * 40),
            "branch": ("../main", "-bad", "HEAD", "main.lock", "heads/a..b", "main@{1}", "a:b"),
        }
        for field, values in cases.items():
            for value in values:
                with self.subTest(field=field, value=value):
                    self.write({**self.record, field: value})
                    with self.assertRaisesRegex(ValueError, rf"review-code\.json.*{field}:"):
                        references.load_references(self.root)

    def test_manifest_symlinks_are_rejected(self):
        path = self.root / "outside.json"
        path.write_text(json.dumps(self.record), encoding="utf-8")
        symlink = self.source / "review-code.json"
        try:
            symlink.symlink_to(path)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks unavailable")
        with self.assertRaisesRegex(ValueError, "regular .json reference file"):
            references.load_references(self.root)

    def test_offline_commands_never_import_upstream(self):
        self.record["path"] = "skills/.curated/reviewer"
        self.write(self.record)
        with patch.dict(sys.modules, {"tools.upstream": None}):
            self.assertEqual(self.cli("list"), (0, "review-code\tReview code\n", ""))
            self.assertEqual(self.cli("list", "--json")[1], references.reference_index({
                self.record["id"]: self.record,
            }).decode("utf-8"))
            code, show, stderr = self.cli("show", "review-code")
            self.assertEqual((code, stderr), (0, ""))
            self.assertEqual(json.loads(show), references.with_links(self.record))
            self.assertEqual(self.cli("install-command", "review-code", "--agent", "codex"), (
                0, "gh skill install Example-Org/Agent.Skills skills/.curated/reviewer/SKILL.md "
                f"--pin {'a' * 40} --agent codex --scope project\n", "",
            ))
            code, stdout, stderr = self.cli("status", "unknown")
            self.assertEqual((code, stdout), (1, ""))
            self.assertIn("unknown reference 'unknown'", stderr)
            self.assertIn("Available: review-code", stderr)

    def test_install_recipe_rejects_an_upstream_folder_name_alias(self):
        self.write(self.record)
        code, stdout, stderr = self.cli("install-command", "review-code", "--agent", "codex")
        self.assertEqual((code, stdout), (1, ""))
        self.assertIn("Use stage", stderr)

    def test_list_search_filters_text_and_json_offline(self):
        self.write(self.record)
        other = {**self.record, "id": "draft-docs", "title": "Draft docs",
                 "description": "Draft project documentation", "path": "skills/draft-docs"}
        self.write(other)
        with patch.dict(sys.modules, {"tools.upstream": None}):
            self.assertEqual(self.cli("list", "--search", " DOCUMENTATION "), (0, "draft-docs\tDraft docs\n", ""))
            code, stdout, stderr = self.cli("list", "--search", "EXAMPLE-ORG", "--json")
            self.assertEqual((code, stderr), (0, ""))
            self.assertEqual(json.loads(stdout)["references"], [
                references.with_links(other), references.with_links(self.record),
            ])
            self.assertEqual(self.cli("list", "--search", "missing"), (0, "", ""))

    def test_online_commands_delegate_the_exact_record_and_output(self):
        self.write(self.record)
        output = self.root / "review folder"
        staged = output / self.record["skill_name"]
        online = ModuleType("tools.upstream")
        online.status = Mock(return_value={"status": "current"})
        online.stage = Mock(return_value=staged)
        with patch.dict(sys.modules, {"tools.upstream": online}):
            code, stdout, stderr = self.cli("status", "review-code")
            self.assertEqual((code, stderr), (0, ""))
            self.assertEqual(json.loads(stdout), {"status": "current"})
            self.assertEqual(self.cli("stage", "review-code", "--output", str(output)), (0, f"{staged}\n", ""))
            online.status.assert_called_once_with(self.record)
            online.stage.assert_called_once_with(self.record, output)
            online.stage.side_effect = ValueError("destination already exists")
            self.assertEqual(self.cli("stage", "review-code", "--output", str(output)), (
                1, "", "References: destination already exists\n",
            ))

    def test_status_preserves_json_and_reports_unavailable_to_automation(self):
        self.write(self.record)
        other = {**self.record, "id": "another-skill", "path": "skills/another-skill"}
        self.write(other)
        online = ModuleType("tools.upstream")
        status = {"id": "review-code", "status": "unavailable", "reason": "Git fetch failed"}
        results = [{"id": "another-skill", "status": "update-available"}, status]
        online.status = Mock(return_value=status)
        online.status_all = Mock(return_value=results)
        with patch.dict(sys.modules, {"tools.upstream": online}):
            code, stdout, stderr = self.cli("status", "review-code")
            self.assertEqual((code, json.loads(stdout), stderr), (1, status, ""))
            code, stdout, stderr = self.cli("status", "--all")
            self.assertEqual((code, json.loads(stdout), stderr), (1, results, ""))
            self.assertEqual(list(online.status_all.call_args.args[0]), [other, self.record])
            online.status_all.return_value = results[:1]
            self.assertEqual(self.cli("status", "--all")[0], 0)

    def test_stage_refuses_catalog_source_paths(self):
        self.write(self.record)
        online = ModuleType("tools.upstream")
        online.stage = Mock()
        with patch.dict(sys.modules, {"tools.upstream": online}):
            for source in ("skills", "upstreams/nested"):
                code, stdout, stderr = self.cli("stage", "review-code", "--output", str(self.root / source))
                self.assertEqual((code, stdout), (1, ""))
                self.assertIn("Stage outside skills/ and upstreams/", stderr)
            online.stage.assert_not_called()

    def test_stage_refuses_symlinks_to_catalog_source_paths(self):
        self.write(self.record)
        alias = self.root / "review"
        try:
            alias.symlink_to(self.source, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks unavailable")
        online = ModuleType("tools.upstream")
        online.stage = Mock()
        with patch.dict(sys.modules, {"tools.upstream": online}):
            self.assertEqual(self.cli("stage", "review-code", "--output", str(alias))[0], 1)
        online.stage.assert_not_called()
