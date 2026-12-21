# Licences

This repository holds data and scripts with different licences. Each built file keeps the licence of the data it was made from.

## Scripts and settings written for BananaBoard

`scripts/` is under the MIT licence:

```
MIT License

Copyright (c) 2026 Daniel Chen

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

`rime/` changes Rime's schemas, which are LGPL-3.0, so these files are LGPL-3.0 too. `rime/latin/latin_words.tsv` holds entries from CC-CEDICT, so it is CC BY-SA 4.0.

## Built files (on the Releases page)

| File | Licence | Full text |
| --- | --- | --- |
| `dict.db` | CC BY-SA 4.0 (from CC-CEDICT). Its phrase pinyin comes from phrase-pinyin-data (MIT, © mozillazg) | [licenses/CC-BY-SA-4.0.txt](licenses/CC-BY-SA-4.0.txt) |
| `en_words.txt` | CC BY-SA 4.0 (from wordfreq) | [licenses/CC-BY-SA-4.0.txt](licenses/CC-BY-SA-4.0.txt) |
| `predict.db` | LGPL-3.0 (from rime-essay). Word-pair counts from Tatoeba, CC BY 2.0 FR: <https://creativecommons.org/licenses/by/2.0/fr/> ([full text](licenses/CC-BY-2.0-FR.txt)) | [licenses/LGPL-3.0.txt](licenses/LGPL-3.0.txt) (with [GPL-3.0](licenses/GPL-3.0.txt), which LGPL-3.0 builds on) |
| `rime-data.zip` | Rime data: LGPL-3.0. OpenCC data: Apache-2.0. `latin_words.txt`: CC BY-SA 4.0 (some entries from CC-CEDICT) | [LGPL-3.0](licenses/LGPL-3.0.txt), [Apache-2.0](licenses/Apache-2.0.txt), [CC-BY-SA-4.0](licenses/CC-BY-SA-4.0.txt) |

The tool that turns `predict.txt` into `predict.db` is built from librime and librime-predict (BSD-3-Clause, [licenses/BSD-3-Clause.txt](licenses/BSD-3-Clause.txt)); it is not shipped.
