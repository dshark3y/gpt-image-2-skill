#!/usr/bin/env python3
"""Build a deterministic, secret-free GPT Image skill archive."""

from __future__ import annotations

import argparse
import re
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_ROOT = ROOT / "gpt-image"
PACKAGE_FILES = (
    "SKILL.md",
    "agents/openai.yaml",
    "references/prompting-guide.md",
    "scripts/_common.py",
    "scripts/configure.py",
    "scripts/edit.py",
    "scripts/generate.py",
)
SECRET_RULES = {
    "private key": re.compile(rb"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "OpenAI API key": re.compile(rb"\bsk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{20,}\b"),
    "GitHub token": re.compile(rb"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}\b"),
    "AWS access key": re.compile(rb"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
}


def package_entries() -> list[tuple[str, bytes]]:
    entries: list[tuple[str, bytes]] = []
    for relative in PACKAGE_FILES:
        source = SKILL_ROOT / relative
        if not source.is_file():
            raise ValueError(f"Required package file is missing: {source}")
        data = source.read_bytes()
        for rule, pattern in SECRET_RULES.items():
            if pattern.search(data):
                raise ValueError(f"Blocked {rule} pattern in gpt-image/{relative}")
        entries.append((f"gpt-image/{relative}", data))
    return sorted(entries)


def build_archive(output: Path, *, force: bool = False) -> Path:
    if output.suffix.lower() not in {".zip", ".skill"}:
        raise ValueError("--output must end in .zip or .skill")
    if output.exists() and not force:
        raise ValueError(f"Refusing to replace {output}; add --force to replace it.")
    output.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.NamedTemporaryFile(dir=output.parent, delete=False) as temporary:
        temporary_path = Path(temporary.name)
    try:
        with zipfile.ZipFile(temporary_path, "w", compression=zipfile.ZIP_STORED) as archive:
            for archive_path, data in package_entries():
                info = zipfile.ZipInfo(archive_path, date_time=(1980, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_STORED
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                archive.writestr(info, data)
        temporary_path.replace(output)
    except BaseException:
        temporary_path.unlink(missing_ok=True)
        raise
    return output


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist" / "gpt-image.skill")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    try:
        output = build_archive(args.output, force=args.force)
    except (OSError, ValueError) as error:
        parser.exit(2, f"Error: {error}\n")
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
