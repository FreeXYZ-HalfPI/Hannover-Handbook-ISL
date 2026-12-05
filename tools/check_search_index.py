# SPDX-License-Identifier: GPL-3.0-or-later
# Copyleft 🄯 2026 ISL and contributors
"""Fail if the ISL part of search/search-index.js is out of date with handbook/.

Rebuilds the index in memory and compares only this repository's pages and
sections (the build date and the sibling handbook are ignored, so the other
repository changing does not fail this one). Fix: python3 tools/build_search.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_search  # noqa: E402


def own_part(index):
    ids = {i for i, h in enumerate(index["handbooks"]) if h["id"] == "isl"}
    pages = [p for p in index["pages"] if p["h"] in ids]
    wanted = {i for i, p in enumerate(index["pages"]) if p["h"] in ids}
    items = [it for it in index["items"] if it[0] in wanted]
    # page numbers differ if the sibling handbook is indexed first: compare by page path
    return [{k: v for k, v in p.items() if k != "h"} for p in pages], \
           [[index["pages"][it[0]]["p"], *it[1:]] for it in items]


def main():
    text = build_search.OUT.read_text(encoding="utf-8")
    committed = json.loads(text[text.index("{"):text.rindex("}") + 1])
    if own_part(committed) != own_part(build_search.collect()):
        print("search/search-index.js is out of date. Run: python3 tools/build_search.py")
        return 1
    print("search/search-index.js is up to date.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
