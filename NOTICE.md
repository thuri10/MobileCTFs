# Provenance and licensing

## Upstream source

The challenge collection is synchronized from:

- Repository: <https://github.com/sajjadium/ctf-archives>
- Upstream license: MIT (Copyright (c) 2020 Sajjad Arshad)
- Synced commit: see [`provenance.json`](provenance.json) and the top-level `upstream` block in [`catalog.json`](catalog.json)

`provenance.json` records the exact upstream commit, branch, sync timestamp, and the selection rules used to pick mobile challenges. Every challenge entry in `catalog.json` and every README frontmatter block records its own upstream `source_url` and `upstream_commit`.

## What is copied from upstream

For each selected challenge folder, files from `ctf-archives` are copied byte-for-byte into `ctfs/`. The exception is README files: this repository adds a YAML frontmatter block while preserving the original README body, and generates a small stub README when upstream has no README for a challenge.

The `ctfs/UCTF/2023/forensic/Deleted_Message` folder intentionally keeps only the recovered challenge APK (`the.apk`) and a custom note instead of the full emulator dump.

## Licensing of challenge content

The MIT license in [`LICENSE`](LICENSE) covers the upstream archive structure and this repository's scripts, metadata, and generated index. Individual challenge binaries, source files, notes, and writeups may remain subject to the original authors' or events' terms. Their inclusion here does not relicense them. Rights holders can open an issue in this repository for attribution corrections or removal requests.

## Integrity manifests

[`checksums.sha256`](checksums.sha256) lists SHA-256 digests for every file under `ctfs/` at the time of the last sync. Per-artifact digests are also in [`catalog.json`](catalog.json). To verify a checkout:

```sh
sha256sum -c checksums.sha256
```

## Known upstream quirks

CI validates archive readability and checks for duplicate binaries. Two narrow allowlists document pre-existing upstream issues so that new problems still fail validation:

- `scripts/duplicate-allowlist.json`: identical binaries intentionally published under multiple upstream event archives
- `scripts/archive-issue-allowlist.json`: an upstream APK with a known CRC failure, preserved unchanged for fidelity

## Security notice

CTF mobile challenges may contain malicious or intentionally fragile samples. Inspect and run them only in an isolated sandbox/emulator. Nothing in this repository is warranted as safe to execute.
