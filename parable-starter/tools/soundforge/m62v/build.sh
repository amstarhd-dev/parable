#!/usr/bin/env bash
set -euo pipefail
lab="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
out="$(realpath -m "$1")"
rate="$2"
arm_prefix="${ARM_PREFIX:-arm-none-eabi-}"
shift 2
mkdir -p "$out"
python3 "$lab/generate.py" "$rate" "$out/network.inc" --integration "${M62V_INTEGRATION:-trap}"
common=(-std=c++17 -O3 -Wall -Wextra -Werror -ffp-contract=fast -fno-math-errno -I"$out")
c++ "${common[@]}" "$@" "$lab/host.cpp" -o "$out/host"
if command -v "${arm_prefix}g++" >/dev/null; then
    arm_flags=(-mcpu=cortex-m7 -mthumb -mfpu=fpv5-d16 -mfloat-abi=hard -fno-exceptions
               -fno-rtti -fno-builtin -fno-tree-loop-distribute-patterns -fstack-usage -nostdlib)
    "${arm_prefix}g++" "${common[@]}" "${arm_flags[@]}" "$@" -Wl,-Map,"$out/replay.map" \
        -T"$lab/replay.ld" "$lab/replay.cpp" -o "$out/replay.elf"
    "${arm_prefix}size" "$out/replay.elf"
fi
