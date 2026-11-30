#!/usr/bin/env bash
# Rebuild the exact split image and run the native fixture without a board.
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
python3 "$lab/bench_stage.py" "$frozen" "$work/native" 3
for pass in first repeat; do
    python3 "$work/native/bench/build.py" --source "$source" --sdk "$sdk" --arm "$arm" \
        --rec14 "$prior_build" --rec13 "$prior_source" --out "$work/$pass" --variant b
done
image=build/muff_behavior_seed3.bin
cmp "$work/first/$image" "$work/repeat/$image"
(cd "$work" && sha256sum "first/$image" "repeat/$image") >"$work/build-repeat.txt"
"$arm/arm-none-eabi-g++" -O3 -std=gnu++17 -DREC015_CORRECTION -DREC017_CORRECTION \
    -mcpu=cortex-m7 -mthumb -mfpu=fpv5-d16 -mfloat-abi=hard \
    -fno-fast-math -fno-finite-math-only -ffunction-sections -fdata-sections \
    -fstack-usage "-I$work/native" "-I$prior_source" "-I$source/include" \
    "$work/native/bench/audit.cpp" "$work/native/behavior.cpp" -nostartfiles --specs=nosys.specs \
    -Wl,--gc-sections "-T$work/native/bench/audit.ld" -o "$work/startup.elf"
python3 "$prior_source/arm_start.py" "$trace" "$work/startup.elf" "$work/first/expected.inc" \
    >"$work/startup.csv"
