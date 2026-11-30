# Reproduce SF-REC-014

Use a clean checkout of this PR and a separate scratch directory. Set `S`
to the absolute `parable-starter` path and `LAB` to
`$S/tools/soundforge/sf-rec014`. The receipts use x86-64 GCC 14.2.0, Python
3.12 with NumPy 2.3.5/SciPy 1.17.0, matplotlib 3.10.8 for the figure, and
the xPack ARM GCC 14.2.1-1.1/pinned libDaisy pairing in [arm-build.json](data/arm-build.json).
Use `PYTHONDONTWRITEBYTECODE=1` to keep Python caches out of the scratch closure.
Start in the scratch directory with Python, GCC, Bash and an authenticated
GitHub CLI.

## Frozen source and earlier bench pins

```bash
set -e
api=repos/amstarhd-dev/parable
root=parable-starter/tools/soundforge
rec04=6d7d8aa249cc2bd317a98eb1e068f51ab3fc1c4a
rec09=abb4204ef2dfcbf789431631f62d5ba09274e6ce
rec10=406d9259cdda4be85b3b12b47f8945bcc5b48c76
rec12=16ab294977063619613e2706324e21b8ddea5d02
rec13=1c5c4429d4c341a04370901db082ae14b9deadb1
mkdir -p prior/rec09 prior/rec10 prior/rec13 out out/qualified listening packages generated
raw() {
  gh api -H 'Accept: application/vnd.github.raw+json' "$api/contents/$root/$1?ref=$2"
}
for f in stage.py recovered.h recovered.inc Makefile; do raw "sf-rec009/$f" "$rec09" >"prior/rec09/$f"; done
for f in stage.py tuned.inc; do raw "sf-rec010/$f" "$rec10" >"prior/rec10/$f"; done
raw sf-rec009/arm_trace.py "$rec09" >prior/09-arm_trace.py
raw sf-rec004/live.cpp "$rec04" >prior/rec13/live.cpp
cp prior/rec13/live.cpp prior/rec09/live.cpp
raw sf-rec013/bench/build.py "$rec13" >prior/rec13/build.py
for f in stage.py fixture.h arm_start.py test_runner.py; do
  raw "sf-rec012/bench/$f" "$rec12" >"prior/rec13/$f"
done
gh api "$api/contents/$root/sf-rec013/downloads/parable-ts808-seed3-rec013-v1-c141683d.zip?ref=$rec13" --jq .content | base64 -d >prior/rec13/kit.zip
gh api "$api/contents/$root/sf-rec012/downloads/parable-ts808-seed3-rec012-v1-92eb6af0.zip?ref=$rec12" --jq .content | base64 -d >prior/rec13/pr114.zip
sha256sum -c "$LAB/data/prior.sha256"
(cd "$S" && sha256sum -c "$LAB/data/reference.sha256")
python prior/rec09/stage.py "$S" oracle09
cp prior/rec09/{Makefile,live.cpp} oracle09
python prior/rec10/stage.py oracle09 oracle
```

The older staging scripts generate the exact recovered host DSP closure
from unchanged main. The generated alternative remains inside scratch.
Use `git diff` between the original `0a8e5a598fb34682771a0e645fdc7b225a7b8c90`
and main `767a3c402b972fc20df8aea0729adf794f4b7a38` for equality of
the three pinned LabRAT DSP files, original tests, `tests/fixtures/rat`,
`tools/rat_measure.h` and `third_party/labrat`, under `parable-starter`.
For guitar, run `python "$S/tools/klon_input.py" --archive P3_music.zip --output input`,
and set `DI` to the resulting `take03-20s-mono16.wav`. Its checksum is in
[AUDIO_NOTICE.md](AUDIO_NOTICE.md).

## Baseline, characterization and fitting

```bash
fixtures="-DRAT_FIXTURES=\"$S/tests/fixtures/rat\""
native="$S/src/parable_rat.cpp"
c++ -O3 -DNDEBUG -std=c++17 -I"$S/include" -I"$S/src" -I"$S/tools" -I"$S/tests" \
  "$fixtures" "$S/tests/test_rat.cpp" "$native" -o reference-test
./reference-test >out/baseline.txt
python "$S/tools/soundforge/validate_registry.py"
c++ -O3 -DNDEBUG -std=c++17 -Wall -Wextra -Werror -ffp-contract=off -fno-access-control \
  -I"$S/include" -I"$S/src" "$LAB/probe.cpp" "$native" -o probe
for mode in linear sweep amplitude fault port memory intervention; do ./probe "$mode" >"out/$mode.csv"; done
for fs in 192000 384000 768000; do ./probe convergence "$fs" >"out/convergence-$fs.csv"; done
python "$LAB/archive.py" out "$LAB" packages/parable-labrat-rec014-virtual-lab-v1.zip
python "$LAB/fit.py" out generated
diff -u "$LAB/generated/identified.h" generated/identified.h
python "$LAB/summarize.py" out out/training-summary.json
python "$LAB/transport.py" >out/linear-transport.csv
```

The GCC access-control switch exposes original private states in the
offline probe without changing the reference code or stamps. It is
absent from the callback and playback builds. The full original CTest
suite was outside the focused experiment. Its existing reduced ngspice
fixtures were replayed by the baseline binary as above. The frozen
linear FIR convolution puts the transport peak at 48 samples for each
path, with roughly −.00187 dB at 16 kHz and −12.041 dB at 19.2 kHz.
[Transport rows](data/linear-transport.csv)

## Independent qualification and auditions

```bash
compile() {
  c++ -O3 -DNDEBUG -Wall -Wextra -Werror -std=c++17 -Ioracle -I"$LAB" -I"$S/tools" \
    "$fixtures" -DRAT_RECOVERY_PAIR -DRAT_REC010_ORDERED -DRAT_REC010_MIXED "$@"
}
compile -ffp-contract=off "$LAB/validate.cpp" "$LAB/behavior.cpp" oracle/parable_rat.cpp -o validate-a
compile -ffp-contract=off -DREC014_CORRECTION "$LAB/validate.cpp" "$LAB/behavior.cpp" oracle/parable_rat.cpp -o validate-b
compile -mfma -ffp-contract=fast -DREC014_CORRECTION "$LAB/validate.cpp" "$LAB/behavior.cpp" oracle/parable_rat.cpp -o validate-fma
for v in a b fma; do
  for mode in tones alias transients; do
    for p in 0 1 2; do "./validate-$v" "$mode" "$p" >"out/$v-$mode-$p.csv"; done
  done
  "./validate-$v" guards 0 >"out/$v-guards.csv"
done
compile -ffp-contract=off -DREC014_CORRECTION -O1 -g -fsanitize=address,undefined \
  -fno-omit-frame-pointer -no-pie "$LAB/validate.cpp" "$LAB/behavior.cpp" oracle/parable_rat.cpp -o validate-san
./validate-san guards 0 >out/guards-san.csv

compile -ffp-contract=off -DREC014_CORRECTION "$LAB/audition.cpp" "$LAB/behavior.cpp" oracle/parable_rat.cpp -o audition
p=0
for ref_a in 0 1 1 0 1 0; do
  ./audition render "$DI" listening "$p" "$ref_a" >"listening/item-$p.csv"
  p=$((p+1))
done
./audition timing "$DI" >out/host-timing.csv
python "$LAB/listen.py" listening "$DI" "$LAB/AUDIO_NOTICE.md" packages
python "$LAB/qualify.py" out packages/parable-labrat-rec014-key-v1.csv out/qualified
python "$LAB/plot.py" packages/parable-labrat-rec014-virtual-lab-v1.zip generated/fit.json \
  out/qualified out/characterization.png
```

The package stores the reference identities in a separate key. For the
PCM16 receipt, subtract the two raw tracks per pair after converting
signed samples to FS by division by 32768. Report the maximum absolute
difference, count of unequal samples and `10 log10(sum(error²) /
sum(reference²))`. Timings depend on host CPU load. The final median was
measured with the other validation processes finished.

## ARM and Mac verification

Set `ARM` to the pinned compiler's `bin` directory and `SDK` to its
official pinned libDaisy checkout, with `build/libdaisy.a` produced by
the repository recipe. The build verifies those files and dependency
revisions. ARM emulation uses Unicorn 2.1.4 and pyelftools 0.33.

```bash
board() {
  python "$LAB/bench/build.py" --source "$S" --sdk "$SDK" --arm "$ARM" --prior prior/rec13 --out "$1"
}
board board
board board-repeat
cmp board/build/rat_behavior_seed3.bin board-repeat/build/rat_behavior_seed3.bin
c++ -O3 -DNDEBUG -std=c++17 -DREC014_CORRECTION -I"$LAB" -Iprior/rec13 -I"$S/include" \
  "$LAB/bench/audit.cpp" "$LAB/behavior.cpp" -o setup
python "$LAB/bench/audit.py" prior/09-arm_trace.py board/build/rat_behavior_seed3.elf ./setup >out/arm-isa.csv
"$ARM/arm-none-eabi-objdump" -Cd board/build/rat_behavior_seed3.elf >out/arm-disassembly.txt
"$ARM/arm-none-eabi-g++" -O3 -std=gnu++17 -DREC014_CORRECTION -mcpu=cortex-m7 -mthumb -mfpu=fpv5-d16 \
  -mfloat-abi=hard -fno-fast-math -fno-finite-math-only -ffunction-sections -fdata-sections -fstack-usage \
  -I"$LAB" -Iprior/rec13 -I"$S/include" "$LAB/bench/audit.cpp" "$LAB/behavior.cpp" -nostartfiles \
  --specs=nosys.specs -Wl,--gc-sections -T"$LAB/bench/audit.ld" -o startup.elf
python prior/rec13/arm_start.py prior/09-arm_trace.py startup.elf board/expected.inc >out/arm-start.csv
python "$LAB/bench/package.py" board prior/rec13/kit.zip prior/rec13/pr114.zip \
  out/qualified/qualification.json out/arm-isa.csv out/arm-start.csv packages
unzip -oq packages/parable-labrat-seed3-rec014-v1-5799c9a7.zip -d kit
unzip -p prior/rec13/kit.zip '*/ts808_behavior_seed3.bin' >prior/rec13/previous.bin
unzip -p prior/rec13/pr114.zip '*/ts808_seed3.bin' >prior/rec13/older.bin
k=kit/Parable-LabRAT-Seed3-REC014-v1
python "$LAB/bench/test.py" prior/rec13/test_runner.py "$k" prior/rec13/previous.bin prior/rec13/older.bin
(cd "$k" && sha256sum -c SHA256SUMS)
bash -n "$k/RUN_LABRAT.command"
```

The disassembly summary reports static opcodes and direct calls in the
runtime functions. The emulator counts actual executed ISA instructions
in the model only. The next test uses the benchmark's DWT callback
counter, including normal transport work inside the callback. The
linker emitted its existing newlib syscall and RWX load-segment warnings.
Its official memory layout stays fixed.
