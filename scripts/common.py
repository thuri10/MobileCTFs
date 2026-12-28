#!/usr/bin/env python3
"""Shared metadata, index, and checksum helpers for MobileCTFs."""

from __future__ import annotations

import hashlib
import json
import os
import re
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CTFS = ROOT / "ctfs"

UPSTREAM_REPOSITORY = "https://github.com/sajjadium/ctf-archives"
DEFAULT_UPSTREAM_BRANCH = "main"
DEFAULT_UPSTREAM_COMMIT = "fe4362bb6d02a0af81bb40a9b2ab7d732f11f1cd"

MOBILE_EXTS = (".apk.xz", ".apk", ".apks", ".apkm", ".xapk", ".ipa", ".aab")
FLAT_EVENT_DIRS = {"StarCTF/2019", "TAMUctf/2019"}
SPECIAL_DELETED_DIR = "UCTF/2023/forensic/Deleted_Message"
SPECIAL_DELETED_ARTIFACT = (
    "UCTF/2023/forensic/Deleted_Message/data/com.google.android.gms/"
    "app_dg_cache/1DA931ECB9C8474D63AFE911E850B90574791A37/the.apk"
)

FRONTMATTER_ORDER = (
    "ctf",
    "year",
    "stage",
    "category",
    "challenge",
    "platform",
    "author",
    "difficulty",
    "flag_format",
    "source_url",
    "upstream_commit",
    "writeups",
)

EXT_LABELS = (
    (".apk.xz", "APK.XZ"),
    (".apk", "APK"),
    (".apks", "APKS"),
    (".apkm", "APKM"),
    (".xapk", "XAPK"),
    (".ipa", "IPA"),
    (".aab", "AAB"),
)


def is_mobile(filename: str) -> bool:
    return filename.lower().endswith(MOBILE_EXTS)


def artifact_type(filename: str) -> str:
    low = filename.lower()
    for ext, label in EXT_LABELS:
        if low.endswith(ext):
            return label.lower().replace(".", "-")
    return "other"


def ext_label(filename: str) -> str | None:
    low = filename.lower()
    for ext, label in EXT_LABELS:
        if low.endswith(ext):
            return label
    return None


@lru_cache(maxsize=None)
def sha256_file(path_str: str) -> str:
    path = Path(path_str)
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def git_blob_hash(data: bytes) -> str:
    header = f"blob {len(data)}\0".encode("ascii")
    return hashlib.sha1(header + data).hexdigest()


def fmt_size(n: int) -> str:
    if n < 1024 * 1024:
        return f"{n / 1024:.1f} KB"
    return f"{n / (1024 * 1024):.1f} MB"


def load_provenance() -> dict:
    path = ROOT / "provenance.json"
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return {
        "schema_version": 1,
        "repository": UPSTREAM_REPOSITORY,
        "branch": DEFAULT_UPSTREAM_BRANCH,
        "commit": DEFAULT_UPSTREAM_COMMIT,
        "synced_at": None,
    }


def split_frontmatter(text: str) -> tuple[dict, str]:
    if not text.startswith("---\n") and not text.startswith("---\r\n"):
        return {}, text
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return {}, text
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        return {}, text
    meta: dict = {}
    for line in lines[1:end]:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            continue
        key, raw = line.split(":", 1)
        key = key.strip()
        raw = raw.strip()
        try:
            value = json.loads(raw)
        except json.JSONDecodeError:
            value = raw
        meta[key] = value
    body = "".join(lines[end + 1 :])
    return meta, body


def dump_frontmatter(meta: dict) -> str:
    keys = [k for k in FRONTMATTER_ORDER if k in meta]
    keys += sorted(k for k in meta if k not in FRONTMATTER_ORDER)
    lines = ["---\n"]
    for key in keys:
        value = meta[key]
        if value is None:
            raw = "null"
        else:
            raw = json.dumps(value, ensure_ascii=False)
        lines.append(f"{key}: {raw}\n")
    lines.append("---\n")
    return "".join(lines)


def join_frontmatter(meta: dict, body: str) -> str:
    return dump_frontmatter(meta) + body


def read_readme_text(challenge_dir: str) -> tuple[Path | None, dict, str]:
    base = CTFS / challenge_dir
    for name in ("README.md", "readme.md"):
        path = base / name
        if path.is_file():
            text = path.read_text(encoding="utf-8", errors="replace")
            meta, body = split_frontmatter(text)
            return path, meta, body
    return None, {}, ""


def extract_description(body: str) -> str:
    for raw in body.splitlines():
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        if len(s) > 160:
            m = re.search(r"[.!?](?=\s|$)", s)
            if m and m.end() <= 160:
                s = s[: m.end()]
            else:
                s = s[:160].strip()
        return s.replace("|", "\\|")
    return ""


def extract_author(body: str) -> str | None:
    patterns = (
        r"(?im)^\s*\**authors?\**\s*:\s*(.+?)\s*$",
        r"(?im)^\s*created\s+by\s*:?\s*(.+?)\s*$",
    )
    for pattern in patterns:
        m = re.search(pattern, body)
        if m:
            value = m.group(1).strip().strip("*").strip()
            value = re.sub(r"\s+", " ", value)
            if value and len(value) <= 120:
                return value
    return None


def extract_flag_format(body: str) -> str | None:
    pattern = r"(?im)^\s*\**flag\s*format\**\s*[:=-]\s*\**\s*(.+?)\s*$"
    m = re.search(pattern, body)
    if m:
        value = m.group(1).strip().strip("*").strip()
        value = re.sub(r"\s+", " ", value)
        if value and len(value) <= 120:
            return value
    return None


def platform_for_files(files: list[str]) -> str:
    platforms = set()
    for path in files:
        low = path.lower()
        if low.endswith(".ipa"):
            platforms.add("ios")
        elif low.endswith((".apk", ".apk.xz", ".aab", ".apks", ".apkm", ".xapk")):
            platforms.add("android")
    if not platforms:
        return "unknown"
    return "/".join(sorted(platforms))


def parse_path_metadata(path: str) -> tuple[str, str | None, str | None, str | None, str]:
    parts = path.split("/")
    ctf = parts[0] if parts else ""
    year = parts[1] if len(parts) > 1 else None
    if len(parts) >= 4:
        middle = parts[2:-1]
        category = middle[-1] if middle else None
        stage = "/".join(middle[:-1]) if len(middle) > 1 else None
    else:
        category = None
        stage = None
    challenge = parts[-1] if parts else path
    return ctf, year, stage, category, challenge


def all_ctfs_files() -> list[str]:
    files: list[str] = []
    for dirpath, _, filenames in os.walk(CTFS):
        for fn in filenames:
            full = Path(dirpath) / fn
            files.append(full.relative_to(CTFS).as_posix())
    return sorted(files)


def build_entries(provenance: dict | None = None) -> list[dict]:
    """Build the canonical list of indexed mobile challenge rows."""
    prov = provenance or load_provenance()
    commit = prov.get("commit") or DEFAULT_UPSTREAM_COMMIT
    repo = prov.get("repository") or UPSTREAM_REPOSITORY

    files = all_ctfs_files()
    art_by_dir: dict[str, list[str]] = defaultdict(list)
    flat_entries: list[tuple[str, str]] = []
    for rel in files:
        if not is_mobile(rel):
            continue
        parent = rel.rsplit("/", 1)[0]
        if rel.startswith(SPECIAL_DELETED_DIR + "/"):
            art_by_dir[SPECIAL_DELETED_DIR].append(rel)
        elif parent in FLAT_EVENT_DIRS and rel.count("/") == 2:
            flat_entries.append((parent, rel))
        else:
            art_by_dir[parent].append(rel)

    entries: list[dict] = []

    def make_entry(name: str, path: str, artifact_files: list[str], flat: bool) -> dict:
        ctf, year, stage, category, path_challenge = parse_path_metadata(path)
        if flat:
            ctf = path.split("/")[0]
            year = path.split("/")[1] if "/" in path else None
            stage = None
            category = None
            path_challenge = name
        readme_path, fm, body = (None, {}, "")
        if not flat:
            readme_path, fm, body = read_readme_text(path)
        desc = "" if flat else extract_description(body)
        platform = platform_for_files(artifact_files)
        if "author" in fm:
            author = fm.get("author") if isinstance(fm.get("author"), str) and fm.get("author") else None
        else:
            author = None if flat else extract_author(body)
        if "flag_format" in fm:
            flag_format = (
                fm.get("flag_format")
                if isinstance(fm.get("flag_format"), str) and fm.get("flag_format")
                else None
            )
        else:
            flag_format = None if flat else extract_flag_format(body)
        if "difficulty" in fm:
            difficulty = fm.get("difficulty") if isinstance(fm.get("difficulty"), str) and fm.get("difficulty") else None
        else:
            difficulty = None
        writeups = fm.get("writeups") if isinstance(fm.get("writeups"), list) else []
        upstream_path = path if not flat else artifact_files[0]
        source_url = f"{repo}/tree/{commit}/ctfs/{path}"
        entry_id = path if not flat else f"{path}#{name}"
        all_files = []
        if flat:
            all_files = list(artifact_files)
        else:
            prefix = path + "/"
            all_files = [f for f in files if f.startswith(prefix)]
        files_meta = []
        for rel in sorted(all_files, key=lambda p: p.lower()):
            full = CTFS / rel
            if not full.is_file():
                continue
            if rel == path or rel in artifact_files:
                kind = "artifact" if rel in artifact_files else "readme"
            elif "README" in os.path.basename(rel).upper():
                kind = "readme"
            else:
                kind = "companion"
            files_meta.append(
                {
                    "path": f"ctfs/{rel}",
                    "name": os.path.basename(rel),
                    "size": full.stat().st_size,
                    "sha256": sha256_file(str(full)),
                    "kind": kind,
                }
            )
        artifacts = []
        for rel in sorted(artifact_files, key=lambda p: os.path.basename(p).lower()):
            full = CTFS / rel
            artifacts.append(
                {
                    "name": os.path.basename(rel),
                    "path": f"ctfs/{rel}",
                    "type": artifact_type(full.name),
                    "size": full.stat().st_size,
                    "sha256": sha256_file(str(full)),
                }
            )
        return {
            "id": entry_id,
            "ctf": ctf,
            "year": year,
            "stage": stage,
            "category": category,
            "challenge": name,
            "name": name,
            "path": path,
            "row_path": f"ctfs/{path}",
            "platform": platform,
            "description": desc,
            "author": author,
            "difficulty": difficulty,
            "flag_format": flag_format,
            "writeups": writeups,
            "source_url": source_url,
            "upstream_path": f"ctfs/{upstream_path}",
            "upstream_commit": commit,
            "files": artifact_files,
            "artifacts": artifacts,
            "all_files": files_meta,
            "flat": flat,
            "readme": f"ctfs/{readme_path.relative_to(CTFS).as_posix()}" if readme_path else None,
        }

    for d, art_files in art_by_dir.items():
        if d == SPECIAL_DELETED_DIR:
            name = "Deleted_Message"
            art_files = [SPECIAL_DELETED_ARTIFACT] if (CTFS / SPECIAL_DELETED_ARTIFACT).is_file() else []
        else:
            name = "droid" if d == "Codegate/2018/Quals" else os.path.basename(d)
        entries.append(make_entry(name, d, sorted(art_files, key=lambda p: os.path.basename(p).lower()), False))

    for parent, rel in flat_entries:
        fn = os.path.basename(rel)
        name = fn[:-4] if fn.lower().endswith(".apk") else fn
        entries.append(make_entry(name, parent, [rel], True))

    entries.sort(key=lambda e: (e["ctf"], e["path"].lower(), e["name"]))
    return entries


def artifact_count_parts() -> list[tuple[str, int]]:
    counts = Counter()
    for rel in all_ctfs_files():
        label = ext_label(rel)
        if label:
            counts[label] += 1
    order = ["APK", "APK.XZ", "IPA", "AAB", "APKS", "APKM", "XAPK"]
    return [(label, counts[label]) for label in order if counts.get(label)]


def render_readme(entries: list[dict]) -> str:
    by_ctf: dict[str, list[dict]] = defaultdict(list)
    for entry in entries:
        by_ctf[entry["ctf"]].append(entry)
    ctfs = sorted(by_ctf)
    count_parts = artifact_count_parts()
    counts_line = " · ".join(f"{count} {label}" for label, count in count_parts)
    out = [
        "# Mobile Security CTF challenges\n\n",
        "Android (and iOS) mobile CTF challenges collected from public CTF competitions.\n\n",
        f"**{len(ctfs)} CTFs · {len(entries)} challenges · {counts_line}**\n\n",
        "[Machine-readable catalog](catalog.json) · [Searchable index](https://thuri10.github.io/MobileCTFs/) · ",
        "[Provenance & licensing](NOTICE.md) · [Contributing](CONTRIBUTING.md)\n\n",
        "## Layout\n\n",
        "Challenges follow `<CTF>/<YEAR>[/<stage>]/<category>/<challenge>/` (e.g. `ctfs/BSidesSF/2023/rev/space-cowboy/`).\n",
        "Each challenge folder holds the binary plus any author notes (`README.md`), sources or companion files.\n",
        "Known exceptions: `ctfs/StarCTF/2019` and `ctfs/TAMUctf/2019` keep binaries flat in the event folder;\n",
        "`ctfs/UCTF/2023/forensic/Deleted_Message` keeps only the challenge file `the.apk` from the original emulator dump.\n",
        "Description below is the challenge author's first line where present, otherwise blank.\n\n",
    ]
    for ctf in ctfs:
        rows = sorted(by_ctf[ctf], key=lambda e: (e["path"].lower(), e["name"]))
        out.append(f"### {ctf}\n\n| Challenge | Path | Files | Description |\n|---|---|---|---|\n")
        for e in rows:
            files_cell = ", ".join(
                f"{os.path.basename(f)} ({fmt_size((CTFS / f).stat().st_size)})" for f in e["files"]
            )
            out.append(
                f"| [{e['name']}](ctfs/{e['path']}) | `ctfs/{e['path']}` | {files_cell} | {e['description']} |\n"
            )
        out.append("\n")
    if out[-1] == "\n":
        out.pop()
    return "".join(out)


def generated_frontmatter(entry: dict, existing: dict | None = None) -> dict:
    old = existing or {}
    meta = dict(old)
    meta["ctf"] = entry["ctf"]
    meta["year"] = entry["year"]
    if entry["stage"] is not None:
        meta["stage"] = entry["stage"]
    else:
        meta.pop("stage", None)
    meta["category"] = entry["category"]
    meta["challenge"] = entry["challenge"]
    meta["platform"] = entry["platform"]
    meta["source_url"] = entry["source_url"]
    meta["upstream_commit"] = entry["upstream_commit"]
    if "author" not in old:
        meta["author"] = entry["author"]
    if "difficulty" not in old:
        meta["difficulty"] = entry["difficulty"]
    if "flag_format" not in old:
        meta["flag_format"] = entry["flag_format"]
    if "writeups" not in old:
        meta["writeups"] = entry["writeups"] if isinstance(entry["writeups"], list) else []
    return meta


def sync_frontmatter(entries: list[dict]) -> int:
    """Add/update YAML frontmatter on each non-flat challenge README."""
    updated = 0
    seen: set[str] = set()
    for entry in entries:
        if entry["flat"]:
            continue
        path = entry["path"]
        if path in seen:
            continue
        seen.add(path)
        readme_path, existing, body = read_readme_text(path)
        if readme_path is None:
            continue
        meta = generated_frontmatter(entry, existing)
        new_text = join_frontmatter(meta, body)
        old_text = readme_path.read_text(encoding="utf-8", errors="replace")
        if new_text != old_text:
            readme_path.write_text(new_text, encoding="utf-8")
            updated += 1
    return updated


def build_catalog(entries: list[dict], provenance: dict) -> dict:
    challenges = []
    for e in entries:
        challenges.append(
            {
                "id": e["id"],
                "ctf": e["ctf"],
                "year": e["year"],
                "stage": e["stage"],
                "category": e["category"],
                "challenge": e["challenge"],
                "path": e["row_path"],
                "platform": e["platform"],
                "description": e["description"],
                "author": e["author"],
                "difficulty": e["difficulty"],
                "flag_format": e["flag_format"],
                "writeups": e["writeups"],
                "source_url": e["source_url"],
                "upstream_path": e["upstream_path"],
                "upstream_commit": provenance.get("commit") or DEFAULT_UPSTREAM_COMMIT,
                "readme": e["readme"],
                "artifacts": e["artifacts"],
                "files": e["all_files"],
            }
        )
    return {
        "schema_version": 1,
        "upstream": {
            "repository": provenance.get("repository") or UPSTREAM_REPOSITORY,
            "branch": provenance.get("branch") or DEFAULT_UPSTREAM_BRANCH,
            "commit": provenance.get("commit") or DEFAULT_UPSTREAM_COMMIT,
            "synced_at": provenance.get("synced_at"),
        },
        "counts": {
            "challenges": len(entries),
            "ctfs": len({e["ctf"] for e in entries}),
            "artifacts": dict(artifact_count_parts()),
        },
        "challenges": challenges,
    }


def catalog_json(catalog: dict) -> str:
    return json.dumps(catalog, indent=2, ensure_ascii=False) + "\n"


def build_checksums() -> str:
    lines = []
    for rel in all_ctfs_files():
        full = CTFS / rel
        lines.append(f"{sha256_file(str(full))}  ctfs/{rel}\n")
    return "".join(lines)


def write_provenance(provenance: dict) -> None:
    data = dict(provenance)
    data.setdefault("schema_version", 1)
    data.setdefault("repository", UPSTREAM_REPOSITORY)
    data.setdefault("branch", DEFAULT_UPSTREAM_BRANCH)
    data.setdefault("commit", DEFAULT_UPSTREAM_COMMIT)
    data.setdefault(
        "selection",
        {
            "mobile_extensions": list(MOBILE_EXTS),
            "flat_event_dirs": sorted(FLAT_EVENT_DIRS),
            "excluded_emulator_dumps": [
                "UCTF/2023/forensic/Deleted_Message (keeps only the.apk)"
            ],
        },
    )
    (ROOT / "provenance.json").write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def regenerate_repository(provenance: dict | None = None, frontmatter: bool = True) -> dict:
    prov = provenance or load_provenance()
    write_provenance(prov)
    entries = build_entries(prov)
    updated_readmes = sync_frontmatter(entries) if frontmatter else 0
    # Reload entries so catalog picks up any frontmatter edits/overrides.
    entries = build_entries(prov)
    (ROOT / "README.md").write_text(render_readme(entries), encoding="utf-8")
    catalog = build_catalog(entries, prov)
    catalog_text = catalog_json(catalog)
    (ROOT / "catalog.json").write_text(catalog_text, encoding="utf-8")
    docs = ROOT / "docs"
    docs.mkdir(exist_ok=True)
    (docs / "catalog.json").write_text(catalog_text, encoding="utf-8")
    (ROOT / "checksums.sha256").write_text(build_checksums(), encoding="utf-8")
    return {
        "entries": len(entries),
        "ctfs": len({e["ctf"] for e in entries}),
        "frontmatter_updated": updated_readmes,
        "catalog": catalog,
    }
