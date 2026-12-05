"""Validate and package portable skill folders."""
import argparse
import hashlib
import re
import sys
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit
from zipfile import ZIP_STORED, ZipFile, ZipInfo

import yaml
from markdown_it import MarkdownIt

from .references import load_references, reference_index

ROOT = Path(__file__).resolve().parents[1]
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
FRONTMATTER = re.compile(r"\A---\s*\n(.*?)\n---[ \t]*\n(.+)\Z", re.DOTALL)
WINDOWS_DEVICE = re.compile(r"con|prn|aux|nul|(?:com|lpt)[1-9¹²³]", re.IGNORECASE)
MARKDOWN = MarkdownIt("commonmark", {"html": False})
# Inspect destinations even if the renderer would decline to render them.
MARKDOWN.validateLink = lambda _target: True


class UniqueLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        result = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            if not isinstance(key, str) or key in result:
                raise ValueError(f"Invalid or duplicate frontmatter key: {key}")
            result[key] = self.construct_object(value_node, deep=deep)
        return result


def parse_frontmatter(text, skill_file, expected_name):
    match = FRONTMATTER.match(text)
    if not match:
        raise ValueError(f"{skill_file}: expected YAML frontmatter and instructions")

    try:
        metadata = yaml.load(match[1], Loader=UniqueLoader)
    except yaml.YAMLError as exc:
        raise ValueError(f"{skill_file}: invalid YAML frontmatter") from exc
    if not isinstance(metadata, dict):
        raise ValueError(f"{skill_file}: frontmatter must be a mapping")
    allowed = {"name", "description", "license", "compatibility", "metadata"}
    unexpected = metadata.keys() - allowed
    if unexpected:
        raise ValueError(f"{skill_file}: unsupported fields {', '.join(sorted(unexpected))}")
    name = metadata.get("name")
    if name != expected_name or len(name) > 64 or not SLUG.fullmatch(name):
        raise ValueError(f"{skill_file}: name must match the lowercase hyphenated folder name")
    for field, limit in (("description", 1024), ("compatibility", 500), ("license", None)):
        if field not in metadata and field != "description":
            continue
        value = metadata.get(field)
        if not isinstance(value, str) or not value.strip() or (limit and len(value) > limit):
            raise ValueError(f"{skill_file}: invalid {field}")
    custom = metadata.get("metadata", {})
    if not isinstance(custom, dict) or any(
        key.startswith("github-") or not isinstance(value, str) for key, value in custom.items()
    ):
        raise ValueError(f"{skill_file}: metadata must contain portable string values")
    if not match[2].strip():
        raise ValueError(f"{skill_file}: instructions are empty")
    return metadata, match[2]


def check_skill(folder):
    """Return the validated archive inventory, including the bundled license."""
    if folder.is_symlink():
        raise ValueError(f"{folder}: skill folders must be real directories")
    check_filename(folder)
    skill_file = folder / "SKILL.md"
    if skill_file.is_symlink() or not any(path.name == "SKILL.md" and path.is_file() for path in folder.iterdir()):
        raise ValueError(f"{skill_file}: expected a regular file named SKILL.md")
    metadata, instructions = parse_frontmatter(skill_file.read_text(encoding="utf-8"), skill_file, folder.name)

    seen = set()
    members = {}
    for path in sorted(folder.rglob("*"), key=lambda member: member.relative_to(folder).parts):
        check_filename(path)
        relative = path.relative_to(folder).as_posix()
        if path.is_symlink() or relative.casefold() in seen:
            raise ValueError(f"{path}: symbolic link or case-insensitive filename collision")
        seen.add(relative.casefold())
        if path.is_file():
            members[relative] = path
        elif not path.is_dir():
            raise ValueError(f"{path}: expected a normal file or directory")

    declaration = metadata.get("license", "MIT")
    has_license = declaration in members or any(
        member in members for member in ("LICENSE", "LICENSE.txt", "LICENSE.md")
    )
    if not has_license:
        if declaration != "MIT":
            raise ValueError(f"{skill_file}: bundle a license file for {declaration}")
        if "license" in seen:
            raise ValueError(f"{folder}: name the bundled file LICENSE with matching case")
        members["LICENSE"] = None

    for path in members.values():
        if path is not None and path.suffix.lower() == ".md":
            text = instructions if path == skill_file else path.read_text(encoding="utf-8")
            validate_links(folder, path, text, members)
    return members


def check_filename(path):
    name = path.name
    if (
        name.endswith((" ", "."))
        or WINDOWS_DEVICE.fullmatch(name.split(".", 1)[0])
        or any(char in '<>:"\\|?*' or ord(char) < 32 for char in name)
    ):
        raise ValueError(f"{path}: filename is incompatible with Windows")


def link_destinations(tokens):
    for token in tokens:
        if token.type == "link_open":
            yield token.attrGet("href")
        elif token.type == "image":
            yield token.attrGet("src")
        if token.children:
            yield from link_destinations(token.children)


def validate_links(folder, document, text, members):
    for target in link_destinations(MARKDOWN.parse(text)):
        link = urlsplit(target)
        if link.scheme in {"https", "http", "mailto"} or (not link.path and link.fragment):
            continue
        relative = unquote(link.path)
        path = PurePosixPath(relative)
        if link.scheme or link.netloc or path.is_absolute() or "\\" in relative:
            raise ValueError(f"{document}: invalid link {target}")
        resolved = (document.parent / relative).resolve()
        root = folder.resolve()
        if not resolved.is_relative_to(root):
            raise ValueError(f"{document}: link is missing or outside the skill: {target}")
        name = resolved.relative_to(root).as_posix()
        if name != "." and name not in members and not any(
            member.startswith(name + "/") for member in members
        ):
            raise ValueError(f"{document}: link is missing or outside the skill: {target}")


def check(root):
    source = root / "skills"
    if source.is_symlink():
        raise ValueError(f"{source}: expected a real directory")
    folders = sorted(path for path in source.iterdir() if path.is_dir() or path.is_symlink())
    if not folders:
        raise ValueError("Add at least one skill under skills/")
    return {folder: check_skill(folder) for folder in folders}


def build(root, output):
    skills = check(root)
    references = reference_index(load_references(root))
    license_text = (root / "LICENSE").read_bytes()
    target = output.resolve()
    if any(target.is_relative_to((root / directory).resolve()) for directory in ("skills", "upstreams")):
        raise ValueError("Build output must be outside the skills and upstreams source directories")
    expected = {"SHA256SUMS", "references.json", *(f"{folder.name}.zip" for folder in skills)}
    if output.exists() and any(
        item.name not in expected or item.is_symlink() or not item.is_file() for item in output.iterdir()
    ):
        raise ValueError(f"{output}: use an output directory without stale or unexpected files")
    output.mkdir(parents=True, exist_ok=True)
    checksums = []
    for folder, members in skills.items():
        zip_path = output / f"{folder.name}.zip"
        with ZipFile(zip_path, "w") as archive:
            for name, path in members.items():
                write_member(archive, name, license_text if path is None else path.read_bytes())
        checksums.append(f"{hashlib.sha256(zip_path.read_bytes()).hexdigest()}  {zip_path.name}")
    (output / "references.json").write_bytes(references)
    checksums.append(f"{hashlib.sha256(references).hexdigest()}  references.json")
    (output / "SHA256SUMS").write_bytes(("\n".join(checksums) + "\n").encode())
    return len(skills)


def write_member(archive, name, content):
    info = ZipInfo(name)
    info.create_system = 3
    info.external_attr = 0o100644 << 16
    archive.writestr(info, content, compress_type=ZIP_STORED)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check")
    commands.add_parser("build").add_argument("--output", type=Path, default=Path("dist"))
    args = parser.parse_args()
    try:
        if args.command == "check":
            count = len(check(ROOT))
            references = load_references(ROOT)
            print(f"{len(references)} upstream reference(s) validated.")
        else:
            count = build(ROOT, args.output)
    except (OSError, ValueError, yaml.YAMLError) as exc:
        print(f"Skills: {exc}", file=sys.stderr)
        return 1
    print(f"{count} skill(s) { 'validated' if args.command == 'check' else 'built' }.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
