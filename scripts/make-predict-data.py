#!/usr/bin/env python3
"""
Builds the next-word suggestion data for librime-predict from rime-essay, and optionally
next-word pairs from Tatoeba (the sorter's word_pairs.tsv).

rime-essay lists Chinese words with how common they are (帥哥 5201). Each word is split
into "typed part -> what comes next": 帥 -> 哥, 帥 -> 氣, 我們 -> 的 ... The most common
continuations for each typed part become the suggestions shown after you commit it.

Keys are written in Traditional, Simplified and Taiwan forms (what you just typed is in
your chosen script); suggestions stay Traditional, Rime converts them like any candidate.

With --pairs: the next separate word too (我們 -> 一起, 吃 -> 飯), counted in Tatoeba's
sentences by the sorter's Example Sentences project. Each key then mixes both kinds evenly:
completion, next word, completion, next word ... librime-predict shows them in this order.

Output: lines "key<TAB>suggestion<TAB>weight" for librime-predict's build_predict tool:
    python3 scripts/make-predict-data.py rime/src/main/assets/rime/essay.txt \
        --pairs ../CC-CEDICT-.../data/output/word_pairs.tsv > predict.txt
    build_predict predict.db < predict.txt
Needs: pip install opencc. The result is derived from rime-essay (LGPL-3.0) and, with
--pairs, Tatoeba (CC BY 2.0 FR).
"""
import argparse
import sys
from collections import defaultdict

import opencc

MAX_KEY_CHARS = 3        # what you just committed: 1-3 characters
MAX_VALUE_CHARS = 3      # the suggestion: 1-3 characters
MIN_WEIGHT = 100         # ignore rare words
PER_KEY = 6              # suggestions kept for each key
MIN_PAIR_COUNT = 2       # next-word pairs seen fewer times are left out
MAX_PAIR_KEY_CHARS = 4   # the word just typed, for next-word pairs


def read_pairs(path: str, to_traditional) -> dict[str, dict[str, float]]:
    """word_pairs.tsv (Simplified) -> {word: {next word: count}}, in Traditional like rime-essay."""
    pairs: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.startswith("#"):
                continue
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 3:
                continue
            word, nxt, count = parts[0], parts[1], float(parts[2])
            if count < MIN_PAIR_COUNT or len(word) > MAX_PAIR_KEY_CHARS or len(nxt) > MAX_VALUE_CHARS:
                continue
            word, nxt = to_traditional(word), to_traditional(nxt)
            if nxt != word:  # 帥 → 帥 (a word said twice) is no suggestion
                pairs[word][nxt] += count
    return pairs


def mix(completions: list[str], next_words: list[str]) -> list[str]:
    """Completion, next word, completion, next word ... then whichever has more; no repeats."""
    out: list[str] = []
    for i in range(max(len(completions), len(next_words))):
        for source in (completions, next_words):
            if i < len(source) and source[i] not in out:
                out.append(source[i])
    return out[:PER_KEY]


def main(essay_path: str, pairs_path: str | None) -> None:
    continuations: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    with open(essay_path, encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 2 or line.startswith("#"):
                continue
            word, weight = parts[0], float(parts[1])
            if weight < MIN_WEIGHT or len(word) < 2:
                continue
            for i in range(1, min(len(word), MAX_KEY_CHARS + 1)):
                value = word[i:]
                if len(value) <= MAX_VALUE_CHARS:
                    continuations[word[:i]][value] += weight

    converters = [opencc.OpenCC("t2s"), opencc.OpenCC("t2tw")]
    pairs = read_pairs(pairs_path, opencc.OpenCC("s2t").convert) if pairs_path else {}
    out = sys.stdout
    for key in sorted(set(continuations) | set(pairs)):
        ranked = sorted(continuations.get(key, {}).items(), key=lambda kv: -kv[1])[:PER_KEY]
        if pairs:
            next_words = [v for v, _ in sorted(pairs.get(key, {}).items(), key=lambda kv: -kv[1])[:PER_KEY]]
            # Weights follow the mixed order (librime-predict shows suggestions in file order anyway).
            mixed = mix([v for v, _ in ranked], next_words)
            best = [(value, PER_KEY - rank) for rank, value in enumerate(mixed)]
        else:
            best = ranked
        keys = {key} | {c.convert(key) for c in converters}
        for k in sorted(keys):
            for value, weight in best:
                out.write(f"{k}\t{value}\t{weight:g}\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("essay", nargs="?", default="rime/src/main/assets/rime/essay.txt")
    parser.add_argument("--pairs", help="the sorter's word_pairs.tsv (next-word counts from Tatoeba)")
    args = parser.parse_args()
    main(args.essay, args.pairs)
