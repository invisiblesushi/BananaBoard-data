#!/usr/bin/env bash
# Builds librime-predict's build_predict tool, which turns make-predict-data.py's output into
# predict.db. Needs git, g++, and the marisa-trie library (Debian/Ubuntu: apt install libmarisa-dev
# libboost-dev). Only four source files are compiled; librime's logging is left out.
#
#   scripts/build-predict-tool.sh            # makes build/predict-tool/build_predict
#   python3 scripts/make-predict-data.py rime/src/main/assets/rime/essay.txt \
#       --pairs <sorter>/data/output/word_pairs.tsv > predict.txt
#   build/predict-tool/build_predict rime/src/main/assets/rime/predict.db < predict.txt
set -euo pipefail
OUT="${1:-build/predict-tool}"
mkdir -p "$OUT/gen/rime"
cd "$OUT"
[ -d librime ] || git clone -q --depth 1 https://github.com/rime/librime
[ -d librime-predict ] || git clone -q --depth 1 https://github.com/rime/librime-predict
: > gen/rime/build_config.h  # no RIME_ENABLE_LOGGING: no glog needed
g++ -std=c++17 -O2 -Igen -Ilibrime/src -Ilibrime/include -Ilibrime-predict/src \
    librime-predict/tools/build_predict.cc librime-predict/src/predict_db.cc \
    librime/src/rime/dict/mapped_file.cc librime/src/rime/dict/string_table.cc \
    -lmarisa -o build_predict
echo "Built $OUT/build_predict"
