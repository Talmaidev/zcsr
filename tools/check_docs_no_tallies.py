#!/usr/bin/env python3
"""Fail on self-measurement tallies in README / docs prose.

A tally is a test count, pass rate, line/file/function count, or "N items"
marker. Contract constants and format versions are not tallies.

Usage:
    python tools/check_docs_no_tallies.py --root .
    python tools/check_docs_no_tallies.py --root ../zcsr_editor --root ../zcsr_runtime

Scans <root>/README.md and <root>/docs/**/*.md. Fenced code blocks, inline
code spans, and docs/archive/ are ignored.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

DATE_RE = re.compile(r"\b(?:19|20)\d{2}/\d{1,2}/\d{1,2}\b")
URL_RE = re.compile(r"https?://\S+")
INLINE_CODE_RE = re.compile(r"`+[^`]*`+")
FENCE_RE = re.compile(r"^\s*(```|~~~)")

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
EN_TALLY_RE = re.compile(r"\b\d+\s+tests?\s+passed\b", re.IGNORECASE)


def iter_docs(root: Path) -> list[Path]:
    docs: list[Path] = []
    readme = root / "README.md"
    if readme.is_file():
        docs.append(readme)
    docs_dir = root / "docs"
    if docs_dir.is_dir():
        for path in sorted(docs_dir.rglob("*.md")):
            if "archive" in path.parts:
                continue
            docs.append(path)
    return docs


def strip_non_prose(line: str) -> str:
    line = URL_RE.sub("", line)
    line = INLINE_CODE_RE.sub("", line)
    line = DATE_RE.sub("DATE", line)
    return line


def tally_hits(line: str) -> list[str]:
    hits: list[str] = []
    for regex in (EQUAL_RATIO_RE, PASS_RATE_RE, CN_TALLY_RE, SIZE_TALLY_RE, EN_TALLY_RE):
        match = regex.search(line)
        if match:
            hits.append(match.group(0))
    return hits


def scan_file(path: Path) -> list[tuple[int, str, str]]:
    found: list[tuple[int, str, str]] = []
    in_fence = False
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except UnicodeDecodeError:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    for number, raw in enumerate(lines, 1):
        if FENCE_RE.match(raw):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        text = strip_non_prose(raw)
        for hit in tally_hits(text):
            found.append((number, hit, raw.strip()))
    return found


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        action="append",
        default=[],
        help="repository root to scan; repeat for multiple repos (default: cwd)",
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
        print(f"FAIL: {failures} self-measurement tally hit(s)", file=sys.stderr)
        return 1
    print("PASS: no self-measurement tallies in README/docs prose")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
