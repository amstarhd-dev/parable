# Reproduce SF-REC-016

Use a clean checkout of this PR and an empty scratch directory. Set
`S` to the absolute `parable-starter` path and `LAB` to
`$S/tools/soundforge/sf-rec016`. The baseline is main
`767a3c402b972fc20df8aea0729adf794f4b7a38`. The three frozen Muff
source files and `tests/fixtures/muff` have no diff against
`bdecc9db45806db6befcb34fbc064671e5146788`. The original focused
circuit/safety command is the first compile in the REC015 reproduction
note. The new host commands use GCC 14.2.0, Python 3.12, NumPy 2.3.5
and SciPy 1.17.0. [REC015 exact reproduction](https://github.com/amstarhd-dev/parable/blob/95e532a05c9111b8398523fd9b1099a72a682bbd/parable-starter/tools/soundforge/sf-rec015/REPRODUCE.md)

## Freeze references and recover the diagnostic WAVs

```bash
set -e -o pipefail
api=repos/amstarhd-dev/parable
r=95e532a05c9111b8398523fd9b1099a72a682bbd
pth=parable-starter/tools/soundforge/sf-rec015
mkdir -p frozen/bench frozen/generated prior out data listening packages
raw() {
  gh api -H 'Accept: application/vnd.github.raw+json' "$api/contents/$pth/$1?ref=$r"
}
for f in behavior.cpp behavior.h validate.cpp generated/identified.h \
         bench/build.py bench/fixture.cpp bench/audit.cpp bench/Makefile bench/audit.py bench/audit.ld; do
  raw "$f" >"frozen/$f"
done
raw downloads/parable-big-muff-rec015-key-v1.csv >prior/rec015-key.csv
blob() { gh api "$api/git/blobs/$1" --jq .content | base64 -d; }
blob 79d8df905903a5e834667698ba1b486a79aab140 >prior/rec015-audio.zip
blob 07b6eaf70668e52eda1605852843d64db957ef9a >prior/rec015-virtual-lab.zip
blob 55b30d691e3f07deb0d2f03fda4774d692ebb3e0 >prior/rec015-kit.zip
unzip -p prior/rec015-virtual-lab.zip '*/linear.csv' | gzip -1n >prior/linear.csv.gz
```

Use the established Guitar-TECHS `muff_input.py` and `klon_input.py`
commands for takes11 and 03. Set `D11` and `D03` to the prepared
files. The audio and metrics tools validate the exact source pins.
[AUDIO_NOTICE](AUDIO_NOTICE.md)

## Diagnosis and cost/voice ablations

```bash
compile() {
  c++ -O3 -DNDEBUG -Wall -Wextra -Werror -std=c++17 -DREC015_CORRECTION \
    -I"$S/include" -I"$S/src" -I"$S/tools" "-DRAT_FIXTURES=\"$S/tests/fixtures/rat\"" "$@"
}
ref="$S/src/parable_muff.cpp"
python "$LAB/pair_metrics.py" prior/rec015-audio.zip "$D11" prior/rec015-key.csv >out/pair-metrics.csv
python "$LAB/c13.py" prior/linear.csv.gz >out/c13-admittance.json
compile -Ifrozen -ffp-contract=off -fno-access-control "$LAB/diagnose.cpp" "$ref" -o diagnose
./diagnose "$D11" di >out/di-exchange.csv
./diagnose "$D11" probes >out/probe-exchange.csv

python "$LAB/stage.py" frozen staged
python "$LAB/fit_transport.py" >out/transport.csv
python "$LAB/rate_probe_stage.py" staged
compile -Istaged -ffp-contract=off -fno-access-control "$LAB/rate_probe.cpp" "$ref" -o rate-probe
./rate-probe >out/q1-rate-probe.csv
compile -Istaged -ffp-contract=off "$LAB/compare.cpp" staged/behavior.cpp "$ref" -o compare
./compare tones >data/fresh-coherent.csv
./compare guitar "$D11" "$D03" listening >data/guitar.csv
python "$LAB/listen.py" listening "$D11" "$D03" "$LAB/AUDIO_NOTICE.md" \
  packages/parable-big-muff-rec016-blind-v1.zip packages/parable-big-muff-rec016-key-v1.csv
```

The optional `diagnose TAKE11 raw` retains one aligned sample per
output for every intervention over pair 4. The diagnosis builds
expose original capacitor states using GCC's access-control flag.
The audio and deployed candidate do not use those observables.

## Fixed gates and independent holdouts

```bash
python "$LAB/holdout.py" frozen/validate.cpp staged/validate.cpp
compile -Istaged -ffp-contract=off staged/validate.cpp staged/behavior.cpp "$ref" -o validate-plain
compile -Istaged -mfma -ffp-contract=fast staged/validate.cpp staged/behavior.cpp "$ref" -o validate-fma
for version in plain fma; do
  for mode in tones windows alias; do
    for n in 0 1 2; do "./validate-$version" "$mode" "$n" >"out/$version-$mode-$n.csv"; done
  done
  "./validate-$version" guards 0 >"out/$version-guards.csv"
  "./validate-$version" spice "$S/tests/fixtures/muff/transient.csv" >"out/$version-spice.csv"
done
compile -Istaged -ffp-contract=off -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer \
  -no-pie staged/validate.cpp staged/behavior.cpp "$ref" -o validate-san
./validate-san guards 0 >out/san-guards.csv
python "$LAB/qualify.py" out data
```

The validator generator checks the prior source hash. Its only signal
comparison change applies the four additional frames of independently
derived transport before using the unchanged tests.

## ARM and exact linked replay

Set `ARM` to the pinned xPack ARM GCC 14.2.1-1.1 `bin` directory,
`SDK` to the pinned built libDaisy, `REC014_BUILD` to the pinned
PR118 build script, and `TRANSPORT` to its predecessor inputs.
Set `TRACE` to pinned PR108 `arm_trace.py`. These files and their
pins are the same as the REC015 reproduction recipe. Use that recipe
to build `B_ELF` and `B_SETUP`, the exact REC015 linked ELF and
prepared-object dumper. Verify that the original linked binary hashes
to `8c543a2f2119197f2a664edb9698cc29f639f01170d98dff20ce4971665db852`.
Use Unicorn 2.1.4 and pyelftools 0.33.

```bash
python "$LAB/bench_stage.py" frozen native
build() {
  python native/bench/build.py --source "$S" --sdk "$SDK" --arm "$ARM" --rec14 "$REC014_BUILD" \
    --rec13 "$TRANSPORT" --out "$1" --variant b
}
build board
build board-repeat
cmp board/build/muff_behavior_seed3.bin board-repeat/build/muff_behavior_seed3.bin
cp board/build.json data/arm-build.json
cp board/sections.txt data/arm-sections.txt
c++ -O3 -DNDEBUG -std=c++17 -DREC015_CORRECTION -Inative -I"$TRANSPORT" -I"$S/include" \
  native/bench/audit.cpp native/behavior.cpp -o setup
python native/bench/audit.py "$TRACE" board/build/muff_behavior_seed3.elf ./setup >data/revised-isa.csv
python "$LAB/profile.py" "$B_ELF" "$B_SETUP" "$ARM" "$TRACE" frozen/behavior.cpp >out/profile-B.csv
python "$LAB/profile.py" board/build/muff_behavior_seed3.elf ./setup "$ARM" "$TRACE" \
  board/behavior.cpp >out/profile-revised.csv
"$ARM/arm-none-eabi-g++" -O3 -std=gnu++17 -DREC015_CORRECTION -mcpu=cortex-m7 -mthumb \
  -mfpu=fpv5-d16 -mfloat-abi=hard -fno-fast-math -fno-finite-math-only -ffunction-sections \
  -fdata-sections -fstack-usage -Inative -I"$TRANSPORT" -I"$S/include" \
  native/bench/audit.cpp native/behavior.cpp -nostartfiles --specs=nosys.specs \
  -Wl,--gc-sections -Tnative/bench/audit.ld -o startup.elf
python "$TRANSPORT/arm_start.py" "$TRACE" startup.elf board/expected.inc >data/revised-startup.csv
python "$LAB/package.py" board/build/muff_behavior_seed3.bin data prior/rec015-kit.zip packages
```

The toolchain emits its existing newlib syscall and RWX load-segment
warnings. The official linker script is unmodified. Replay freezes
DWT memory and initializes the normal deadline so the ordinary
unprofiled synthetic callback path is exercised. It cannot produce
physical timing.

Extract the new ZIP and the four prior binaries from the pinned
PR120, PR118, PR116 and PR114 kits. Run `test_runner.py` with the
prior pinned `test_runner.py`, extracted REC016 directory, then the
four binaries in that order. Run `sha256sum -c SHA256SUMS` in the new
directory and `bash -n RUN_BIG_MUFF_REC016.command`. Physical tests
remain separate. [Bench steps](BENCH.md)
