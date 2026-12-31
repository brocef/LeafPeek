#!/bin/bash
# Plays the story on LeafPeek 0.4.0 and writes all files into a new folder. Usage: record.sh <worktree at v0.4.0> <new folder>
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); tree=$1; out=$2
[ "$(git -C "$tree" describe --tags --exact-match HEAD)" = v0.4.0 ]
[ -z "$(git -C "$tree" status --porcelain --untracked-files=no)" ]
mkdir "$out"
node "$here/story.mjs" > "$out/story.jsonl"
mkdir -p "$tree/rust/web/tests"
cp "$here/from_0_4_0.rs" "$tree/rust/web/tests/from_0_4_0.rs"
play() { (cd "$tree/rust" && FROM_0_4_0="$out" cargo test -q --locked -p leafpeek-web --features page,proof --test from_0_4_0 -- --ignored --exact "$1" --nocapture); }
play plays
node "$here/message.mjs" "$tree" "$out"
play draws
for name in story views drawings; do gzip -9 -n -c "$out/$name.jsonl" > "$out/$name.jsonl.gz"; done
