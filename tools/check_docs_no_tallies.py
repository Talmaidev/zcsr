#!/usr/bin/env python3
"""Fail on self-measurement tallies in prose, change notes and site text.

A tally is a test count, pass/fail rate, line/file/function/module count, or
"N items" marker. Contract constants, format versions and dates are not
tallies. Fenced code blocks, inline code spans, URLs and docs/archive/ are
ignored.

Usage:
    python tools/check_docs_no_tallies.py --root .
    python tools/check_docs_no_tallies.py --root ../zcsr_editor --root ../UIM

Scans README.md, docs/**/*.md, CHANGES.txt and root HTML files under each root.
"""

from __future__ import annotations

import argparse
import html
import re
import sys
from pathlib import Path

DATE_RE = re.compile(r"\b(?:19|20)\d{2}/\d{1,2}/\d{1,2}\b")
URL_RE = re.compile(r"https?://\S+")
INLINE_CODE_RE = re.compile(r"`+[^`]*`+")
FENCE_RE = re.compile(r"^\s*(```|~~~)")
SCRIPT_RE = re.compile(r"<script[\s\S]*?</script>", re.IGNORECASE)
STYLE_RE = re.compile(r"<style[\s\S]*?</style>", re.IGNORECASE)
TAG_RE = re.compile(r"<[^>]+>")

# A 45/45 or 6/6 pass-rate shape. Dates are removed first.
EQUAL_RATIO_RE = re.compile(r"(?<![\w./])(\d{1,5})\s*/\s*\1(?![\w/])")
# Unequal pass-rate shapes when the word makes the intent explicit.
PASS_RATE_RE = re.compile(
    r"\b\d{1,5}\s*/\s*\d{1,5}\s*(?:CTest|ctest|tests?|通过|passed|PASS)\b"
)
CN_TALLY_RE = re.compile(
    r"\d+\s*(?:项|个)?\s*(?:测试|检查|用例|断言|marker)", re.IGNORECASE
)
SIZE_TALLY_RE = re.compile(r"\d+\s*(?:行|个\s*(?:函数|模块|文件))")
EN_TEST_COUNT_RE = re.compile(
    r"(?<![.\w])\d+\s+(?:tests?|ctest cases?|test cases?|assertions?)\b",
    re.IGNORECASE,
)
EN_MODULE_COUNT_RE = re.compile(
    r"(?<![.\w])\d+\s+modules?\b", re.IGNORECASE
)
EN_RESULT_COUNT_RE = re.compile(
    r"(?<![.\w])\d+\s+(?:passed|failed|succeeded)\b", re.IGNORECASE
)
RATE_WORD_RE = re.compile(r"通过率|失败率")
COMPLIANCE_LINE_RE = re.compile(
    r"不记录|不写|不汇总|测试数量|not record|do not record|does not record|"
    r"no self-measurement|must not|not be read|not declared|not summarize",
    re.IGNORECASE,
)
EXCLUDED_PARTS = {"third_party", "prebuilt", "build", "dist", "node_modules", ".git"}


def iter_docs(root: Path) -> list[Path]:
    docs: list[Path] = []
    readme = root / "README.md"
    if readme.is_file():
        docs.append(readme)
    changes = root / "CHANGES.txt"
    if changes.is_file():
        docs.append(changes)
    def excluded(path: Path) -> bool:
        return "archive" in path.parts or bool(EXCLUDED_PARTS.intersection(path.parts))

    docs_dir = root / "docs"
    if docs_dir.is_dir():
        for path in sorted(docs_dir.rglob("*.md")):
            if excluded(path) or path.name == "WRITING.md":
                continue
            docs.append(path)
    for html_path in sorted(root.rglob("*.html")):
        if excluded(html_path):
            continue
        docs.append(html_path)
    return docs


def strip_non_prose(line: str) -> str:
    line = URL_RE.sub("", line)
    line = INLINE_CODE_RE.sub("", line)
    line = DATE_RE.sub("DATE", line)
    return line


def html_prose(text: str) -> str:
    templates = re.findall(r"`([^`]*)`", text)
    text = SCRIPT_RE.sub(" ", text)
    text = STYLE_RE.sub(" ", text)
    text = TAG_RE.sub(" ", text)
    if templates:
        text += " " + " ".join(html.unescape(template) for template in templates)
    return html.unescape(text)


def tally_hits(line: str) -> list[str]:
    hits: list[str] = []
    regexes = (
        EQUAL_RATIO_RE,
        PASS_RATE_RE,
        CN_TALLY_RE,
        SIZE_TALLY_RE,
        EN_TEST_COUNT_RE,
        EN_MODULE_COUNT_RE,
        EN_RESULT_COUNT_RE,
        RATE_WORD_RE,
    )
    for regex in regexes:
        match = regex.search(line)
        if match:
            hits.append(match.group(0))
    return hits


def scan_file(path: Path) -> list[tuple[int, str, str]]:
    found: list[tuple[int, str, str]] = []
    in_fence = False
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        text = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() == ".html":
        text = html_prose(text)
    for number, raw in enumerate(text.splitlines(), 1):
        if FENCE_RE.match(raw):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if COMPLIANCE_LINE_RE.search(raw):
            continue
        prose = strip_non_prose(raw)
        for hit in tally_hits(prose):
            found.append((number, hit, raw.strip()))
    return found


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        action="append",
        default=[],
        help="repository or site root to scan; repeat for multiple roots",
    )
    args = parser.parse_args()

    roots = [Path(root).resolve() for root in (args.root or [str(Path.cwd())])]
    failures = 0
    for root in roots:
        for path in iter_docs(root):
            for number, hit, raw in scan_file(path):
                failures += 1
                print(f"{path}:{number}: tally {hit!r}: {raw}")

    if failures:
        print("FAIL: self-measurement tally hit(s)", file=sys.stderr)
        return 1
    print("PASS: no self-measurement tallies in README/docs prose")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
