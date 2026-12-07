#!/usr/bin/env python3
"""Fail when a publication candidate contains known private runtime artifacts."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

DENIED_NAMES = {
    ".env",
    "auth.json",
    "state.db",
    "USER.md",
    "MEMORY.md",
    "SOUL.md",
}
DENIED_PARTS = {"sessions", "logs", "cache", "resumes", "applications", "Obsidian Vault"}
TEXT_PATTERNS = {
    "private key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "GitHub token": re.compile(r"gh[pousr]_[A-Za-z0-9_]{20,}"),
    "AWS access key": re.compile(r"AKIA[0-9A-Z]{16}"),
    "JWT": re.compile(r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"),
    "live home path": re.compile(r"/Users/[A-Za-z0-9._-]+/"),
}
SKIP_DIRS = {".git", "__pycache__"}


def iter_files() -> list[Path]:
    return sorted(
        path
        for path in ROOT.rglob("*")
        if path.is_file() and not any(part in SKIP_DIRS for part in path.parts)
    )


def scan() -> list[str]:
    errors: list[str] = []
    for path in iter_files():
        rel = path.relative_to(ROOT)
        if path.name in DENIED_NAMES or any(part in DENIED_PARTS for part in rel.parts):
            errors.append(f"denied path: {rel}")
            continue
        data = path.read_bytes()
        if b"\0" in data[:4096]:
            continue
        text = data.decode("utf-8", errors="replace")
        for label, pattern in TEXT_PATTERNS.items():
            if pattern.search(text):
                errors.append(f"{label}: {rel}")
    return errors


def main() -> int:
    errors = scan()
    if errors:
        print("Repository verification failed:")
        for error in errors:
            print(f"- {error}")
        return 1
    print(f"Repository verification passed: {len(iter_files())} files scanned")
    return 0


if __name__ == "__main__":
    sys.exit(main())
