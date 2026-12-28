# Contributing

Thanks for helping maintain MobileCTFs.

## Syncing from `ctf-archives`

```sh
python3 scripts/sync.py --dry-run   # preview adds, updates, and CTF renames
python3 scripts/sync.py             # apply changes, rebuild metadata, validate
```

The sync script:

- reads the upstream tree from `https://github.com/sajjadium/ctf-archives` (or `--source <url|path>`)
- selects folders containing `.apk`, `.apk.xz`, `.apks`, `.ipa`, `.aab`, `.xapk`, or `.apkm` artifacts
- preserves the special `UCTF/2023/forensic/Deleted_Message` exception and flat `StarCTF/2019` / `TAMUctf/2019` layout
- detects CTF-level directory renames and moves local folders with `git mv`
- downloads only new or changed files
- preserves existing README frontmatter and manual metadata fields
- regenerates `README.md`, `catalog.json`, `docs/catalog.json`, `checksums.sha256`, and `provenance.json`
- runs `scripts/validate.py` at the end

## Rebuilding after manual edits

If you edit a challenge README, frontmatter field, or companion file manually:

```sh
python3 scripts/rebuild.py
python3 scripts/validate.py
```

## README frontmatter

Every non-flat challenge README starts with YAML frontmatter compatible with standard YAML parsers. Generated fields are rewritten by `scripts/sync.py` and `scripts/rebuild.py`; edit the README body or manual fields instead.

```yaml
---
ctf: "0xL4ugh"
year: "2024"
category: "mobile"
challenge: "Brave"
platform: "android"
author: null
difficulty: null
flag_format: null
source_url: "https://github.com/sajjadium/ctf-archives/tree/<commit>/ctfs/0xL4ugh/2024/mobile/Brave"
upstream_commit: "<commit>"
writeups: []
---
```

| Field | Owner | Notes |
|---|---|---|
| `ctf`, `year`, `stage`, `category`, `challenge`, `platform` | generated | Derived from the path and artifact types |
| `source_url`, `upstream_commit` | generated | Provenance for the upstream challenge folder |
| `author` | manual | Auto-extracted from lines like `Author: ...` or `created by ...` when first added |
| `difficulty` | manual | Free-form, e.g. `easy`, `medium`, `hard`; `null` if unknown |
| `flag_format` | manual | Auto-extracted from `Flag format: ...` lines when available |
| `writeups` | manual | YAML/JSON list of URLs; `[]` if none |

Flat event rows under `ctfs/StarCTF/2019` and `ctfs/TAMUctf/2019` share the event README, so they are represented in `catalog.json` rather than per-challenge frontmatter.

## Validation rules

`python3 scripts/validate.py` checks:

- `README.md` matches the generated index and every link exists
- every mobile challenge has valid frontmatter and a catalog entry
- `catalog.json`, `docs/catalog.json`, and `checksums.sha256` are current
- no unexpected duplicate mobile binaries by SHA-256
- all APK/IPA/AAB/APKS archives are readable, and `.apk.xz` streams decompress to a ZIP/APK

Pre-existing upstream exceptions live in `scripts/duplicate-allowlist.json` and `scripts/archive-issue-allowlist.json`. Do not add an allowlist entry unless the exact upstream file is legitimate and the reason is documented.

## Searchable web index

`docs/index.html` is a static browser for `docs/catalog.json`. The **Deploy challenge browser** workflow publishes `docs/` to the `gh-pages` branch, which GitHub Pages serves at <https://thuri10.github.io/MobileCTFs/>.

## Samples and safety

Do not execute challenge binaries on your workstation or on infrastructure you do not own. Use an isolated emulator/sandbox, and do not commit real flags or secrets.
