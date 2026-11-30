#!/usr/bin/env bash
# BOOT_NONE link only. This script never opens USB, flashes, or packages firmware.
set -euo pipefail
lab=$1
source=$2
frozen=$3
arm=$4
sdk=$5
prior_build=$6
prior_source=$7
trace=$8
out=$9
mkdir -p "$out"
work=$(cd "$out" && pwd)
for mode in 1 2 3; do
    native=$work/native-$mode
    board=$work/board-$mode
    python3 "$lab/bench_stage.py" "$frozen" "$native" "$mode"
    python3 "$native/bench/build.py" --source "$source" --sdk "$sdk" --arm "$arm" \
        --rec14 "$prior_build" --rec13 "$prior_source" --out "$board" --variant b
    cp "$board/build.json" "$work/arm-$mode.json"
    cp "$board/sections.txt" "$work/sections-$mode.txt"
    c++ -O3 -DNDEBUG -std=c++17 -DREC015_CORRECTION -DREC017_CORRECTION \
        "-I$native" "-I$prior_source" "-I$source/include" \
        "$native/bench/audit.cpp" "$native/behavior.cpp" -o "$work/setup-$mode"
    elf=$board/build/muff_behavior_seed3.elf
    python3 "$native/bench/audit.py" "$trace" "$elf" "$work/setup-$mode" >"$work/isa-$mode.csv"
    python3 "$lab/profile.py" "$elf" "$work/setup-$mode" "$arm" "$trace" \
        "$board/behavior.cpp" >"$work/profile-$mode.csv"
done
