"""Read and stage one pinned upstream Agent Skill without a checkout."""

import os
import shutil
import subprocess
import unicodedata
from contextlib import contextmanager
from functools import cache
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory, TemporaryFile
from urllib.parse import urlsplit

from .references import portable_path, validate_reference
from .skills import parse_frontmatter, validate_links

_GIT_TIMEOUT = 45
_MAX_FILES = 128
_MAX_FILE_BYTES = 2 * 1024 * 1024
_MAX_TOTAL_BYTES = 8 * 1024 * 1024
_MAX_TREE_BYTES = 256 * 1024
_DOCUMENT_SUFFIXES = frozenset({
    ".adoc", ".csv", ".gif", ".jpeg", ".jpg", ".json", ".markdown", ".md", ".png",
    ".rst", ".toml", ".tsv", ".txt", ".webp", ".xml", ".yaml", ".yml",
})
_DOCUMENT_NAMES = frozenset({"authors", "changelog", "copying", "license", "notice", "readme"})
_INHERITED_ENV = frozenset({
    "PATH", "PATHEXT", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "TMPDIR",
    "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY",
    "SSL_CERT_FILE", "SSL_CERT_DIR", "CURL_CA_BUNDLE", "REQUESTS_CA_BUNDLE",
})


def _validate_reference(reference):
    if not isinstance(reference, dict):
        raise ValueError("Expected an upstream reference mapping")
    validate_reference(reference, reference.get("id"))


def _remote_url(repository: str) -> str:
    return f"https://github.com/{repository}.git"


class _Git:
    def __init__(self, root: Path, url: str):
        self.root = root
        self.url = url
        self.env = {
            key: value for key, value in os.environ.items()
            if key.upper() in _INHERITED_ENV
        }
        self.env.update(
            HOME=str(root), USERPROFILE=str(root), XDG_CONFIG_HOME=str(root),
            GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull,
            GIT_ATTR_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0", GIT_ALLOW_PROTOCOL=urlsplit(url).scheme,
        )

    def run(self, *args, limit: int = 4096) -> bytes:
        # Keep command output off the heap until its size is known.
        with TemporaryFile() as output:
            try:
                process = subprocess.run(
                    ["git", "--literal-pathspecs", "-c", "credential.helper=", "-c",
                     "http.followRedirects=false", *args],
                    cwd=self.root, env=self.env, stdin=subprocess.DEVNULL,
                    stdout=output, stderr=subprocess.DEVNULL, timeout=_GIT_TIMEOUT,
                )
            except subprocess.TimeoutExpired as exc:
                raise ValueError(f"Git {args[0]} timed out") from exc
            if process.returncode:
                raise ValueError(f"Git {args[0]} failed for the upstream reference")
            if output.tell() > limit:
                raise ValueError(f"Git {args[0]} output exceeds its size limit")
            output.seek(0)
            return output.read()

    def fetch(self, ref: str) -> str:
        self.run("fetch", "--quiet", "--no-tags", "--no-recurse-submodules", "--depth=1", "--", self.url, ref)
        return self.run("rev-parse", "--verify", "FETCH_HEAD^{commit}").decode("ascii").strip()


@contextmanager
def _read_repository(repository):
    with TemporaryDirectory(prefix="praisonai-skill-git-") as temp:
        git = _Git(Path(temp), _remote_url(repository))
        git.run("init", "--quiet", "--bare", "--template=")
        yield git


def _exact_object(git, commit, path, expected_mode):
    listing = git.run("ls-tree", "-z", commit, "--", path)
    if not listing:
        return None
    if listing.count(b"\0") != 1:
        raise ValueError(f"Expected one exact upstream path: {path}")
    info, actual = listing[:-1].split(b"\t", 1)
    mode, _, object_id = info.split()
    if actual.decode("utf-8") == path and mode == expected_mode:
        return object_id.decode("ascii")
    return None


def _selected_objects(git, commit, reference):
    return (
        _exact_object(git, commit, reference["path"], b"040000"),
        _exact_object(git, commit, reference["license_path"], b"100644"),
    )


def _status(reference, git, fetch):
    pin = reference["commit"]
    branch = reference["branch"]
    result = {"id": reference["id"], "commit": pin, "latest_commit": None}
    try:
        fetched, error = fetch(pin)
        if error:
            raise ValueError(f"Could not fetch pinned commit {pin}: {error}")
        if fetched != pin:
            raise ValueError("Fetched commit did not match the upstream pin")
        pinned = _selected_objects(git, pin, reference)
        if None in pinned:
            raise ValueError("Pinned commit is missing the skill directory or license file")
        latest, error = fetch(f"refs/heads/{branch}")
        if error:
            raise ValueError(f"Could not fetch tracking branch {branch}: {error}")
        result["latest_commit"] = latest
        updated = _selected_objects(git, latest, reference)
        if None in updated:
            raise ValueError("Tracking branch is missing the skill or license")
        return {**result, "status": "current" if pinned == updated else "update-available"}
    except (OSError, ValueError) as exc:
        return {**result, "status": "unavailable", "reason": str(exc)}


def _repository_status(references):
    with _read_repository(references[0]["repository"]) as git:
        @cache
        def fetch(ref):
            try:
                return git.fetch(ref), None
            except (OSError, ValueError) as exc:
                return None, str(exc)

        return [_status(reference, git, fetch) for reference in references]


def status_all(references) -> list[dict]:
    """Check all references, sharing pinned and tracked fetches per repository."""
    records = list(references)
    repositories = {}
    for reference in records:
        _validate_reference(reference)
        repositories.setdefault(reference["repository"].casefold(), []).append(reference)

    results = {}
    for group in repositories.values():
        try:
            checked = _repository_status(group)
        except (OSError, ValueError) as exc:
            checked = [
                {"id": reference["id"], "commit": reference["commit"], "latest_commit": None,
                 "status": "unavailable", "reason": str(exc)}
                for reference in group
            ]
        results.update((result["id"], result) for result in checked)
    return [results[reference["id"]] for reference in records]


def status(reference: dict) -> dict:
    """Compare the selected skill and license with the tracking branch."""
    return status_all([reference])[0]


def _stageable_files(git, tree):
    listing = git.run("ls-tree", "-r", "-t", "-l", "-z", tree, limit=_MAX_TREE_BYTES)
    seen = set()
    files = {}
    total = 0
    for entry in listing.rstrip(b"\0").split(b"\0"):
        if not entry:
            continue
        info, raw_name = entry.split(b"\t", 1)
        mode, _, object_id, size = info.split()
        name = portable_path(raw_name.decode("utf-8"))
        portable_key = unicodedata.normalize("NFC", name.as_posix()).casefold()
        if portable_key in seen:
            raise ValueError(f"Case-insensitive filename collision: {name}")
        seen.add(portable_key)
        if any(part.casefold() == "scripts" for part in name.parts):
            raise ValueError(f"Script directories are unsupported: {name}")
        if mode == b"040000":
            continue
        if mode != b"100644":
            raise ValueError(f"Expected a regular nonexecutable file: {name}")
        if name.suffix.lower() not in _DOCUMENT_SUFFIXES and name.name.lower() not in _DOCUMENT_NAMES:
            raise ValueError(f"Unsupported file type for an instruction-first skill: {name}")
        size = int(size)
        total += size
        if size > _MAX_FILE_BYTES or total > _MAX_TOTAL_BYTES or len(files) >= _MAX_FILES:
            raise ValueError("Upstream skill exceeds the staged file count or size limit")
        files[name] = (object_id.decode("ascii"), size)
    return files


def _read_file(git, path, entry):
    object_id, size = entry
    content = git.run("cat-file", "blob", object_id, limit=size)
    if len(content) != size:
        raise ValueError(f"Unexpected upstream blob size: {path}")
    if content.startswith((b"#!", b"\xef\xbb\xbf#!", b"\x7fELF")):
        raise ValueError(f"Unexpected executable content: {path}")
    if content.startswith(b"version https://git-lfs.github.com/spec/v1\n"):
        raise ValueError(f"Git LFS assets are unsupported: {path}")
    return content


def _validate_skill(content, name):
    markdown = content.decode("utf-8").replace("\r\n", "\n")
    metadata, instructions = parse_frontmatter(markdown, "SKILL.md", name)
    if metadata.get("metadata", {}).keys() & {"openclaw", "clawdbot", "moltbot"}:
        raise ValueError("SKILL.md: host-specific installer metadata is unsupported")
    return instructions


def _ensure_available(output, name):
    if output.exists() and any(entry.name.casefold() == name.casefold() for entry in output.iterdir()):
        raise ValueError(f"Destination already exists: {output / name}")


def stage(reference: dict, output: Path) -> Path:
    """Stage the exact reviewed skill folder for manual or native installation."""
    _validate_reference(reference)
    output = Path(output)
    name = reference["skill_name"]
    destination = output / name
    _ensure_available(output, name)
    pin = reference["commit"]
    with _read_repository(reference["repository"]) as git:
        if git.fetch(pin) != pin:
            raise ValueError("Fetched commit did not match the upstream pin")
        tree, license_blob = _selected_objects(git, pin, reference)
        if tree is None or license_blob is None:
            raise ValueError("Pinned commit is missing the skill directory or license file")
        files = _stageable_files(git, tree)
        skill = PurePosixPath("SKILL.md")
        if skill not in files:
            raise ValueError("Pinned skill directory must contain SKILL.md")
        content = _read_file(git, skill, files[skill])
        instructions = _validate_skill(content, name)
        output.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=output, prefix=".skill-stage-") as temp:
            staging = Path(temp)
            validate_links(staging, staging / skill, instructions, {path.as_posix() for path in files})
            files.pop(skill)
            (staging / skill).write_bytes(content)
            for path, entry in files.items():
                target = staging / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(_read_file(git, path, entry))
            _ensure_available(output, name)
            destination.mkdir()
            try:
                # Publish the discovery marker after its supporting files.
                for child in sorted(staging.iterdir(), key=lambda item: item.name == skill.name):
                    child.rename(destination / child.name)
            except BaseException:
                shutil.rmtree(destination)
                raise
    return destination
