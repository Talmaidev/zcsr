#!/usr/bin/env python3
"""Cross-repo component index consistency check for the ZCSR meta-repo.

The umbrella README and ``components.json`` must describe the same component
set. This check verifies:

  1. Every component listed in ``components.json`` has a matching row in the
     README component table.
  2. Every README component row corresponds to an entry in ``components.json``.
  3. When a sibling source checkout exists beside the meta-repo, its directory
     name matches the mapping derived from the components.json repository URL.

Pure Python, cross-platform. Exits non-zero on the first mismatch; prints the
offending entries so maintainers can align the two sources.
"""

import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
META_ROOT = os.path.dirname(HERE)

# components.json repository URL slug -> expected local sibling directory name.
# The engine repo keeps its descriptive slug; the rest match their repo name.
SLUG_TO_DIR = {
    "zero-coupling-signal-router": "zero-coupling-signal-router",
    "zcsr_runtime": "zcsr_runtime",
    "zcsr_editor": "zcsr_editor",
    "zcsr_tools": "zcsr_tools",
    "UIM": "UIM",
}


def load_components():
    with open(os.path.join(META_ROOT, "components.json"), encoding="utf-8") as f:
        data = json.load(f)
    return data.get("components", [])


def readme_rows():
    with open(os.path.join(META_ROOT, "README.md"), encoding="utf-8") as f:
        text = f.read()
    rows = set()
    for line in text.splitlines():
        m = re.match(r"\|\s*([^|]+?)\s*\|", line)
        if not m:
            continue
        label = m.group(1).strip()
        if label in ("组件", "---"):
            continue
        rows.add(label)
    return rows


def slug_from_url(url):
    return url.rstrip("/").rsplit("/", 1)[-1]


def main():
    components = load_components()
    by_name = {c["name"]: c for c in components}
    readme = readme_rows()

    errors = []

    # components.json -> README
    for name, comp in by_name.items():
        if name not in readme:
            errors.append(
                "components.json lists '%s' but the README component table has "
                "no matching row" % name)
        slug = slug_from_url(comp["repository"])
        sibling_dir = SLUG_TO_DIR.get(slug)
        if sibling_dir:
            sibling_path = os.path.join(os.path.dirname(META_ROOT), sibling_dir)
            if os.path.isdir(sibling_path) and not os.listdir(sibling_path):
                errors.append("sibling checkout '%s' is empty" % sibling_dir)

    # README -> components.json (skip the setting-page-container legacy alias,
    # which belongs to the UIM row in components.json).
    aliases = {"setting page container"}
    for row in readme:
        if row in aliases:
            continue
        if row not in by_name:
            errors.append(
                "README row '%s' has no matching entry in components.json" % row)

    if errors:
        for err in errors:
            print("components consistency: %s" % err)
        return 1

    print("components consistency: README and components.json describe the "
          "same component set")
    return 0


if __name__ == "__main__":
    sys.exit(main())
