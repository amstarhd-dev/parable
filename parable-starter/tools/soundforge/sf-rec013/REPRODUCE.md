# Reproduce SF-REC-013

Use a clean checkout of this PR. Commands below are from a separate scratch
directory. Set `S` to the absolute path of `parable-starter`, and `LAB` to
`$S/tools/soundforge/sf-rec013`. Use GCC 14.2.0 on x86-64 for the exact host
path, Python with NumPy 2.3.5 and SciPy 1.17.0, ngspice 44.2, and the pinned
xPack ARM GCC 14.2.1 and libDaisy toolchain from the repository. The ARM build
script checks the actual compiler, linker, SDK, submodules and built archive.
For the physical kit, read [the bench instructions](bench/BENCH.md).

## Pinned inputs

```bash
set -e
api=repos/amstarhd-dev/parable
p=parable-starter/tools/soundforge
pr114=16ab294977063619613e2706324e21b8ddea5d02
mkdir -p prior/bench out/verified listening generated packages
raw() {
  gh api -H 'Accept: application/vnd.github.raw+json' "$api/contents/$1?ref=$2"
}
raw parable-starter/tools/resources/ts808_probe/reduced.h 2d4a94154f5051e479f70bdafc017a427d93a830 >prior/reduced.h
raw "$p/sf-rec004/live.cpp" 6d7d8aa249cc2bd317a98eb1e068f51ab3fc1c4a >prior/live.cpp
raw "$p/sf-rec009/arm_trace.py" abb4204ef2dfcbf789431631f62d5ba09274e6ce >prior/arm_trace.py
for file in stage.py fixture.h arm_start.py test_runner.py; do
  raw "$p/sf-rec012/bench/$file" "$pr114" >"prior/bench/$file"
done
gh api "$api/contents/$p/sf-rec012/downloads/parable-ts808-seed3-rec012-v1-92eb6af0.zip?ref=$pr114" --jq .content | base64 -d >prior/pr114.zip
sha256sum -c "$LAB/data/prior.sha256"
(
  cd "$S"
  sha256sum -c "$LAB/data/reference.sha256"
)
```

The trained code uses the SHA-pinned archived sources above through the
public C++ declarations and unchanged lab utilities. Verify reference
identity to PR #52 with `git diff` between
`dd81c923127b32027bc5420299adc63a36a5dc2a` and
`767a3c402b972fc20df8aea0729adf794f4b7a38` over the source, public header,
device header and `parable-starter/tests/fixtures/ts808`.

For auditions, prepare the licensed Guitar-TECHS P3 music archive
with `python "$S/tools/klon_input.py" --archive P3_music.zip --output input`.
Set `DI` to the prepared `take03-20s-mono16.wav`. See [the source notice](AUDIO_NOTICE.md).

## Characterization and independent host replay

```bash
compile() {
  c++ -O3 -DNDEBUG -std=c++17 -Wall -Wextra -Werror \
    -I"$S/include" -I"$S/src" -I"$S/tools" -I"$LAB" -Iprior \
    "-DRAT_FIXTURES=\"$S/tests/fixtures/rat\"" "$@"
}
native="$S/src/parable_ts808.cpp"
compile -ffp-contract=off "$LAB/probe.cpp" "$native" -o probe
for kind in linear amplitude sweep port memory; do ./probe "$kind" >"out/$kind.csv"; done
python "$LAB/fit.py" out/linear.csv out/port.csv generated
python "$LAB/characterize.py" out out
diff -u "$LAB/generated/identified.h" generated/identified.h

compile -ffp-contract=off -DREC013_SECOND "$LAB/screen.cpp" "$LAB/behavior.cpp" "$native" -o screen
compile -mfma -ffp-contract=fast -DREC013_SECOND "$LAB/screen.cpp" "$LAB/behavior.cpp" "$native" -o screen-fma
for variant in a b fma; do
  exe=screen
  model=$variant
  if [ "$variant" = fma ]; then exe=screen-fma; model=b; fi
  for kind in tones alias attack recovery; do
    for part in 0 1 2; do
      "./$exe" "$model" "$kind" "$part" >"out/$variant-$kind-$part.csv"
    done
  done
  "./$exe" "$model" hard 0 >"out/$variant-hard.csv"
done
for model in aa1 aa2; do
  for kind in tones alias attack; do ./screen "$model" "$kind" 1 >"out/$model-$kind.csv"; done
done

compile -ffp-contract=off "$LAB/evaluation.cpp" "$LAB/behavior.cpp" "$native" -o evaluation
compile -ffp-contract=off -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer -no-pie \
  "$LAB/evaluation.cpp" "$LAB/behavior.cpp" "$native" -o evaluation-san
./evaluation guards >out/guards.csv
./evaluation-san guards >out/guards-san.csv
./evaluation timing "$DI" >out/host-timing.csv
./evaluation spice >out/hard-spice-digital.csv
python "$LAB/spice.py" "$S" out/hard-spice-digital.csv spice out/hard-spice.csv

index=0
for ref_a in 0 1 0 0 1 1; do
  ./evaluation audition "$DI" listening "$index" "$ref_a" >"listening/item-$index.csv"
  index=$((index+1))
done
python "$LAB/artifacts.py" listening "$DI" "$LAB/AUDIO_NOTICE.md" out generated packages
python "$LAB/qualify.py" out listening out/verified
```

A/B identity is explicit in the
replay and is kept out of the listening archive. The offline timing report
is a host kernel comparison. Repeated medians vary with processor load.
The focused SF-010 reference run used the existing test code with its main
limited to `devices(); controls();` and linked the usual activation-guard
wrappers. It passed 917 assertions. The issue calls for focused tests, so the
unrelated full DSP suite was outside this replay.

## ARM proof and bench kit

Set `ARM` to the pinned compiler's `bin` directory and `SDK` to the pinned
libDaisy checkout with `build/libdaisy.a` built. Use Unicorn 2.1.4 and
pyelftools 0.33 for instruction emulation.

```bash
board() {
  python "$LAB/bench/build.py" --source "$S" --sdk "$SDK" --arm "$ARM" \
    --transport prior/live.cpp --prior prior/bench --out "$1"
}
board board
board board-repeat
cmp board/build/ts808_behavior_seed3.bin board-repeat/build/ts808_behavior_seed3.bin

c++ -O3 -DNDEBUG -std=c++17 -I"$LAB" -Iprior/bench -I"$S/include" \
  "$LAB/bench/audit.cpp" "$LAB/behavior.cpp" -o setup
python "$LAB/bench/audit.py" prior/arm_trace.py board/build/ts808_behavior_seed3.elf ./setup >out/arm-isa.csv
"$ARM/arm-none-eabi-g++" -O3 -std=gnu++17 -mcpu=cortex-m7 -mthumb -mfpu=fpv5-d16 \
  -mfloat-abi=hard -fno-fast-math -fno-finite-math-only -ffunction-sections \
  -fdata-sections -fstack-usage -I"$LAB" -Iprior/bench -I"$S/include" \
  "$LAB/bench/audit.cpp" "$LAB/behavior.cpp" -nostartfiles --specs=nosys.specs \
  -Wl,--gc-sections -T"$LAB/bench/audit.ld" -o start.elf
python prior/bench/arm_start.py prior/arm_trace.py start.elf board/expected.inc >out/arm-start.csv
python "$LAB/bench/package.py" board prior/pr114.zip out/verified/qualification.json out/arm-isa.csv \
  packages/parable-ts808-seed3-rec013-v1-c141683d.zip
unzip -q packages/parable-ts808-seed3-rec013-v1-c141683d.zip -d kit
unzip -p prior/pr114.zip '*/ts808_seed3.bin' >prior/pr114.bin
k=kit/Parable-TS808-Seed3-REC013-v1
python "$LAB/bench/test.py" prior/bench/test_runner.py "$k" prior/pr114.bin
(cd "$k" && sha256sum -c SHA256SUMS)
```

The BOOT_NONE ELF disassembly has two calls from the candidate's
`process(float)` to its inner step. That step's regular path uses
`vsqrt.f32`, two `vdiv.f32` (one conditional), and FP32 multiply-adds.
`process(float)` has FP32 multiply-adds for the FIR and two `memset` sites
for clearing state on the nonfinite recovery path. The inner routine calls
no library. GCC reports own-frame stack costs of 32 bytes for processing,
24 for one active inner step, 72 for stopped preparation and 64 for the
transport audio callback. These exclude SDK/interrupt callers and library
math during stopped preparation. The official 128 KiB DTCM address range
is a link-time reservation, with no measured high-water mark.

The firmware has three stopped-prepared Drive presets. The kit validates
its own flash hash and readback against the pinned manifest and uses the
exact previous PR #114 TS808 image as the prior application allowlist.
For firmware image linkage alone, the toolchain emitted its ordinary
newlib unsupported syscall and RWX ELF-segment warnings. No production
linker script changes were made. Hardware startup, USB and live audio
remain bench evidence to collect.
