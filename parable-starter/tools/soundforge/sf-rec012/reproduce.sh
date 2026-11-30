#!/usr/bin/env bash
# Rebuild the historical comparisons, final scientific screens and audition files.
set -euo pipefail
if [[ $# != 3 ]]; then
    printf '%s\n' 'Usage: bash reproduce.sh PARABLE_STARTER PINNED_TAKE03 NEW_OUT' >&2
    exit 2
fi
s=$(cd "$1" && pwd)
di=$(realpath "$2")
lab=$(cd "$(dirname "$0")" && pwd)
mkdir "$3"
o=$(cd "$3" && pwd)
repo=repos/amstarhd-dev/parable
history=parable-starter/tools/resources/ts808_probe/reduced.h
for pair in 'initial:3442147a3e4aae7c1b1a976c0efd9ec0a4fcdac0' 'aa:2d4a94154f5051e479f70bdafc017a427d93a830'; do
    gh api "$repo/contents/$history?ref=${pair#*:}" -H 'Accept: application/vnd.github.raw+json' >"$o/${pair%:*}.h"
done
python3 "$lab/stage.py" "$s" "$o/initial.h" "$o/aa.h" "$o/staged" >"$o/source-hashes.txt"
printf '%s  %s\n' 75ae5e73c72e6774fb75e6318dc91ba66347fb65290949e947144033eb648f52 "$di" | sha256sum --check
common=(-O3 -DNDEBUG -std=c++17 -Wall -Wextra -Werror -I "$o/staged" -I "$s/include" -I "$s/src" -I "$s/tools"
        "-DRAT_FIXTURES=\"$s/tests/fixtures/rat\"")
model=("$lab/port.cpp" "$o/staged/port_anchor.cpp")
for math in plain fma; do
    flags=()
    [[ $math == plain ]] || flags+=(-mfma)
    c++ "${common[@]}" "${flags[@]}" -DTS_PORT_CASCADE "$lab/screen.cpp" "${model[@]}" "$o"/staged/ts808x*.cpp -o "$o/screen-$math"
    for tone in 0 1 2; do
        for check in tones alias attack; do
            "$o/screen-$math" port10 "$check" "$tone" >"$o/$math-$check-$tone.csv"
        done
    done
done
for old in probe aa1 aa2 aa4; do
    for check in tones alias attack; do
        "$o/screen-plain" "$old" "$check" 1 >"$o/$old-$check.csv"
    done
done
"$o/screen-plain" 32x alias 1 >"$o/32x-alias.csv"

c++ "${common[@]}" -DTS_PORT_CASCADE "$lab/diagnostic.cpp" "${model[@]}" -o "$o/diagnostic"
"$o/diagnostic" guards - >"$o/guards.csv"
"$o/diagnostic" overload - >"$o/overload.csv"
"$o/diagnostic" spice "$s/tests/fixtures/ts808/transient.csv" >"$o/spice-fixture.csv"
"$o/diagnostic" timing "$di" >"$o/timing.csv"
python3 "$lab/fir.py" >"$o/fir.csv"

c++ "${common[@]}" -DTS_PORT_CASCADE -DTS_PORT_FACTOR=10 "$lab/audition.cpp" "${model[@]}" -o "$o/audition"
mkdir "$o/wavs"
answers=(1 0 0 1 0)
for i in 0 1 2 3 4; do
    "$o/audition" "$di" "$o/wavs" "$i" "${answers[$i]}" >"$o/wavs/item-$i.csv"
done
python3 "$lab/audio_package.py" "$o/wavs" "$di" "$lab/AUDIO_NOTICE.md" "$o/blind.zip" "$o/key.csv"
