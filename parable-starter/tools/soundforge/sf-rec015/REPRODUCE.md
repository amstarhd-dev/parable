# Reproduce SF-REC-015

Use a clean checkout of the PR and a separate scratch directory. Set
`S` to the absolute `parable-starter` directory and `LAB` to
`$S/tools/soundforge/sf-rec015`. Evidence used x86-64 GCC 14.2.0,
Python 3.12, NumPy 2.3.5 and SciPy 1.17.0. Native emulation uses
Unicorn 2.1.4 and pyelftools 0.33. Set
`PYTHONDONTWRITEBYTECODE=1` when staging the source closures.

## Protected specimen and original baseline

The original C++ implementation, interface, device header and
`tests/fixtures/muff` are unchanged between
`bdecc9db45806db6befcb34fbc064671e5146788` and
`767a3c402b972fc20df8aea0729adf794f4b7a38`. Compare them with `git diff`
at those exact pins. The original SPICE fixtures remain independent,
versioned inputs. SF-009 documents the pinned ngspice 44.2 reproduction.
[SF-009 commands](../../../docs/SF009_REPORT.md)

```bash
set -e
mkdir -p out/lab out/qualified generated listening packages
(cd "$S" && sha256sum -c "$LAB/data/reference.sha256")
source="$S/src/parable_muff.cpp"
wrappers=-Wl,--wrap=malloc,--wrap=calloc,--wrap=realloc,--wrap=free,--wrap=pthread_mutex_lock,--wrap=pthread_mutex_trylock,--wrap=pthread_cond_wait,--wrap=read,--wrap=write,--wrap=fopen,--wrap=fwrite
c++ -O3 -DNDEBUG -std=c++17 -I"$S/include" -I"$S/src" -I"$S/tools" -I"$S/tests" \
  "-DMUFF_FIXTURES=\"$S/tests/fixtures/muff\"" "$S/tests/test_muff.cpp" \
  "$S/tests/activation_guard.cpp" "$source" -pthread "$wrappers" -o baseline
./baseline >out/baseline.txt
python "$S/tools/soundforge/validate_registry.py"
```

## Virtual laboratory and fits

```bash
compile() {
  c++ -O3 -DNDEBUG -Wall -Wextra -Werror -std=c++17 -I"$S/include" \
    -I"$S/src" -I"$S/tools" -I"$LAB" "-DRAT_FIXTURES=\"$S/tests/fixtures/rat\"" "$@"
}
set -o pipefail
compile -ffp-contract=off "$LAB/probe.cpp" "$source" -o probe
for mode in linear sweep amplitude port memory sustain fault-time fault-tone; do
  ./probe "$mode" | gzip -1n >"out/lab/$mode.csv.gz"
done
for rate in 192000 384000; do
  ./probe convergence "$rate" | gzip -1n >"out/lab/convergence-$rate.csv.gz"
done
gzip -t out/lab/*.gz
python "$LAB/archive.py" out/lab "$LAB" packages/parable-big-muff-rec015-virtual-lab-v1.zip out/lab-manifest.json
cmp "$LAB/data/lab-manifest.json" out/lab-manifest.json
python "$LAB/fit.py" out/lab generated
cmp "$LAB/generated/identified.h" generated/identified.h
python "$LAB/summarize.py" out/lab out/training-summary.json
python "$LAB/identify_rc.py" out/lab/linear.csv.gz out/rc-identification.json
python "$LAB/transport.py" >out/linear-transport.csv
compile -ffp-contract=off -fno-access-control "$LAB/diagnose.cpp" "$LAB/behavior.cpp" "$source" -o diagnose
./diagnose >out/a-local.csv
```

The private original charge state in the last diagnostic is exposed
only in the offline GCC build. The archived first pass uses the same
local stage inputs; arithmetic specialization can change only the
fine floating-point residuals.

## Holdout and blind WAVs

Prepare both DI recordings from the licensed Guitar-TECHS P3 music
archive. `python "$S/tools/muff_input.py" --archive P3_music.zip --output input11`
creates `guitar-techs-mono16.wav`. The existing `klon_input.py` with
`--output input03` creates `take03-20s-mono16.wav`. Set `TAKE11`
and `TAKE03` to those files, respectively. The archive validates their
SHA-256. [Audio notice](AUDIO_NOTICE.md)

```bash
compile -ffp-contract=off "$LAB/validate.cpp" "$LAB/behavior.cpp" "$source" -o validate-a
compile -ffp-contract=off -DREC015_CORRECTION "$LAB/validate.cpp" "$LAB/behavior.cpp" "$source" -o validate-b
compile -mfma -ffp-contract=fast -DREC015_CORRECTION "$LAB/validate.cpp" "$LAB/behavior.cpp" "$source" -o validate-fma
for variant in a b fma; do
  for mode in tones windows alias; do
    for p in 0 1 2; do "./validate-$variant" "$mode" "$p" >"out/$variant-$mode-$p.csv"; done
  done
  "./validate-$variant" guards 0 >"out/$variant-guards.csv"
  "./validate-$variant" spice "$S/tests/fixtures/muff/transient.csv" >"out/$variant-spice.csv"
done
compile -ffp-contract=off -DREC015_CORRECTION -O1 -g -fsanitize=address,undefined \
  -fno-omit-frame-pointer -no-pie "$LAB/validate.cpp" "$LAB/behavior.cpp" "$source" -o validate-san
./validate-san guards 0 >out/guards-san.csv
compile -ffp-contract=off -DREC015_CORRECTION "$LAB/audition.cpp" "$LAB/behavior.cpp" "$source" -o audition
i=0
for ref_a in 1 0 0 1 0 1; do
  take="$TAKE11"; second=0
  if [[ $i -ge 4 ]]; then take="$TAKE03"; second=1; fi
  ./audition render "$take" listening "$i" "$ref_a" "$second" >"listening/item-$i.csv"
  i=$((i+1))
done
./audition timing "$TAKE11" >out/host-timing.csv
python "$LAB/listen.py" listening "$TAKE11" "$TAKE03" "$LAB/AUDIO_NOTICE.md" \
  packages/parable-big-muff-rec015-blind-ab-v1.zip packages/parable-big-muff-rec015-key-v1.csv
python "$LAB/qualify.py" out packages/parable-big-muff-rec015-key-v1.csv out/qualified
```

The suite is focused. Whole-repository CI runs independently after
opening the PR. Sanitation/guard tests use the same behavioral
sample code as the plain host comparison. Host timing is a separate
measurement and should be run with the other render jobs stopped.

## Pinned ARM source closures and hardware kit

Use an authenticated GitHub CLI. Set `ARM` to the repository-pinned
xPack ARM GCC 14.2.1-1.1 `bin` path and `SDK` to the pinned libDaisy
checkout with `build/libdaisy.a`. The build checks the exact compiler,
archive, linker and SDK subtree pins. It uses the official BOOT_NONE
memory layout and retains the inherited clock, identity and test gates.

```bash
api=repos/amstarhd-dev/parable
root=parable-starter/tools/soundforge
r04=6d7d8aa249cc2bd317a98eb1e068f51ab3fc1c4a
r09=abb4204ef2dfcbf789431631f62d5ba09274e6ce
r12=16ab294977063619613e2706324e21b8ddea5d02
r13=1c5c4429d4c341a04370901db082ae14b9deadb1
r14=cbca296b0d3d0f7c1c0b49dd13d89d4b7d4092b5
mkdir -p prior/rec13
raw() {
  gh api -H 'Accept: application/vnd.github.raw+json' "$api/contents/$root/$1?ref=$2"
}
zip_pin() {
  gh api "$api/contents/$root/$1?ref=$2" --jq .content | base64 -d
}
raw sf-rec014/bench/build.py "$r14" >prior/rec014-build.py
raw sf-rec013/bench/build.py "$r13" >prior/rec13/build.py
raw sf-rec004/live.cpp "$r04" >prior/rec13/live.cpp
raw sf-rec009/arm_trace.py "$r09" >prior/09-arm_trace.py
for f in stage.py fixture.h arm_start.py test_runner.py; do
  raw "sf-rec012/bench/$f" "$r12" >"prior/rec13/$f"
done
zip_pin sf-rec014/downloads/parable-labrat-seed3-rec014-v1-5799c9a7.zip "$r14" >prior/rec014.zip
zip_pin sf-rec013/downloads/parable-ts808-seed3-rec013-v1-c141683d.zip "$r13" >prior/rec013.zip
zip_pin sf-rec012/downloads/parable-ts808-seed3-rec012-v1-92eb6af0.zip "$r12" >prior/pr114.zip
sha256sum -c "$LAB/data/prior.sha256"

build() {
  python "$LAB/bench/build.py" --source "$S" --sdk "$SDK" --arm "$ARM" --rec14 prior/rec014-build.py \
    --rec13 prior/rec13 --out "$1" --variant b
}
build board
build board-repeat
cmp board/build/muff_behavior_seed3.bin board-repeat/build/muff_behavior_seed3.bin
c++ -O3 -DNDEBUG -std=c++17 -DREC015_CORRECTION -I"$LAB" -Iprior/rec13 -I"$S/include" \
  "$LAB/bench/audit.cpp" "$LAB/behavior.cpp" -o setup
python "$LAB/bench/audit.py" prior/09-arm_trace.py board/build/muff_behavior_seed3.elf ./setup >out/arm-isa.csv
"$ARM/arm-none-eabi-g++" -O3 -std=gnu++17 -DREC015_CORRECTION -mcpu=cortex-m7 -mthumb -mfpu=fpv5-d16 \
  -mfloat-abi=hard -fno-fast-math -fno-finite-math-only -ffunction-sections -fdata-sections -fstack-usage \
  -I"$LAB" -Iprior/rec13 -I"$S/include" "$LAB/bench/audit.cpp" "$LAB/behavior.cpp" -nostartfiles \
  --specs=nosys.specs -Wl,--gc-sections -T"$LAB/bench/audit.ld" -o startup.elf
python prior/rec13/arm_start.py prior/09-arm_trace.py startup.elf board/expected.inc >out/arm-start.csv

python "$LAB/bench/package.py" board prior/rec014.zip out/qualified/qualification.json out/arm-isa.csv out/arm-start.csv packages
unzip -q packages/parable-big-muff-seed3-rec015-v1-f5b10145.zip -d kit
unzip -p prior/rec014.zip '*/rat_behavior_seed3.bin' >prior/rec014.bin
unzip -p prior/rec013.zip '*/ts808_behavior_seed3.bin' >prior/rec013.bin
unzip -p prior/pr114.zip '*/ts808_seed3.bin' >prior/pr114.bin
k=kit/Parable-Big-Muff-Seed3-REC015-v1
python "$LAB/bench/test.py" prior/rec13/test_runner.py "$k" prior/rec014.bin prior/rec013.bin prior/pr114.bin
(cd "$k" && sha256sum -c SHA256SUMS)
bash -n "$k/RUN_BIG_MUFF.command"
```

The final cross-link contains the normal pinned toolchain newlib
syscall and RWX load-segment warnings. The SDK linker is unmodified.
The emulation measures actual instructions in the linked sample
function. The physical benchmark remains the required cycle evidence.
