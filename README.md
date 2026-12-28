# BananaBoard data

The open data files inside [BananaBoard](https://github.com/invisiblesushi), a Chinese keyboard for Android with English meanings under each suggestion, and the scripts that build them.

<p>
  <img src="screenshots/meanings.jpg" alt="BananaBoard showing English meanings under Chinese suggestions" width="300">
  <img src="screenshots/word-card.jpg" alt="BananaBoard word card with the meanings of one word" width="300">
</p>

The BananaBoard app itself is closed source. Its data comes from open projects whose licences ask that the data, and changes to it, stay available to everyone. This repository is where they are.

**Download:** the built files for each app version are on the [Releases](../../releases) page, one release per app version (tag `v<app version>`). They are not kept in git, so the history stays small.

## Files

| File | What it is | Made from | Licence |
| --- | --- | --- | --- |
| `dict.db` | English meanings and pinyin for each Chinese suggestion; pinyin of phrases | [CC-CEDICT](https://cc-cedict.org) via the [CC-CEDICT sorter](https://github.com/invisiblesushi/CC-CEDICT-Chinese-Dictionary-English-Glossary-Frequency-Sorter), [phrase-pinyin-data](https://github.com/mozillazg/phrase-pinyin-data) (MIT), [rime-essay](https://github.com/rime/rime-essay) word counts, meanings of Latin-letter words from `rime/latin/latin_words.tsv` | CC BY-SA 4.0 |
| `predict.db` | Next-word suggestions (帥 → 哥, 我們 → 一起) | [rime-essay](https://github.com/rime/rime-essay) (LGPL-3.0), word pairs counted in [Tatoeba](https://tatoeba.org) sentences (CC BY 2.0 FR) | LGPL-3.0, with Tatoeba credit |
| `en_words.txt` | The 40,000 most common English words, for English suggestions | [wordfreq](https://github.com/rspeer/wordfreq) | CC BY-SA 4.0 |
| `rime-data.zip` | The Rime input data the app ships: pinyin and Zhuyin schemas and dictionaries, emoji, OpenCC conversion data | [rime-luna-pinyin](https://github.com/rime/rime-luna-pinyin), [rime-bopomofo](https://github.com/rime/rime-bopomofo), [rime-terra-pinyin](https://github.com/rime/rime-terra-pinyin), [rime-prelude](https://github.com/rime/rime-prelude), [rime-essay](https://github.com/rime/rime-essay), [rime-emoji](https://github.com/rime/rime-emoji) (LGPL-3.0); [OpenCC](https://github.com/BYVoid/OpenCC) (Apache-2.0) | Each its own |
| `latin_words.txt` (in `rime-data.zip`) | Latin-letter words used in everyday Chinese (OK, KTV, 卡拉OK), offered when typed in Chinese mode | `rime/latin/latin_words.tsv` (in git): some entries from CC-CEDICT, the rest written for BananaBoard | CC BY-SA 4.0 |
| `rime/` (in git) | BananaBoard's Rime settings, its changes to the schemas (`*.custom.yaml`) and its no-learning schemas for private fields (`*_private.schema.yaml`) | | LGPL-3.0, like the schemas they change |
| `scripts/` (in git) | The scripts that build the files above | | MIT |

Details and full licence texts: [LICENSE.md](LICENSE.md) and [licenses/](licenses/).

## Building the files yourself

Needs Python 3 with `pip install opencc wordfreq`, plus git and a C++ compiler for `predict.db`.

**`dict.db`**: run the [CC-CEDICT sorter](https://github.com/invisiblesushi/CC-CEDICT-Chinese-Dictionary-English-Glossary-Frequency-Sorter) first (it makes `cedict.sqlite`; it decides the order of the meanings and the short one, using a hand-picked list and, if you have run its AI Glosses project, a local AI model's choices), and clone phrase-pinyin-data. Then:

```bash
python3 scripts/make-dictionary.py \
  <sorter>/data/output/cedict.sqlite <sorter>/data/input/cedict_ts.u8 \
  <rime data>/essay.txt dict.db \
  <phrase-pinyin-data>/pinyin.txt rime/latin/latin_words.tsv
```

**`predict.db`**: the sorter's Example Sentences project also writes `word_pairs.tsv` (from Tatoeba). Then:

```bash
scripts/build-predict-tool.sh                      # builds librime-predict's tool (needs libmarisa-dev)
python3 scripts/make-predict-data.py <rime data>/essay.txt \
  --pairs <sorter>/data/output/word_pairs.tsv > predict.txt
build/predict-tool/build_predict predict.db < predict.txt
```

**`latin_words.txt`**: `python3 scripts/make-latin-words.py` (reads `rime/latin/latin_words.tsv`). Pass the same `.tsv` as the 6th argument to `make-dictionary.py` to give these words their meanings in `dict.db`.

**`en_words.txt`**: `python3 scripts/make-english-words.py` (writes it next to the app's other assets; change `OUT` in the script to write elsewhere).

**Rime data**: `scripts/fetch-rime.sh` downloads every Rime project at the exact version BananaBoard ships (the commits are listed at the top of the script). It was written for the app's own folder layout; change `ASSETS_DIR` to download somewhere else.

## Credits

- **CC-CEDICT**: MDBG and contributors, CC BY-SA 4.0.
- **Tatoeba**: sentences by Tatoeba's contributors, CC BY 2.0 FR. BananaBoard uses only counts of which word follows which, not the sentences themselves.
- **wordfreq**: Robyn Speer, data CC BY-SA 4.0.
- **Rime**: RIME developers, LGPL-3.0 (data) and BSD-3-Clause (librime, librime-predict).
- **OpenCC**: Carbo Kuo and contributors, Apache-2.0.
- **phrase-pinyin-data**: mozillazg, MIT.
- **jieba**: Sun Junyi, MIT. Its word list is used only to split Tatoeba sentences into words when counting word pairs.
