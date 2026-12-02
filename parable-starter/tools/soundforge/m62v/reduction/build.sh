#!/usr/bin/env bash
set -euo pipefail
lab="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
out="$(realpath -m "$1")"
arm_prefix="${ARM_PREFIX:-arm-none-eabi-}"
mkdir -p "$out"
python3 "$lab/fit.py" "$lab/../data/spice/sweep.csv" "$out/tables.h" "$out/fit.json"
common=(-O3 -std=c++17 -Wall -Wextra -Werror -fno-math-errno -ffp-contract=fast -I"$out")
for factor in 1 2 4; do
    c++ "${common[@]}" -DM62V_FACTOR="$factor" "$lab/host.cpp" -o "$out/host$factor"
    if command -v "${arm_prefix}g++" >/dev/null; then
        "${arm_prefix}g++" "${common[@]}" -DM62V_FACTOR="$factor" -mthumb -mcpu=cortex-m7 \
            -mfpu=fpv5-d16 -mfloat-abi=hard -nostdlib -fno-exceptions -fno-rtti \
            -fno-tree-loop-distribute-patterns -ffunction-sections -fdata-sections -fstack-usage \
            -Wl,--gc-sections,-u,reset_circuit "-Wl,-Map,$out/reduced$factor.map" -T"$lab/../replay.ld" \
            "$lab/arm.cpp" -o "$out/reduced$factor.elf"
        "${arm_prefix}size" "$out/reduced$factor.elf"
    fi
done
