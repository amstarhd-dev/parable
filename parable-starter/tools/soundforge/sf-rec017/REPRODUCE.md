# Reproduce SF-REC-017

Use a clean checkout of this PR and a separate scratch directory. Set
`S` to the absolute `parable-starter` directory and `LAB` to
`$S/tools/soundforge/sf-rec017`. The main base was
`767a3c402b972fc20df8aea0729adf794f4b7a38`. Host evidence uses GCC
14.2.0, Python 3.12 and x86-64. ARM uses xPack GCC 14.2.1-1.1.

## Recover exact source closures

```bash
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
api=repos/amstarhd-dev/parable
root=parable-starter/tools/soundforge
r04=6d7d8aa249cc2bd317a98eb1e068f51ab3fc1c4a
r09=abb4204ef2dfcbf789431631f62d5ba09274e6ce
r12=16ab294977063619613e2706324e21b8ddea5d02
r13=1c5c4429d4c341a04370901db082ae14b9deadb1
r14=cbca296b0d3d0f7c1c0b49dd13d89d4b7d4092b5
r15=95e532a05c9111b8398523fd9b1099a72a682bbd
r16=dee222361d33d8e126d461fb5c7c77e26f280083
mkdir -p prior/rec13 prior/rec15/{bench,generated} prior/rec16 staged
mkdir -p out data listening listening-fma packages
raw() {
  gh api -H 'Accept: application/vnd.github.raw+json' "$api/contents/$root/$1?ref=$2"
}
binary() {
  gh api "$api/contents/$root/$1?ref=$2" --jq .content | base64 -d
}
for f in behavior.cpp behavior.h validate.cpp generated/identified.h \
         bench/build.py bench/fixture.cpp bench/audit.cpp bench/Makefile bench/audit.py bench/audit.ld; do
  raw "sf-rec015/$f" "$r15" >"prior/rec15/$f"
done
for f in stage.py bench_stage.py transport.inc holdout.py; do
  raw "sf-rec016/$f" "$r16" >"prior/rec16/$f"
done
python3 prior/rec16/bench_stage.py prior/rec15 frozen
raw sf-rec009/arm_trace.py "$r09" >prior/arm_trace.py
raw sf-rec014/bench/build.py "$r14" >prior/rec014-build.py
raw sf-rec013/bench/build.py "$r13" >prior/rec13/build.py
raw sf-rec004/live.cpp "$r04" >prior/rec13/live.cpp
for f in stage.py fixture.h arm_start.py test_runner.py; do
  raw "sf-rec012/bench/$f" "$r12" >"prior/rec13/$f"
done
python3 "$LAB/stage.py" frozen staged
python3 "$LAB/holdout.py" prior/rec15/validate.cpp staged/validate.cpp
(cd "$LAB" && sha256sum -c data/plan.sha256)
```

Stage verifies the three exact generated REC016 source hashes.
Bench stage verifies its six inherited ARM files. Holdout verifies the
REC015 validator hash. Compare the original C++ and fixtures directly
against SF009 if reviewing the source provenance.

```bash
(cd "$S" && sha256sum -c "$LAB/data/reference.sha256")
```

```bash
git diff --exit-code bdecc9db45806db6befcb34fbc064671e5146788 \
  767a3c402b972fc20df8aea0729adf794f4b7a38 -- \
  parable-starter/src/parable_muff.cpp parable-starter/include/parable_muff.h \
  parable-starter/src/muff_device.h parable-starter/tests/fixtures/muff
```

## Focused host gates and auditions

```bash
wrappers=-Wl,--wrap=malloc,--wrap=calloc,--wrap=realloc,--wrap=free,--wrap=pthread_mutex_lock,--wrap=pthread_mutex_trylock,--wrap=pthread_cond_wait,--wrap=read,--wrap=write,--wrap=fopen,--wrap=fwrite
c++ -O3 -DNDEBUG -std=c++17 -I"$S/include" -I"$S/src" -I"$S/tools" -I"$S/tests" \
    "-DMUFF_FIXTURES=\"$S/tests/fixtures/muff\"" "$S/tests/test_muff.cpp" "$S/tests/activation_guard.cpp" \
    "$S/src/parable_muff.cpp" -pthread "$wrappers" -o original-muff
./original-muff >data/reference-test.txt
python3 "$S/tools/soundforge/validate_registry.py"
bash "$LAB/run_gates.sh" "$LAB" "$S" "$PWD/frozen" "$PWD/prior/rec15/validate.cpp" "$PWD/out"

compile() {
  c++ -O3 -DNDEBUG -Wall -Wextra -Werror -std=c++17 -DREC015_CORRECTION \
    -I"$S/include" -I"$S/src" -I"$S/tools" "-DRAT_FIXTURES=\"$S/tests/fixtures/rat\"" "$@"
}
ref="$S/src/parable_muff.cpp"
for tag in frozen staged; do
  compile -ffp-contract=off -I"$tag" "$LAB/freeze_probe.cpp" "$tag/behavior.cpp" -o "$tag-probe"
  "./$tag-probe" >"$tag.f32"
done
cmp frozen.f32 staged.f32
sha256sum frozen.f32 staged.f32
for kind in plain fma; do
  fp=(-ffp-contract=off)
  suffix=''
  if [[ "$kind" == fma ]]; then fp=(-mfma -ffp-contract=fast); suffix=-fma; fi
  compile -DREC017_CORRECTION "${fp[@]}" -Istaged "$LAB/compare.cpp" staged/behavior.cpp "$ref" -o "compare-$kind"
  "./compare-$kind" tones >"data/coherent$suffix.csv"
  "./compare-$kind" guitar "$D11" "$D03" "listening$suffix" >"data/guitar$suffix.csv"
done
python3 "$LAB/listen.py" listening "$D11" "$D03" "$LAB/AUDIO_NOTICE.md" \
  packages/parable-big-muff-rec017-blind-v1.zip packages/parable-big-muff-rec017-key-v1.csv

for oracle in orig approved; do
  oracle_flags=()
  if [[ "$oracle" == approved ]]; then oracle_flags=(-DREC017_APPROVED); fi
  compile -ffp-contract=off -DREC017_MODE=1 "${oracle_flags[@]}" -Istaged \
    staged/validate.cpp staged/behavior.cpp "$ref" -o ablation
  for n in 0 1 2; do ./ablation alias "$n" >"out/plain-$oracle-1-alias-$n.csv"; done
done

python3 "$LAB/probe_stage.py" staged/behavior.cpp out/node-tapped.cpp
compile -DREC017_CORRECTION -ffp-contract=off -fno-access-control -Istaged \
  "$LAB/nodes.cpp" out/node-tapped.cpp -o nodes
./nodes >data/nodes.csv
python3 "$LAB/bridge_response.py" >data/bridge.csv
```

Set `D11` and `D03` to the prepared PCM16 files listed in
[AUDIO_NOTICE](AUDIO_NOTICE.md). Run Parable's existing
`tools/muff_input.py --archive P3_music.zip --output input11` and
`tools/klon_input.py --archive P3_music.zip --output input03` against
the Guitar-TECHS CC BY 4.0 P3 music archive. The ZIP builder checks
the exact prepared SHA-256 inputs. GCC's access-control flag and
node taps are confined to the stopped host node experiment.

## Linked ARM, startup and reproducibility

Set `ARM` to the pinned ARM compiler's `bin` path and `SDK`
to the pinned libDaisy checkout and built archive. The build checks
the compiler, linker, archive and pinned SDK submodule hashes.
Use Unicorn 2.1.4 and pyelftools 0.33 for linked replay.

```bash
python3 -m pip install unicorn==2.1.4 pyelftools==0.33
arm_args=("$LAB" "$S" "$PWD/frozen" "$ARM" "$SDK" "$PWD/prior/rec014-build.py"
          "$PWD/prior/rec13" "$PWD/prior/arm_trace.py")
bash "$LAB/run_arm.sh" "${arm_args[@]}" "$PWD/arm-proof"
cp arm-proof/{arm-*.json,sections-*.txt,isa-*.csv,profile-*.csv} data/
bash "$LAB/run_startup.sh" "${arm_args[@]}" "$PWD/startup-proof"
cp startup-proof/{startup.csv,build-repeat.txt} data/
cmp startup-proof/first/build.json data/arm-3.json
# The baseline files in the measurement archive come from this frozen gate run.
python3 prior/rec16/holdout.py prior/rec15/validate.cpp frozen/validate.cpp
compile -ffp-contract=off -Ifrozen frozen/validate.cpp frozen/behavior.cpp "$ref" -o baseline-guard
./baseline-guard guards 0 >out/frozen-guards.csv
./baseline-guard tones 2 >out/frozen-tones.csv
python3 "$LAB/summarize.py" out data packages/parable-big-muff-rec017-measurements-v1.zip
```

Replay uses target instructions and an inert DWT register. It is
suitable for comparing instruction counts, static section usage and
logical memory traffic. It supplies zero physical cycle measurements.
The official BOOT_NONE linker remains in place. The cross-toolchain
reports inherited newlib syscall and audit ELF segment warnings.
The lab files use the standalone experimental API.

## Kit packaging and mock tests

```bash
binary sf-rec016/downloads/parable-big-muff-seed3-rec016-v1-5582bfe6.zip "$r16" >prior/rec016-kit.zip
binary sf-rec015/downloads/parable-big-muff-seed3-rec015-v1-f5b10145.zip "$r15" >prior/rec015-kit.zip
binary sf-rec014/downloads/parable-labrat-seed3-rec014-v1-5799c9a7.zip "$r14" >prior/rec014-kit.zip
binary sf-rec013/downloads/parable-ts808-seed3-rec013-v1-c141683d.zip "$r13" >prior/rec013-kit.zip
binary sf-rec012/downloads/parable-ts808-seed3-rec012-v1-92eb6af0.zip "$r12" >prior/rec012-kit.zip
python3 "$LAB/package.py" startup-proof/first/build/muff_behavior_seed3.bin data prior/rec016-kit.zip packages
unzip -q packages/parable-big-muff-seed3-rec017-v1-*.zip -d packages
for run in 016 015 014 013 012; do
  unzip -p "prior/rec$run-kit.zip" '*.bin' >"prior/rec$run.bin"
done
kit="$PWD/packages/Parable-Big-Muff-Seed3-REC017-v1"
(cd "$kit" && sha256sum -c SHA256SUMS && bash -n RUN_BIG_MUFF_REC017.command)
python3 "$LAB/test_runner.py" prior/rec13/test_runner.py "$kit" \
  prior/rec016.bin prior/rec015.bin prior/rec014.bin prior/rec013.bin prior/rec012.bin
(cd packages && sha256sum -c "$LAB/data/artifacts.sha256")
```

Use the [bench instructions](BENCH.md) for physical measurement.
