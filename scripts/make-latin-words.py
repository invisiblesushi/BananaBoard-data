#!/usr/bin/env python3
"""Builds rime/src/main/assets/rime/latin_words.txt from rime/latin/latin_words.tsv.

The list holds Latin-letter words used in everyday Chinese (OK, KTV, APP, 卡拉OK, T恤): typing
"ok" in Chinese mode then offers OK first. Rime reads it as a phrase table (like its own
custom_phrase.txt): only the exact letters typed match, so "o" alone never brings up OK. Mixed
words are written in Traditional characters, like Rime's other data; Rime converts them to the
user's script.
The meanings column goes into dict.db (scripts/make-dictionary.py, 6th argument).

    python3 scripts/make-latin-words.py
Needs: pip install opencc.
"""
from pathlib import Path

import opencc

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "rime/latin/latin_words.tsv"
OUT = ROOT / "rime/src/main/assets/rime/latin_words.txt"


def read_list(path: Path) -> list[tuple[str, str, str]]:
    """(word, code, meaning) for each line; '#' lines and blank lines are skipped."""
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        word, code, meaning = (p.strip() for p in parts[:3])
        code = "".join(c for c in code.lower() if "a" <= c <= "z")
        if word and code:
            rows.append((word, code, meaning))
    return rows


def main() -> None:
    to_traditional = opencc.OpenCC("s2t").convert
    rows = read_list(SOURCE)
    lines = [
        "# Rime table file: word, code, weight. Built by scripts/make-latin-words.py from",
        "# rime/latin/latin_words.tsv; don't edit here. Partly from CC-CEDICT (CC BY-SA 4.0).",
        "# no comment",
    ]
    seen = set()
    for i, (word, code, _) in enumerate(rows):
        word = to_traditional(word)
        if (word, code) in seen:
            continue
        seen.add((word, code))
        # Higher weight first: the list's order decides between words with the same letters (OK before ok).
        lines.append(f"{word}\t{code}\t{len(rows) - i}")
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(seen)} words -> {OUT}")


if __name__ == "__main__":
    main()
