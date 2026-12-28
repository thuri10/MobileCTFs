#!/usr/bin/env python3
"""Sync mobile mobile challenges from sajjadium/ctf-archives.

Handles upstream CTF directory renames, copies only changed/new files, preserves
README frontmatter, regenerates the index/catalog/checksums, and validates.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import common

ROOT = common.ROOT
CTFS = common.CTFS


def run_git(args: list[str], cwd: Path | None = None, input_text: str | None = None) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=str(cwd) if cwd else None,
        input=input_text,
        text=True,
        capture_output=True,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"git {' '.join(args)} failed ({result.returncode}):\n{result.stderr.strip()}"
        )
    return result.stdout


def git_blob_hash_file(path: Path) -> str:
    h = hashlib.sha1()
    h.update(f"blob {path.stat().st_size}\0".encode("ascii"))
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def strip_frontmatter_bytes(data: bytes) -> bytes:
    if data.startswith(b"---\n"):
        end = data.find(b"\n---\n", 4)
        if end != -1:
            return data[end + 5 :]
    return data


def load_upstream_tree(source: Path) -> dict[str, str]:
    raw = subprocess.check_output(
        ["git", "-C", str(source), "ls-tree", "-r", "-z", "HEAD", "--", "ctfs"]
    )
    tree: dict[str, str] = {}
    for item in raw.split(b"\0"):
        if not item:
            continue
        meta, path_b = item.split(b"\t", 1)
        _, obj_type, sha = meta.decode("ascii").split()
        if obj_type != "blob":
            continue
        path = path_b.decode("utf-8", errors="surrogateescape")
        tree[path[5:]] = sha
    return tree


def select_upstream_files(tree: dict[str, str]) -> tuple[set[str], set[str], set[str]]:
    selected_files: set[str] = set()
    normal_dirs: set[str] = set()
    flat_artifacts: set[str] = set()
    for rel in tree:
        if not common.is_mobile(rel):
            continue
        if rel.startswith(common.SPECIAL_DELETED_DIR + "/"):
            if rel == common.SPECIAL_DELETED_ARTIFACT:
                selected_files.add(rel)
                normal_dirs.add(common.SPECIAL_DELETED_DIR)
            continue
        parent = rel.rsplit("/", 1)[0]
        if parent in common.FLAT_EVENT_DIRS and rel.count("/") == 2:
            selected_files.add(rel)
            flat_artifacts.add(rel)
            continue
        normal_dirs.add(parent)
    special_single_dirs = {"Codegate/2018/Quals"}
    for d in sorted(normal_dirs):
        if d == common.SPECIAL_DELETED_DIR:
            continue
        prefix = d + "/"
        if d in special_single_dirs:
            # This stage folder contains many unrelated non-mobile challenges.
            # Keep only the mobile artifact and its README from upstream.
            for rel in tree:
                if rel.rsplit("/", 1)[0] == d and (
                    common.is_mobile(rel) or os.path.basename(rel) == "README.md"
                ):
                    selected_files.add(rel)
            continue
        for rel in tree:
            if rel.startswith(prefix):
                selected_files.add(rel)
    return selected_files, normal_dirs, flat_artifacts


def detect_and_apply_renames(normal_dirs: set[str], dry_run: bool) -> list[tuple[str, str]]:
    entries = common.build_entries()
    current_dirs = sorted({e["path"] for e in entries if not e["flat"]})
    missing = [d for d in current_dirs if d not in normal_dirs]
    mapping: dict[str, str] = {}
    for old in missing:
        if "/" not in old:
            continue
        suffix = old.split("/", 1)[1]
        candidates = [u for u in normal_dirs if u.split("/", 1)[1] == suffix]
        if len(candidates) == 1:
            mapping[old] = candidates[0]
    applied: list[tuple[str, str]] = []
    for old, new in sorted(mapping.items(), key=lambda kv: kv[0].count("/"), reverse=True):
        src = CTFS / old
        dst = CTFS / new
        if not src.exists():
            continue
        if dst.exists():
            print(f"WARNING: cannot rename {old} -> {new}: destination already exists")
            continue
        print(f"{'would rename' if dry_run else 'renaming'} ctfs/{old} -> ctfs/{new}")
        applied.append((old, new))
        if dry_run:
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        try:
            run_git(["mv", f"ctfs/{old}", f"ctfs/{new}"], cwd=ROOT)
        except RuntimeError:
            shutil.move(str(src), str(dst))
        # Remove empty ancestor directories left behind inside ctfs/.
        parent = src.parent
        while parent != CTFS and parent.is_dir():
            try:
                parent.rmdir()
            except OSError:
                break
            parent = parent.parent
    return applied


def need_update(rel: str, upstream_sha: str) -> bool:
    local = CTFS / rel
    if not local.is_file():
        return True
    data = local.read_bytes()
    if os.path.basename(rel).lower() == "readme.md":
        data = strip_frontmatter_bytes(data)
    return common.git_blob_hash(data) != upstream_sha


def fetch_needed_files(source: Path, needed: list[str], remote_clone: bool) -> None:
    if not needed:
        return
    if remote_clone:
        patterns = "".join(f"/ctfs/{rel}\n" for rel in sorted(needed))
        run_git(["sparse-checkout", "set", "--no-cone", "--stdin"], cwd=source, input_text=patterns)
        run_git(["read-tree", "-mu", "HEAD"], cwd=source)
    else:
        # Local sources are expected to have a checkout; missing files are read with git show.
        pass


def read_upstream_file(source: Path, rel: str) -> bytes:
    path = source / "ctfs" / rel
    if path.is_file():
        return path.read_bytes()
    return subprocess.check_output(["git", "-C", str(source), "show", f"HEAD:ctfs/{rel}"])


def apply_upstream_files(source: Path, needed: list[str]) -> int:
    written = 0
    for rel in sorted(needed):
        data = read_upstream_file(source, rel)
        local = CTFS / rel
        local.parent.mkdir(parents=True, exist_ok=True)
        if os.path.basename(rel).lower() == "readme.md" and local.is_file():
            old_text = local.read_text(encoding="utf-8", errors="replace")
            meta, _ = common.split_frontmatter(old_text)
            if meta:
                upstream_text = data.decode("utf-8")
                local.write_text(common.join_frontmatter(meta, upstream_text), encoding="utf-8")
            else:
                local.write_bytes(data)
        else:
            local.write_bytes(data)
        written += 1
    return written


def generate_missing_stubs(normal_dirs: set[str], flat_artifacts: set[str]) -> int:
    # Directories represented by flat event artifacts are not challenge directories.
    artifact_dirs = {rel.rsplit("/", 1)[0] for rel in flat_artifacts}
    created = 0
    for d in sorted(normal_dirs):
        if d == common.SPECIAL_DELETED_DIR:
            continue
        cdir = CTFS / d
        if not cdir.is_dir():
            continue
        if (cdir / "README.md").exists() or (cdir / "readme.md").exists():
            continue
        parts = d.split("/")
        ctf = parts[0]
        year = parts[1] if len(parts) > 1 else ""
        category = parts[-2] if len(parts) > 2 else year
        name = parts[-1]
        arts = sorted(
            [p for p in cdir.iterdir() if p.is_file() and common.is_mobile(p.name)],
            key=lambda p: p.name.lower(),
        )
        if not arts:
            continue
        files_line = ", ".join(f"`{p.name}` ({common.fmt_size(p.stat().st_size)})" for p in arts)
        stub = (
            f"# {name}\n\n"
            f"Mobile challenge from {ctf} {year} ({category} category).\n\n"
            f"**Files:** {files_line}\n"
        )
        (cdir / "README.md").write_text(stub, encoding="utf-8")
        created += 1
        print(f"generated README stub for {d}")
    return created


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        default=None,
        help="Upstream git URL or path (default: https://github.com/sajjadium/ctf-archives.git)",
    )
    parser.add_argument("--ref", default=common.DEFAULT_UPSTREAM_BRANCH, help="Upstream branch/tag")
    parser.add_argument("--dry-run", action="store_true", help="Report planned changes without writing")
    parser.add_argument("--skip-validate", action="store_true", help="Skip scripts/validate.py at the end")
    args = parser.parse_args()

    source_arg = args.source or common.UPSTREAM_REPOSITORY
    with tempfile.TemporaryDirectory(prefix="mobilectfs-sync-") as tmp:
        is_remote = not Path(source_arg).expanduser().exists()
        if is_remote:
            print(f"Cloning upstream tree metadata from {source_arg} ({args.ref})…")
            source = Path(tmp) / "ctf-archives"
            run_git(
                [
                    "clone",
                    "--filter=blob:none",
                    "--no-checkout",
                    "--depth",
                    "1",
                    "--branch",
                    args.ref,
                    source_arg,
                    str(source),
                ]
            )
            remote_clone = True
        else:
            source = Path(source_arg).expanduser().resolve()
            print(f"Using local upstream repository {source}…")
            remote_clone = False
        commit = run_git(["rev-parse", "HEAD"], cwd=source).strip()
        print(f"Upstream commit: {commit}")
        tree = load_upstream_tree(source)
        selected_files, normal_dirs, flat_artifacts = select_upstream_files(tree)
        print(
            f"Upstream mobile selection: {len(normal_dirs)} challenge folders, "
            f"{len(selected_files)} files"
        )
        detect_and_apply_renames(normal_dirs, args.dry_run)
        if args.dry_run:
            needed = [rel for rel in sorted(selected_files) if need_update(rel, tree[rel])]
            print(f"Would add/update {len(needed)} file(s):")
            for rel in needed:
                print(f"  {rel}")
            return 0
        needed = [rel for rel in sorted(selected_files) if need_update(rel, tree[rel])]
        print(f"Files to add/update: {len(needed)}")
        fetch_needed_files(source, needed, remote_clone)
        written = apply_upstream_files(source, needed)
        print(f"Wrote {written} file(s)")
        created_stubs = generate_missing_stubs(normal_dirs, flat_artifacts)

        old_prov = common.load_provenance()
        synced_at = old_prov.get("synced_at")
        if old_prov.get("commit") != commit or not synced_at:
            synced_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        repository = common.UPSTREAM_REPOSITORY
        if is_remote and source_arg.startswith(("http://", "https://")):
            repository = source_arg.rstrip("/").removesuffix(".git")
        provenance = {
            "schema_version": 1,
            "repository": repository,
            "branch": args.ref,
            "commit": commit,
            "synced_at": synced_at,
        }
        summary = common.regenerate_repository(provenance, frontmatter=True)
        print(
            f"Updated README/catalog/checksums: {summary['entries']} challenges, "
            f"{summary['ctfs']} CTFs, {summary['frontmatter_updated']} README frontmatter update(s), "
            f"{created_stubs} new stub(s)"
        )
    if not args.skip_validate:
        import validate

        return validate.main()
    return 0


if __name__ == "__main__":
    sys.exit(main())
