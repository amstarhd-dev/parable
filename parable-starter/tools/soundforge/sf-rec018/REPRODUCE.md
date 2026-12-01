# Reproduce SF-REC-018

Use a clean checkout and an empty work directory. Set `S` to the
absolute `parable-starter` path and `LAB` to
`$S/tools/soundforge/sf-rec018`. Main was
`767a3c402b972fc20df8aea0729adf794f4b7a38`. The frozen header
comes from `787bedd4ab190f8ffa9d5ecfd15ca7743742d600`.
GCC 14.2.0, Python 3.12, NumPy 2.3.5 and a Linux x86-64 host
produced the host receipts. The prototype uses no fast-math flags.

## Original evidence and startup failure

```bash
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
api=repos/amstarhd-dev/parable
old=787bedd4ab190f8ffa9d5ecfd15ca7743742d600
prev=28c1fd6ef7504ab9ac41feca677cab3dd496c55d
mkdir -p old staged data out packages
raw() {
  gh api -H 'Accept: application/vnd.github.raw+json' "$api/contents/$1?ref=$2"
}
for f in capricorn_loc.h host.cpp evaluate.py probe.cpp Makefile build_probe.py; do
  raw "parable-starter/tools/resources/caploc/$f" "$old" >"old/$f"
done
cmp old/capricorn_loc.h "$LAB/frozen/capricorn_loc.h"
(cd "$LAB" && sha256sum -c data/plan.sha256)
c++ -O3 -DNDEBUG -ffp-contract=off -std=c++17 -Wall -Wextra -Werror \
    old/host.cpp -o baseline
python3 - <<'PY'
import math,struct,subprocess
x=struct.pack('<6f',0,.1,-.5,1,-1,.05)
for fault in ('0','1'):
    for register in ('nan','inf','-inf','.42','1'):
        y=struct.unpack('<6f',subprocess.check_output(['./baseline',register,fault],input=x))
        assert all(map(math.isnan,y)) if register=='nan' else all(map(math.isfinite,y))
        print(register,fault,y)
PY
```

The recovered PR87 archive is artifact `14738966098`, run
`44983134729`. Use the Actions download or the GitHub connector
to obtain that exact artifact ZIP. The connector recovered the
ZIP when the direct redirected download was blocked. Save the ZIP
as `old/pr87.zip` for the historical verification and mock
allowlist test. Its hash and the app fingerprints are in
[the recovered receipt](data/pr87-provenance.json).

## Host guards, characterization and blind audio

```bash
python3 "$LAB/stage.py" staged/capricorn_loc.h
flags=(-std=c++17 -Wall -Wextra -Werror -DNDEBUG -Istaged)
c++ "${flags[@]}" -O3 -ffp-contract=off -fPIC -shared -fno-access-control \
    "$LAB/lab.cpp" -o "$PWD/lab.so"
for build in plain fma sanitizer; do
  case "$build" in
    plain) opt=(-O3 -ffp-contract=off);;
    fma) opt=(-O3 -mfma -ffp-contract=fast);;
    sanitizer) opt=(-O1 -g -ffp-contract=off -fsanitize=address,undefined -fno-omit-frame-pointer -no-pie);;
  esac
  c++ "${flags[@]}" "${opt[@]}" "$LAB/guards.cpp" -o guards
  ./guards >"data/guards-$build.txt"
done
OPENBLAS_NUM_THREADS=1 python3 "$LAB/characterize.py" "$PWD/lab.so" out
python3 "$LAB/audition.py" "$PWD/lab.so" "$D11" "$D03" \
    packages/parable-capricorn-loc-rec018-blind-v1.zip \
    packages/parable-capricorn-loc-rec018-key-v1.csv data/guitar.csv
python3 "$LAB/qualify.py" out data packages/parable-capricorn-loc-rec018-measurements-v1.zip
```

Set `D11` and `D03` to the prepared files listed in
[AUDIO_NOTICE](AUDIO_NOTICE.md). Use the repository's
`tools/muff_input.py --archive P3_music.zip --output input11`
and `tools/klon_input.py --archive P3_music.zip --output input03`
on the credited Guitar-TECHS CC BY 4.0 archive. The renderer
verifies both exact prepared hashes and every selected waveform
against the frozen reference. The GCC access-control flag is
used only by the host trace driver.

## Attribute the inherited aliasing

With the host library built above, run from the same work directory.
GCC 14.2.0 and NumPy 2.3.5 reproduced the original alias CSV byte for byte.
The attribution script checks the Float64 reconstruction of the original
2× path against the native waveform and requires the existing high-rate
diagnostic to converge on all 126 cases. The attribution CSV includes a
row per diagnostic variant and case.

```bash
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python3 "$LAB/characterize.py" "$PWD/lab.so" alias-baseline --part alias
unzip -p "$LAB/downloads/parable-capricorn-loc-rec018-measurements-v1.zip" '*/alias.csv' \
    | cmp - alias-baseline/alias.csv
python3 "$LAB/alias_attribution.py" "$PWD/lab.so" alias-attribution
cmp "$LAB/data/alias-attribution.csv" alias-attribution/alias-attribution.csv
```

## Linked ARM and kit tests

Set `ARM` to the xPack ARM GCC 14.2.1-1.1 `bin` path and
`SDK` to the pinned libDaisy checkout with its built
`build/libdaisy.a`. The builder checks the SDK, archive, linker,
compiler and dependencies against their exact pins.

```bash
python3 -m pip install unicorn==2.1.4 pyelftools==0.33
raw parable-starter/tools/soundforge/sf-rec009/arm_trace.py \
    abb4204ef2dfcbf789431631f62d5ba09274e6ce >old/arm_trace.py
for dest in board board-repeat; do
  python3 "$LAB/bench/build.py" --source "$S" --sdk "$SDK" --arm "$ARM" --out "$dest"
done
name=capricorn_loc_rec018
cmp "board/build/$name.bin" "board-repeat/build/$name.bin"
elf="board/build/$name.elf"
cp board/{build.json,sections.txt} data/
python3 "$LAB/bench/audit.py" old/arm_trace.py "$elf" startup board/expected.inc >data/startup.csv
python3 "$LAB/bench/audit.py" old/arm_trace.py "$elf" safety >data/arm-safety.csv
python3 "$LAB/bench/audit.py" old/arm_trace.py "$elf" isa >data/isa.csv

p=parable-starter/tools/soundforge/sf-rec017/downloads/parable-big-muff-seed3-rec017-v1-f44a28c4.zip
gh api "$api/contents/$p?ref=$prev" --jq .content | base64 -d >old/rec017-kit.zip
python3 "$LAB/bench/package.py" "board/build/$name.bin" data old/rec017-kit.zip packages
unzip -q packages/parable-capricorn-loc-seed3-rec018-v1-*.zip -d packages
kit="$PWD/packages/Parable-Capricorn-Level-Loc-REC018-v1"
unzip -p old/rec017-kit.zip '*/muff_behavior_seed3.bin' >old/rec017.bin
unzip -p old/pr87.zip capricorn_loc.bin >old/pr87.bin
(cd "$kit" && bash -n RUN_CAPRICORN_REC018.command && sha256sum -c SHA256SUMS)
python3 "$LAB/bench/test_runner.py" "$kit" old/rec017.bin old/pr87.bin
(cd packages && sha256sum -c "$LAB/data/artifacts.sha256")
```

The ARM replay uses an interpreter with an inert or scripted
DWT counter. Use the [bench guide](BENCH.md) for physical timing
and listening after the current Muff audition.
