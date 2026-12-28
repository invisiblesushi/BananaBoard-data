#!/usr/bin/env bash
# Downloads what the :rime module needs, at fixed versions:
#   - librime and its libraries, ready-built for Android by the fcitx5-android project
#     (https://github.com/fcitx5-android/prebuilt) -> rime/prebuilt/
#   - Rime data: pinyin (luna_pinyin), Zhuyin (bopomofo + terra_pinyin dictionary),
#     essay, prelude, emoji, and OpenCC data -> rime/src/main/assets/rime/
# Tracked in git and kept: default.yaml, *.custom.yaml, predict.db (next-word data, made by
# scripts/make-predict-data.py) and latin_words.txt (scripts/make-latin-words.py).
#
# Run from anywhere, in WSL or Git Bash:   bash scripts/fetch-rime.sh
# Needs: git. Downloads roughly 60 MB; nothing is compiled.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PREBUILT_DIR="$ROOT/rime/prebuilt"
ASSETS_DIR="$ROOT/rime/src/main/assets/rime"

# Pinned versions. Update deliberately, then rebuild and test.
PREBUILT_REPO="https://github.com/fcitx5-android/prebuilt.git"
PREBUILT_COMMIT="3f987c60ae1485a7b2a2cf7db301726af4700f29"   # built with NDK 28.0.13004108
PRELUDE_COMMIT="cdda3e9a58eb8e980004c69daecd7692df48c02b"
ESSAY_COMMIT="aacf6d4b09294574231b56630584b62707c5aa27"
LUNA_COMMIT="0eeea1a5e3cdb5b5367c0d3befa602cb73fa987f"
BOPOMOFO_COMMIT="03edcf12bc5bcabf79a876eefc849943e8323eda"
TERRA_COMMIT="9883eb491ee51be286767c48999a47b6749fdba6"
EMOJI_COMMIT="afd6d297cd2c75feb5c389d79ea9768a2b22295b"

ABIS=(arm64-v8a x86_64)
LIBS=(librime glog leveldb lua marisa opencc yaml-cpp)

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

# Clone only the listed paths of a repo at a given commit.
sparse_fetch() {
  local repo="$1" commit="$2" dir="$3"; shift 3
  git clone --quiet --filter=blob:none --no-checkout "$repo" "$dir"
  git -C "$dir" sparse-checkout set --no-cone "$@"
  git -C "$dir" -c advice.detachedHead=false checkout --quiet "$commit"
}

echo "Fetching prebuilt librime ($PREBUILT_COMMIT)..."
patterns=("/toolchain-versions.json" "/opencc/data/" "/librime/*/include/")
for lib in "${LIBS[@]}"; do
  for abi in "${ABIS[@]}"; do patterns+=("/$lib/$abi/lib/*.a"); done
done
sparse_fetch "$PREBUILT_REPO" "$PREBUILT_COMMIT" "$TMP/prebuilt" "${patterns[@]}"

rm -rf "$PREBUILT_DIR"
for lib in "${LIBS[@]}"; do
  for abi in "${ABIS[@]}"; do
    mkdir -p "$PREBUILT_DIR/$lib/$abi/lib"
    cp "$TMP/prebuilt/$lib/$abi/lib/"*.a "$PREBUILT_DIR/$lib/$abi/lib/"
  done
done
for abi in "${ABIS[@]}"; do
  cp -r "$TMP/prebuilt/librime/$abi/include" "$PREBUILT_DIR/librime/$abi/"
done
cp "$TMP/prebuilt/toolchain-versions.json" "$PREBUILT_DIR/"

echo "Fetching Rime data..."
sparse_fetch https://github.com/rime/rime-prelude.git "$PRELUDE_COMMIT" "$TMP/prelude" \
  /key_bindings.yaml /punctuation.yaml /symbols.yaml /LICENSE
sparse_fetch https://github.com/rime/rime-essay.git "$ESSAY_COMMIT" "$TMP/essay" /essay.txt /LICENSE
sparse_fetch https://github.com/rime/rime-luna-pinyin.git "$LUNA_COMMIT" "$TMP/luna" \
  /luna_pinyin.dict.yaml /luna_pinyin.schema.yaml /luna_pinyin_simp.schema.yaml \
  /luna_pinyin_tw.schema.yaml /pinyin.yaml /LICENSE
sparse_fetch https://github.com/rime/rime-bopomofo.git "$BOPOMOFO_COMMIT" "$TMP/bopomofo" \
  /bopomofo.schema.yaml /bopomofo_tw.schema.yaml /zhuyin.yaml /LICENSE
sparse_fetch https://github.com/rime/rime-emoji.git "$EMOJI_COMMIT" "$TMP/emoji" \
  /opencc/emoji.json /opencc/emoji_word.txt /opencc/emoji_category.txt /LICENSE
sparse_fetch https://github.com/rime/rime-terra-pinyin.git "$TERRA_COMMIT" "$TMP/terra" \
  /terra_pinyin.dict.yaml /LICENSE

# Keep our own files (default.yaml, *.custom.yaml and *_private.schema.yaml, tracked in git); replace everything else.
find "$ASSETS_DIR" -mindepth 1 ! -name default.yaml ! -name '*.custom.yaml' ! -name '*_private.schema.yaml' ! -name predict.db ! -name latin_words.txt \
  -exec rm -rf {} + 2>/dev/null || true
mkdir -p "$ASSETS_DIR/opencc" "$ROOT/rime/licenses"
cp "$TMP/prelude/"{key_bindings,punctuation,symbols}.yaml "$ASSETS_DIR/"
cp "$TMP/essay/essay.txt" "$ASSETS_DIR/"
cp "$TMP/luna/"{luna_pinyin.dict,luna_pinyin.schema,luna_pinyin_simp.schema,luna_pinyin_tw.schema,pinyin}.yaml "$ASSETS_DIR/"
cp "$TMP/bopomofo/"{bopomofo.schema,bopomofo_tw.schema,zhuyin}.yaml "$ASSETS_DIR/"
cp "$TMP/terra/terra_pinyin.dict.yaml" "$ASSETS_DIR/"
cp "$TMP/emoji/opencc/"emoji* "$ASSETS_DIR/opencc/"
cp "$TMP/prebuilt/opencc/data/"*.json "$TMP/prebuilt/opencc/data/"*.ocd2 "$ASSETS_DIR/opencc/"
cp "$TMP/prelude/LICENSE" "$ROOT/rime/licenses/rime-prelude-LICENSE.txt"
cp "$TMP/essay/LICENSE" "$ROOT/rime/licenses/rime-essay-LICENSE.txt"
cp "$TMP/luna/LICENSE" "$ROOT/rime/licenses/rime-luna-pinyin-LICENSE.txt"
cp "$TMP/bopomofo/LICENSE" "$ROOT/rime/licenses/rime-bopomofo-LICENSE.txt"
cp "$TMP/terra/LICENSE" "$ROOT/rime/licenses/rime-terra-pinyin-LICENSE.txt"
cp "$TMP/emoji/LICENSE" "$ROOT/rime/licenses/rime-emoji-LICENSE.txt"

echo
echo "Done."
echo "  Libraries: $(du -sh "$PREBUILT_DIR" | cut -f1)  in rime/prebuilt/"
echo "  Rime data: $(du -sh "$ASSETS_DIR" | cut -f1)  in rime/src/main/assets/rime/"
