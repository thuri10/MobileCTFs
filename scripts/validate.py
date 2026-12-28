#!/usr/bin/env python3
"""Validate the MobileCTFs catalog, index, checksums, links, and archives."""

from __future__ import annotations

import difflib
import json
import lzma
import re
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

import common

ROOT = common.ROOT


def fail(errors: list[str], message: str) -> None:
    errors.append(message)
    print(f"ERROR: {message}")


def check_index(entries: list[dict], errors: list[str]) -> None:
    expected = common.render_readme(entries)
    actual = (ROOT / "README.md").read_text(encoding="utf-8")
    if expected != actual:
        diff = "".join(
            list(difflib.unified_diff(actual.splitlines(True), expected.splitlines(True), fromfile="README.md", tofile="expected README.md"))[:80]
        )
        fail(errors, "README.md is out of date; run scripts/sync.py or scripts/rebuild.py")
        print(diff)
    links = re.findall(r"^\| \[[^\]]+\]\((ctfs/[^)]+)\)", actual, re.M)
    for link in links:
        if not (ROOT / link).is_dir():
            fail(errors, f"README link points to a missing directory: {link}")
    if len(links) != len(entries):
        fail(errors, f"README has {len(links)} challenge rows, expected {len(entries)}")


def check_frontmatter(entries: list[dict], errors: list[str]) -> None:
    seen = set()
    required = ("ctf", "year", "category", "challenge", "platform", "author", "difficulty", "flag_format", "source_url", "upstream_commit", "writeups")
    for entry in entries:
        if entry["flat"] or entry["path"] in seen:
            continue
        seen.add(entry["path"])
        readme = common.CTFS / entry["path"] / "README.md"
        if not readme.is_file():
            readme = common.CTFS / entry["path"] / "readme.md"
        if not readme.is_file():
            fail(errors, f"missing README.md for {entry['path']}")
            continue
        meta, _ = common.split_frontmatter(readme.read_text(encoding="utf-8"))
        if not meta:
            fail(errors, f"missing YAML frontmatter in {readme.relative_to(ROOT)}")
            continue
        for key in required:
            if key not in meta:
                fail(errors, f"frontmatter in {readme.relative_to(ROOT)} is missing '{key}'")
        expected = common.generated_frontmatter(entry, meta)
        for key in ("ctf", "year", "category", "challenge", "platform", "source_url", "upstream_commit"):
            if meta.get(key) != expected.get(key):
                fail(errors, f"frontmatter '{key}' in {readme.relative_to(ROOT)} is {meta.get(key)!r}, expected {expected.get(key)!r}")


def check_catalog(entries: list[dict], provenance: dict, errors: list[str]) -> None:
    expected = common.catalog_json(common.build_catalog(entries, provenance))
    for rel in ("catalog.json", "docs/catalog.json"):
        path = ROOT / rel
        if not path.is_file():
            fail(errors, f"missing {rel}")
        elif path.read_text(encoding="utf-8") != expected:
            fail(errors, f"{rel} is out of date; run scripts/sync.py or scripts/rebuild.py")


def check_checksums(errors: list[str]) -> None:
    path = ROOT / "checksums.sha256"
    expected = common.build_checksums()
    if not path.is_file():
        fail(errors, "missing checksums.sha256")
        return
    actual = path.read_text(encoding="utf-8")
    if actual != expected:
        fail(errors, "checksums.sha256 does not match current ctfs/ contents")
    for line in actual.splitlines():
        if not re.fullmatch(r"[0-9a-f]{64}  ctfs/.+", line):
            fail(errors, f"malformed checksum line: {line[:100]}")
            break


def check_duplicates(errors: list[str], warnings: list[str]) -> None:
    allow_path = ROOT / "scripts" / "duplicate-allowlist.json"
    allowed = {}
    if allow_path.is_file():
        data = json.loads(allow_path.read_text(encoding="utf-8"))
        for group in data.get("groups", []):
            allowed[group["sha256"]] = (sorted(group["paths"]), group.get("reason", ""))
    groups = defaultdict(list)
    for rel in common.all_ctfs_files():
        if not common.is_mobile(rel):
            continue
        full = common.CTFS / rel
        groups[common.sha256_file(str(full))].append(f"ctfs/{rel}")
    matched_allow = set()
    for digest, paths in sorted(groups.items()):
        if len(paths) < 2:
            continue
        paths = sorted(paths)
        if digest in allowed and allowed[digest][0] == paths:
            matched_allow.add(digest)
            warnings.append(f"allowlisted duplicate SHA-256 {digest[:12]}…: {', '.join(paths)}")
        else:
            fail(errors, f"duplicate mobile artifacts with SHA-256 {digest}: {', '.join(paths)}")
    for digest, (paths, _) in allowed.items():
        if digest not in matched_allow:
            warnings.append(f"duplicate allowlist entry no longer matches current files: {digest[:12]}… ({len(paths)} paths)")


def check_archives(errors: list[str], warnings: list[str]) -> None:
    allow_path = ROOT / "scripts" / "archive-issue-allowlist.json"
    allowed = {}
    if allow_path.is_file():
        data = json.loads(allow_path.read_text(encoding="utf-8"))
        for issue in data.get("issues", []):
            allowed[(issue["path"], issue["sha256"])] = issue.get("reason", "")
    for rel in common.all_ctfs_files():
        if not common.is_mobile(rel):
            continue
        full = common.CTFS / rel
        repo_path = f"ctfs/{rel}"
        if not full.is_file() or full.stat().st_size == 0:
            fail(errors, f"missing or empty artifact: {repo_path}")
            continue
        digest = common.sha256_file(str(full))
        problem = None
        try:
            if full.name.lower().endswith(".apk.xz"):
                with lzma.open(full, "rb") as f:
                    head = f.read(4)
                    while f.read(1024 * 1024):
                        pass
                if head[:2] != b"PK":
                    problem = "decompressed payload is not a ZIP/APK"
            elif full.name.lower().endswith((".apk", ".ipa", ".aab", ".apks")):
                with zipfile.ZipFile(full) as zf:
                    bad = zf.testzip()
                    if bad is not None:
                        problem = f"CRC failure in archive member {bad}"
        except Exception as exc:
            problem = f"{type(exc).__name__}: {exc}"
        if problem:
            if (repo_path, digest) in allowed:
                warnings.append(f"allowlisted archive issue in {repo_path}: {problem}")
            else:
                fail(errors, f"unreadable archive {repo_path}: {problem}")


def main() -> int:
    provenance = common.load_provenance()
    entries = common.build_entries(provenance)
    errors: list[str] = []
    warnings: list[str] = []
    check_index(entries, errors)
    check_frontmatter(entries, errors)
    check_catalog(entries, provenance, errors)
    check_checksums(errors)
    check_duplicates(errors, warnings)
    check_archives(errors, warnings)
    for warning in warnings:
        print(f"WARNING: {warning}")
    if errors:
        print(f"\nValidation failed with {len(errors)} error(s).")
        return 1
    print(
        f"Validation passed: {len(entries)} challenges, "
        f"{len({e['ctf'] for e in entries})} CTFs, "
        f"{len(common.all_ctfs_files())} files, {len(warnings)} warning(s)."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
