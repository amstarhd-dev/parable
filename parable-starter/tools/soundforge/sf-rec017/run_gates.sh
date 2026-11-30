#!/usr/bin/env bash
# Run the unchanged REC015 stimuli against both pinned references.
set -euo pipefail

lab=$1
source=$2
frozen=$3
validator=$4
out=$5
mkdir -p "$out/stage"
work=$(cd "$out" && pwd)
python3 "$lab/stage.py" "$frozen" "$work/stage"
python3 "$lab/holdout.py" "$validator" "$work/stage/validate.cpp"
stage=$work/stage
flags=(-std=c++17 -DNDEBUG -DREC015_CORRECTION -DREC017_CORRECTION
       "-I$stage" "-I$source/include" "-I$source/tools"
       "-DRAT_FIXTURES=\"$source/tests/fixtures/rat\"")
inputs=("$stage/validate.cpp" "$stage/behavior.cpp" "$source/src/parable_muff.cpp")
tmp=$(mktemp -d "${TMPDIR:-/tmp}/rec017-gates.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
run() {
    local kind=$1 ref model partition gate prefix binary
    local -a build refs oracle
    shift
    local -a modes=("$@")
    case "$kind" in
        plain) build=(-O3 -ffp-contract=off);;
        fma) build=(-O3 -mfma -ffp-contract=fast);;
        san) build=(-O1 -g -ffp-contract=off -fsanitize=address,undefined
                    -fno-omit-frame-pointer -no-pie);;
    esac
    for model in "${modes[@]}"; do
        # Sanitizers exercise the implementation guards once per architecture.
        refs=(orig approved)
        if [[ "$kind" == san ]]; then refs=(orig); fi
        for ref in "${refs[@]}"; do
            oracle=()
            if [[ "$ref" == approved ]]; then oracle=(-DREC017_APPROVED); fi
            prefix=$work/$kind-$ref-$model
            binary=$tmp/$kind-$ref-$model
            c++ "${flags[@]}" "${build[@]}" "-DREC017_MODE=$model" "${oracle[@]}" "${inputs[@]}" -o "$binary"
            "$binary" guards 0 >"$prefix-guards.csv"
            if [[ "$kind" == san ]]; then continue; fi
            for gate in tones windows alias; do
                for partition in 0 1 2; do
                    "$binary" "$gate" "$partition" >"$prefix-$gate-$partition.csv"
                done
            done
            if [[ "$ref" == orig ]]; then
                "$binary" spice "$source/tests/fixtures/muff/transient.csv" >"$prefix-spice.csv"
            fi
        done
    done
}
run plain 3 2 &
plain=$!
run fma 3 2 &
fma=$!
wait "$plain"
wait "$fma"
run san 3 2
