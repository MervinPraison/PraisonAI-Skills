"""Validate and package portable skill folders."""
import argparse
import hashlib
import re
import sys
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit
from zipfile import ZIP_STORED, ZipFile, ZipInfo

import yaml

ROOT = Path(__file__).resolve().parents[1]
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
FRONTMATTER = re.compile(r"\A---\s*\n(.*?)\n---[ \t]*\n(.+)\Z", re.DOTALL)
LINK = re.compile(r"\[[^]\n]*\]\(([^)\s]+)\)")


class UniqueLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        result = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            if not isinstance(key, str) or key in result:
                raise ValueError(f"Invalid or duplicate frontmatter key: {key}")
            result[key] = self.construct_object(value_node, deep=deep)
        return result


def check_skill(folder):
    if folder.is_symlink():
        raise ValueError(f"{folder}: skill folders must be real directories")
    skill_file = folder / "SKILL.md"
    if skill_file.is_symlink():
        raise ValueError(f"{skill_file}: symbolic links are not allowed")
    match = FRONTMATTER.match(skill_file.read_text(encoding="utf-8"))
    if not match:
        raise ValueError(f"{skill_file}: expected YAML frontmatter and instructions")

    metadata = yaml.load(match[1], Loader=UniqueLoader)
    if not isinstance(metadata, dict):
        raise ValueError(f"{skill_file}: frontmatter must be a mapping")
    allowed = {"name", "description", "license", "compatibility", "metadata"}
    unexpected = metadata.keys() - allowed
    if unexpected:
        raise ValueError(f"{skill_file}: unsupported fields {', '.join(sorted(unexpected))}")
    name = metadata.get("name")
    if name != folder.name or len(name) > 64 or not SLUG.fullmatch(name):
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

    seen = set()
    files = []
    for path in sorted(folder.rglob("*")):
        relative = path.relative_to(folder).as_posix()
        if path.is_symlink() or relative.casefold() in seen:
            raise ValueError(f"{path}: symbolic link or case-insensitive filename collision")
        seen.add(relative.casefold())
        if path.is_file():
            files.append(path)
            if path.suffix.lower() == ".md":
                validate_links(folder, path)
        elif not path.is_dir():
            raise ValueError(f"{path}: expected a normal file or directory")
    return files


def validate_links(folder, document):
    for target in LINK.findall(document.read_text(encoding="utf-8")):
        link = urlsplit(target)
        if link.scheme in {"https", "http", "mailto"} or (not link.path and link.fragment):
            continue
        relative = unquote(link.path)
        path = PurePosixPath(relative)
        if link.scheme or link.netloc or path.is_absolute() or "\\" in relative:
            raise ValueError(f"{document}: invalid link {target}")
        resolved = (document.parent / relative).resolve()
        if not resolved.is_relative_to(folder.resolve()) or not resolved.exists():
            raise ValueError(f"{document}: link is missing or outside the skill: {target}")


def check(root):
    folders = sorted(path for path in (root / "skills").iterdir() if path.is_dir() or path.is_symlink())
    if not folders:
        raise ValueError("Add at least one skill under skills/")
    return {folder: check_skill(folder) for folder in folders}


def build(root, output):
    skills = check(root)
    license_text = (root / "LICENSE").read_bytes()
    output.mkdir(parents=True, exist_ok=True)
    checksums = []
    for folder, files in skills.items():
        zip_path = output / f"{folder.name}.zip"
        with ZipFile(zip_path, "w") as archive:
            for path in files:
                write_member(archive, path.relative_to(folder).as_posix(), path.read_bytes())
            if not (folder / "LICENSE").is_file():
                write_member(archive, "LICENSE", license_text)
        checksums.append(f"{hashlib.sha256(zip_path.read_bytes()).hexdigest()}  {zip_path.name}")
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
        count = len(check(ROOT)) if args.command == "check" else build(ROOT, args.output)
    except (OSError, ValueError, yaml.YAMLError) as exc:
        print(f"Skills: {exc}", file=sys.stderr)
        return 1
    print(f"{count} skill(s) { 'validated' if args.command == 'check' else 'built' }.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
