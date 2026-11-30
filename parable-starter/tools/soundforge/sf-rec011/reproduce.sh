#!/usr/bin/env bash
set -euo pipefail

if [[ $# != 5 ]]; then
    printf '%s\n' 'Usage: bash reproduce.sh PARABLE_STARTER PR110_BUILD PR108_TOOLS TAKE03 OUT' >&2
    exit 2
fi
source_dir=$(cd "$1" && pwd)
base=$(cd "$2" && pwd)
prior=$(cd "$3" && pwd)
di=$(realpath "$4")
lab=$(cd "$(dirname "$0")" && pwd)
mkdir "$5"
out=$(cd "$5" && pwd)
printf '%s  %s\n' 75ae5e73c72e6774fb75e6318dc91ba66347fb65290949e947144033eb648f52 "$di" | sha256sum --check

cxx=${CXX:-c++}
fixtures="-DRAT_FIXTURES=\"$source_dir/tests/fixtures/rat\""
common=(-O3 -DNDEBUG -Wall -Wextra -Werror -std=c++17 -I "$source_dir/tools" "$fixtures")
recover=(-DRAT_RECOVERY_PAIR -DRAT_REC010_ORDERED -DRAT_REC010_MIXED)
"$cxx" -O3 -DNDEBUG -std=c++17 -I "$source_dir/include" -I "$source_dir/src" \
    -I "$source_dir/tools" "$fixtures" "$source_dir/tests/test_rat.cpp" "$source_dir/src/parable_rat.cpp" -o "$out/reference-test"
"$out/reference-test" >"$out/reference-test.log"

python3 "$source_dir/tools/soundforge/sf-rec010/screen.py" "$prior/screen.cpp" "$out/reference-screen.cpp"
for fp in plain fma; do
    fuse=()
    [[ $fp == plain ]] || fuse+=(-mfma)
    for oracle in main approved; do
        comparison=()
        [[ $oracle == main ]] || comparison+=(-DRAT_REC010_APPROVED)
        bin="$out/reference-$fp-$oracle"
        "$cxx" "${common[@]}" "${recover[@]}" "${fuse[@]}" "${comparison[@]}" -I "$base" \
            "$out/reference-screen.cpp" "$base/parable_rat.cpp" -o "$bin"
        "$bin" "$di" >"$bin.csv" 2>"$bin-alias.csv"
    done
done

for variant in ordinary alternative; do
    candidate="$out/$variant"
    python3 "$lab/stage.py" "$base" "$candidate"
    local_rate=()
    [[ $variant == ordinary ]] || local_rate+=(-DRAT_LOCAL_4X)
    for tool in screen alias timing; do
        "$cxx" "${common[@]}" "${recover[@]}" "${local_rate[@]}" -I "$candidate" \
            "$lab/$tool.cpp" "$candidate/parable_rat_rate.cpp" -o "$candidate/$tool"
    done
    for mode in tones transients guards fir; do
        "$candidate/screen" "$mode" "$di" >"$candidate/$mode.csv" 2>"$candidate/$mode.log"
    done
    for mode in grid high nodes; do
        "$candidate/alias" "$mode" >"$candidate/alias-$mode.csv"
    done
    "$cxx" "${common[@]}" "${recover[@]}" "${local_rate[@]}" -mfma -I "$candidate" \
        "$lab/alias.cpp" "$candidate/parable_rat_rate.cpp" -o "$candidate/alias-fma"
    "$candidate/alias-fma" grid >"$candidate/alias-grid-fma.csv"
done

python3 "$lab/transport.py" >"$out/linear-transport.csv"
for variant in ordinary alternative; do
    "$out/$variant/timing" "$di" >"$out/$variant/timing.csv"
done
