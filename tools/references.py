"""Browse pinned references to upstream Agent Skills."""
import argparse
import json
import re
import sys
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
FIELDS = {
    "id", "title", "description", "repository", "path", "skill_name", "commit",
    "branch", "license", "license_path",
}
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
GITHUB_REPOSITORY = re.compile(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*/[A-Za-z0-9._-]{1,100}")
SHA = re.compile(r"[0-9a-f]{40}")
SEGMENT = re.compile(r"[A-Za-z0-9._][A-Za-z0-9._-]*")
WINDOWS_DEVICE = re.compile(r"con|prn|aux|nul|conin\$|conout\$|(?:com|lpt)[1-9¹²³]", re.IGNORECASE)
RESERVED_COMPONENTS = frozenset({"", ".", "..", ".git", ".gitmodules"})
AGENTS = (
    "antigravity", "claude-code", "codex", "cursor", "gemini-cli", "github-copilot",
    "grok", "openclaw",
)


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON field: {key}")
        result[key] = value
    return result


def portable_path(value: str) -> PurePosixPath:
    parts = value.split("/")
    if len(value.encode("utf-8")) > 512 or any(
        part.casefold() in RESERVED_COMPONENTS
        or len(part.encode("utf-8")) > 255
        or part.endswith((".", " "))
        or WINDOWS_DEVICE.fullmatch(part.split(".", 1)[0].rstrip(" "))
        or any(char in '<>:"\\|?*' or ord(char) < 32 or ord(char) == 127 for char in part)
        for part in parts
    ):
        raise ValueError(f"Invalid portable upstream path: {value!r}")
    return PurePosixPath(value)


def validate_path(value, field):
    try:
        portable_path(value)
    except ValueError as exc:
        raise ValueError(f"{field}: {exc}") from exc
    if not all(SEGMENT.fullmatch(segment) for segment in value.split("/")):
        raise ValueError(f"{field}: expected a portable repository-relative path")


def validate_reference(reference, filename):
    if not isinstance(reference, dict):
        raise ValueError("expected a JSON object")
    missing = FIELDS - reference.keys()
    unexpected = reference.keys() - FIELDS
    if missing or unexpected:
        details = []
        if missing:
            details.append(f"missing fields: {', '.join(sorted(missing))}")
        if unexpected:
            details.append(f"unexpected fields: {', '.join(sorted(unexpected))}")
        raise ValueError(", ".join(details))
    for field, value in reference.items():
        if (
            not isinstance(value, str)
            or not value.strip()
            or value.splitlines() != [value]
            or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in value)
        ):
            raise ValueError(f"{field}: expected a non-empty single-line string")
        value.encode("utf-8")
    for field in ("id", "skill_name"):
        value = reference[field]
        if len(value) > 64 or not SLUG.fullmatch(value) or WINDOWS_DEVICE.fullmatch(value):
            raise ValueError(f"{field}: expected a portable lowercase slug of at most 64 characters")
    if reference["id"] != filename:
        raise ValueError("id: must match the reference filename")
    repository = reference["repository"]
    if not GITHUB_REPOSITORY.fullmatch(repository):
        raise ValueError("repository: expected a GitHub owner/repository")
    owner, name = repository.split("/")
    if len(owner) > 39 or name in {".", ".."}:
        raise ValueError("repository: expected a GitHub owner/repository")
    for field in ("path", "license_path"):
        validate_path(reference[field], field)
    if not SHA.fullmatch(reference["commit"]):
        raise ValueError("commit: expected a full lowercase 40-character Git SHA")
    branch = reference["branch"]
    validate_path(branch, "branch")
    if branch == "HEAD" or ".." in branch or any(
        part.startswith(".") or part.endswith(".lock") for part in branch.split("/")
    ):
        raise ValueError("branch: expected a tracking branch name")


def load_references(root: Path) -> dict[str, dict]:
    source = root / "upstreams"
    if source.is_symlink():
        raise ValueError(f"{source}: expected a real directory")
    if not source.exists():
        return {}
    if not source.is_dir():
        raise ValueError(f"{source}: expected a real directory")

    references = {}
    seen = set()
    for path in sorted(source.iterdir(), key=lambda entry: entry.stem):
        try:
            if path.suffix != ".json" or path.is_symlink() or not path.is_file():
                raise ValueError("expected a regular .json reference file")
            reference = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
            validate_reference(reference, path.stem)
            location = (reference["repository"].casefold(), reference["path"])
            if location in seen:
                raise ValueError("repository and path already registered")
        except (OSError, ValueError) as exc:
            raise ValueError(f"{path}: {exc}") from exc
        seen.add(location)
        references[reference["id"]] = reference
    return references


def review_url(reference: dict) -> str:
    return f"https://github.com/{reference['repository']}/tree/{reference['commit']}/{reference['path']}"


def license_url(reference: dict) -> str:
    return f"https://github.com/{reference['repository']}/blob/{reference['commit']}/{reference['license_path']}"


def with_links(reference):
    return {**reference, "review_url": review_url(reference), "license_url": license_url(reference)}


def json_text(value):
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def reference_index(records: dict[str, dict]) -> bytes:
    return json_text({
        "schema_version": 1,
        "references": [with_links(records[key]) for key in sorted(records)],
    }).encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    browse = commands.add_parser("list", help="list locally recorded references")
    browse.add_argument("--json", action="store_true", help="print the machine-readable index")
    browse.add_argument("--search", metavar="TEXT", help="filter by skill name, publisher, or description")
    commands.add_parser("show", help="show an exact source pin").add_argument("id")
    tracking = commands.add_parser("status", help="check upstream tracking branches")
    selection = tracking.add_mutually_exclusive_group(required=True)
    selection.add_argument("id", nargs="?")
    selection.add_argument("--all", action="store_true", help="check all references")
    staging = commands.add_parser("stage", help="stage the selected pinned source for review")
    staging.add_argument("id")
    staging.add_argument("--output", type=Path, required=True)
    install = commands.add_parser(
        "install-command", help="print an optional GitHub CLI command without running it",
        epilog="For PraisonAI or Hermes, use the stage command and install the resulting directory locally.",
    )
    install.add_argument("id")
    install.add_argument("--agent", choices=AGENTS, required=True)

    args = parser.parse_args()
    try:
        records = load_references(ROOT)
        if args.command == "list":
            if args.search:
                query = args.search.strip().casefold()
                records = {
                    key: record for key, record in records.items()
                    if any(query in record[field].casefold() for field in (
                        "id", "skill_name", "title", "description", "repository",
                    ))
                }
            if args.json:
                print(reference_index(records).decode("utf-8"), end="")
            else:
                for reference in records.values():
                    print(f"{reference['id']}\t{reference['title']}")
            return 0

        if args.command == "status" and args.all:
            from .upstream import status_all

            results = status_all(records.values())
            print(json_text(results), end="")
            return int(any(result["status"] == "unavailable" for result in results))

        if args.id not in records:
            available = ", ".join(records) or "none"
            raise ValueError(f"unknown reference {args.id!r}. Available: {available}")
        reference = records[args.id]
        if args.command == "show":
            print(json_text(with_links(reference)), end="")
        elif args.command == "status":
            from .upstream import status

            result = status(reference)
            print(json_text(result), end="")
            return int(result["status"] == "unavailable")
        elif args.command == "stage":
            from .upstream import stage

            output = args.output.resolve()
            if any(output.is_relative_to((ROOT / source).resolve()) for source in ("skills", "upstreams")):
                raise ValueError("Stage outside skills/ and upstreams/, in a separate review directory")
            print(stage(reference, args.output))
        elif args.command == "install-command":
            if PurePosixPath(reference["path"]).name != reference["skill_name"]:
                raise ValueError("The source folder and declared name differ. Use stage to install the correct folder name")
            print(
                f"gh skill install {reference['repository']} {reference['path']}/SKILL.md "
                f"--pin {reference['commit']} --agent {args.agent} --scope project"
            )
    except (OSError, ValueError, TypeError) as exc:
        print(f"References: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
