#!/usr/bin/env python3
"""
Builds BananaBoard's dictionary (app/src/main/assets/dict.db) from the CC-CEDICT sorter's
output (github.com/invisiblesushi/CC-CEDICT-Chinese-Dictionary-English-Glossary-Frequency-Sorter).

The sorter decides what words mean: the order of the meanings and the short one under a candidate. Wrong
meaning? Fix it there (Sorting/Data/common-glosses.tsv), run the sorter, then this script, which only
picks the words the keyboard can suggest and makes them quick to look up.

The keyboard looks words up by the exact text of a candidate, so the database is a lookup
table keyed by every written form: Simplified, Traditional and Taiwan forms. When one form
belongs to several entries (了 is both 了 "le" and 瞭 "clear-sighted"), the most common one in
rime-essay wins, separately for Simplified and Traditional (后 = "after" in Simplified, but
"empress" in Traditional).

    python3 scripts/make-dictionary.py <sorter>/data/output/cedict.sqlite \\
        <sorter>/data/input/cedict_ts.u8 rime/src/main/assets/rime/essay.txt app/src/main/assets/dict.db

Only words in rime-essay (and every single character) are kept: other words can never be
a candidate. Needs: pip install opencc. Data: CC-CEDICT (CC BY-SA 4.0), so dict.db is CC BY-SA 4.0 too.

Optional 6th argument: rime/latin/latin_words.tsv. Its words (OK, KTV, 卡拉OK) get their short
meaning from the list, unless CC-CEDICT already has them.

Optional 5th argument: phrase-pinyin-data's pinyin.txt (MIT, github.com/mozillazg/phrase-pinyin-data).
Phrases with no CC-CEDICT entry then get their own pinyin (行 is háng in 银行行员, xíng in 一意孤行),
shown in the hold popup instead of each word's readings.
"""
import os
import re
import sqlite3
import sys
from collections import defaultdict

import opencc  # noqa: E402

SIMPLIFIED, TRADITIONAL = 0, 1
TAG = re.compile(r"^\(([^)]*)\)\s+(?=\S)")   # "(coll.) cool!" but not "(question particle)"
CJK = re.compile(r"[\u3400-\u9fff\U00020000-\U0002ffff]")
VOWELS = {"ā": "a1", "á": "a2", "ǎ": "a3", "à": "a4", "ē": "e1", "é": "e2", "ě": "e3", "è": "e4",
          "ī": "i1", "í": "i2", "ǐ": "i3", "ì": "i4", "ō": "o1", "ó": "o2", "ǒ": "o3", "ò": "o4",
          "ū": "u1", "ú": "u2", "ǔ": "u3", "ù": "u4", "ǖ": "ü1", "ǘ": "ü2", "ǚ": "ü3", "ǜ": "ü4"}
MARKS = {v: k for k, v in VOWELS.items()}
# Entries with only such senses lose a shared written form to a real word.
WEAK = ("surname", "variant of", "old variant", "CL:", "classifier", "used in", "abbr.",
        "Taiwan pr.", "also written", "also pr.")


def mark(syllable: str) -> str:
    """CC-CEDICT pinyin "guo2" -> "guó" (tone on a/e, else the o of "ou", else the last vowel)."""
    if not syllable[-1:].isdigit():
        return syllable
    tone, plain = syllable[-1], syllable[:-1].replace("u:", "ü").replace("U:", "Ü")
    if tone == "5" or not plain:
        return plain
    low = plain.lower()
    for target in ("a", "e"):
        if target in low:
            i = low.index(target)
            break
    else:
        if "ou" in low:
            i = low.index("o")
        else:
            i = max(low.rfind(v) for v in "iouü")
            if i < 0:
                return plain  # e.g. "r5", "m2" without a vowel
    marked = MARKS[low[i] + tone]
    return plain[:i] + (marked.upper() if plain[i].isupper() else marked) + plain[i + 1:]


def readings(numbered: list[str]) -> str:
    return ", ".join(dict.fromkeys(" ".join(mark(s) for s in r.split()) for r in numbered))


def senses(definitions: str) -> list[list[str]]:
    """The sorter joins glosses with "|"; ones starting with a space continue the previous sense."""
    parts: list[str] = []
    for part in definitions.split("|"):
        # CC-CEDICT writes references as 裏|里[li3]; the "|" there is not a separator.
        if parts and CJK.search(parts[-1][-1:]) and CJK.match(part):
            parts[-1] += "|" + part
        else:
            parts.append(part)
    groups: list[list[str]] = []
    for part in parts:
        if part.startswith(" ") and groups:
            groups[-1].append(part.strip())
        elif part.strip():
            groups.append([part.strip()])
    return groups


def is_weak(sense: str) -> bool:
    # "see 深圳市" is a cross-reference; "see you tomorrow" is a meaning.
    text = TAG.sub("", sense)
    return any(w in sense for w in WEAK) or (text.startswith("see ") and bool(CJK.search(text)))


def read_phrase_pinyin(path: str) -> dict[str, str]:
    """pinyin.txt: "银行行员: yín háng háng yuán", Simplified; the first reading of each phrase."""
    phrases: dict[str, str] = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.split("#", 1)[0].strip()
            if ":" not in line:
                continue
            phrase, pinyin = (part.strip() for part in line.split(":", 1))
            if len(phrase) > 1 and pinyin:
                phrases.setdefault(phrase, pinyin)
    return phrases


def read_latin_words(path: str) -> list[tuple[str, str]]:
    """latin_words.tsv: (word, meaning) for each line; '#' lines are comments."""
    words = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if line.startswith("#") or len(parts) < 3 or not parts[0].strip():
                continue
            words.append((parts[0].strip(), parts[2].strip()))
    return words


def main(sorter_db, cedict_u8, essay_txt, out_path, phrase_pinyin_txt=None, latin_words_tsv=None):
    weight = defaultdict(float)
    with open(essay_txt, encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 2:
                weight[parts[0]] = max(weight[parts[0]], float(parts[1]))

    # The sorter blanks "simplified" on secondary rows (了/了 next to 了/瞭); get it back.
    # Pinyin also comes from CC-CEDICT itself: the sorter loses tone marks on "o" (wǒ -> wo).
    simplified_of = defaultdict(set)
    pinyin_of = defaultdict(list)     # (traditional, simplified) -> numbered readings
    with open(cedict_u8, encoding="utf-8") as f:
        for line in f:
            if line.startswith("#"):
                continue
            m = re.match(r"(\S+) (\S+) \[([^\]]*)\]", line)
            if not m:
                continue
            trad, simp, numbered = m.groups()
            simplified_of[trad].add(simp)
            pinyin_of[(trad, simp)].append(numbered)

    t2tw, tw2t = opencc.OpenCC("t2tw"), opencc.OpenCC("tw2t")
    sorter = sqlite3.connect(sorter_db)
    rows = sorter.execute("SELECT simplified, traditional, pinyin, definitionsInEnglish, shortGloss FROM entries").fetchall()
    if any(not short for *_, short in rows):
        sys.exit(f"{sorter_db} has words without a short meaning. Update the sorter, run it, then try again.")

    entries = []                          # (simplified, traditional, pinyin, gloss, definitions, freq)
    claims = defaultdict(list)            # (word, kind) -> [(score, entry id)]
    for simp, trad, pinyin, defs, short in rows:
        simps = {simp} if simp else simplified_of.get(trad, {trad})
        # The keyboard only looks up candidates, and Rime's candidates come from its
        # dictionaries, which are built on rime-essay. Words not in essay never show up.
        if len(trad) > 1 and trad not in weight:
            continue
        groups = senses(defs)
        entry_id = len(entries) + 1
        numbered = [r for sp in sorted(simps) for r in pinyin_of.get((trad, sp), [])]
        entries.append((min(simps), trad, readings(numbered) if numbered else pinyin.replace("|", ", "),
                        short, "\n".join("; ".join(g) for g in groups), 0))
        # Prefer real entries over "variant of ..." ones, then the more common word.
        variant = all(is_weak(g[0]) for g in groups)
        # essay spells 裏, CC-CEDICT 裡: count a word under all its Traditional spellings.
        common = max(weight.get(form, 0.0) for form in (trad, t2tw.convert(trad), tw2t.convert(trad)))
        # For the English search, which lists common words first. A word counts under its other spellings
        # (為 and 爲, 吃 and 喫), but not one that is a word of its own: 㕥 "old variant of 以" is rare, 以 isn't.
        spellings = {trad} if variant else {trad, *({simp} if simp else ()), *({"喫"} if trad == "吃" else ())} | {
            form for form in (t2tw.convert(trad), tw2t.convert(trad))
            if form not in simplified_of or simplified_of[form] & simps}
        most = max(weight.get(form, 0.0) for form in spellings)
        entries[-1] = (*entries[-1][:-1], int(most))
        score = (0 if variant else 1, common, 1 if simp else 0)
        for s in simps:
            claims[(s, SIMPLIFIED)].append((score, entry_id))
        claims[(trad, TRADITIONAL)].append((score, entry_id))
        for form in {t2tw.convert(trad), tw2t.convert(trad)} - {trad}:   # 裡 and 裏
            claims[(form, TRADITIONAL)].append((score, entry_id))

    db = sqlite3.connect(":memory:")  # written at the end: a failed run must not cost a working dictionary
    db.executescript("""
        PRAGMA page_size = 4096;
        CREATE TABLE entries (
            id INTEGER PRIMARY KEY,
            simplified TEXT NOT NULL,
            traditional TEXT NOT NULL,
            pinyin TEXT NOT NULL,
            gloss TEXT NOT NULL,          -- one short meaning, for under a candidate
            definitions TEXT NOT NULL,    -- every sense, one per line
            freq INTEGER NOT NULL         -- how common the word is in rime-essay
        );
        -- Every written form -> its entry. kind 0: as Simplified text, 1: as Traditional text.
        CREATE TABLE words (
            word TEXT NOT NULL,
            kind INTEGER NOT NULL,
            entry INTEGER NOT NULL,
            PRIMARY KEY (word, kind)
        ) WITHOUT ROWID;
        -- Pinyin of phrases with no entry of their own (phrase-pinyin-data), by every written form.
        CREATE TABLE phrase_pinyin (
            phrase TEXT PRIMARY KEY,
            pinyin TEXT NOT NULL
        ) WITHOUT ROWID;
    """)
    if latin_words_tsv:
        # Latin-letter words (OK, KTV, 卡拉OK): the list's meaning, unless CC-CEDICT has the word.
        s2t = opencc.OpenCC("s2t")
        known = {w for w, _ in claims}
        added = 0
        for word, meaning in read_latin_words(latin_words_tsv):
            trad = s2t.convert(word)
            if word in known or trad in known or not meaning:
                continue
            entries.append((word, trad, "", meaning, meaning, int(weight.get(trad, 0.0))))
            entry_id = len(entries)
            claims[(word, SIMPLIFIED)].append((1, entry_id))
            claims[(trad, TRADITIONAL)].append((1, entry_id))
            known.update((word, trad))
            added += 1
        print(f"{added} Latin-letter words added from {latin_words_tsv}")
    db.executemany("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?)",
                   [(i + 1, *e) for i, e in enumerate(entries)])
    db.executemany("INSERT INTO words VALUES (?, ?, ?)",
                   [(w, k, max(c)[1]) for (w, k), c in claims.items()])
    phrase_count = 0
    if phrase_pinyin_txt:
        s2t, s2tw = opencc.OpenCC("s2t"), opencc.OpenCC("s2tw")
        known = {w for w, _ in claims}
        rows = {}
        for phrase, pinyin in read_phrase_pinyin(phrase_pinyin_txt).items():
            if phrase in known:
                continue  # CC-CEDICT has the word, with its own pinyin
            phrase_count += 1
            for form in {phrase, s2t.convert(phrase), s2tw.convert(phrase)}:
                rows.setdefault(form, pinyin)
        db.executemany("INSERT INTO phrase_pinyin VALUES (?, ?)", sorted(rows.items()))
    db.commit()
    if os.path.exists(out_path):
        os.remove(out_path)
    db.execute("VACUUM INTO ?", (out_path,))
    db.close()
    print(f"{len(entries)} entries, {len(claims)} forms, {phrase_count} phrase readings -> {out_path} "
          f"({os.path.getsize(out_path) / 1e6:.1f} MB)", file=sys.stderr)


if __name__ == "__main__":
    main(*sys.argv[1:7])
