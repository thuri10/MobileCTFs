#!/usr/bin/env python3
"""Regenerate README, frontmatter, catalog, docs data, and checksums locally."""

from __future__ import annotations

import sys

import common


def main() -> int:
    summary = common.regenerate_repository(common.load_provenance(), frontmatter=True)
    print(
        f"Rebuilt repository metadata: {summary['entries']} challenges, "
        f"{summary['ctfs']} CTFs, {summary['frontmatter_updated']} frontmatter update(s)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
