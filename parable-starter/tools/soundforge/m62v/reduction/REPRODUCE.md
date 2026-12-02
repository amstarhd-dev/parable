# Reproduce the M62V reduction

Use a fresh work directory. Set `LAB` to this directory, `NGSPICE` to the
absolute ngspice executable path, and `ARCHIVE` to the verified
Guitar-TECHS `P3_music.zip`. The frozen parent is PR #127 at
`e9dd731480a16b9776d5acb89b45b48296bf0d4d`. The reduction builds
beside that specimen.

The recorded environment used Python 3.12, NumPy 2.3.5, SciPy 1.17.0,
ngspice 44.2 and GCC 14.2.0. The ARM link used Debian Arm GNU Toolchain
14.2.1 for Cortex-M7 Thumb/VFP. To repeat ISA replay, install Unicorn
2.1.4 and pyelftools 0.33 and set `ARM_PREFIX` if the cross-compiler
is outside PATH.

```bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
M62V_INTEGRATION=bdf2 bash "$LAB/../build.sh" full384 384000 \
  -DM62V_FORWARD_LIMIT -DM62V_MAX_ITERATIONS=24
bash "$LAB/build.sh" result
python3 "$LAB/probe.py" "$NGSPICE" full384/host probes
python3 "$LAB/fit_detector.py" "$NGSPICE" detector-fit.json
python3 "$LAB/validate.py" result full384/host "$NGSPICE" measurements

c++ -O3 -Wall -Wextra -Werror -std=c++17 -Iresult \
  "$LAB/aux-host.cpp" -o result/aux-host
python3 "$LAB/aux_compare.py" result/aux-host probes/aux-isolated.csv aux-comparison.csv

python3 "$LAB/profile.py" result measurements/profile.csv
python3 "$LAB/guard.py" result > guards.json
mkdir -p sanitized
for f in 1 2 4; do
  c++ -O1 -g -std=c++17 -fno-math-errno -ffp-contract=off \
    -fno-pie -no-pie -fsanitize=address,undefined -fno-omit-frame-pointer \
    -DM62V_FACTOR="$f" -Iresult "$LAB/host.cpp" -o "sanitized/host$f"
done
python3 "$LAB/guard.py" sanitized > sanitizer-guards.json

python3 "$LAB/../../klon_input.py" --archive "$ARCHIVE" --output di03
python3 "$LAB/../../muff_input.py" --archive "$ARCHIVE" --output di11
python3 "$LAB/listen.py" result full384/host di03/take03-20s-mono16.wav \
  di11/guitar-techs-mono16.wav audition guitar.json \
  --ngspice "$NGSPICE" --spice-receipt guitar-spice.csv
python3 "$LAB/summary.py" measurements > summary.json
python3 "$LAB/plot.py" measurements/transients.csv trajectory.png
(cd "$LAB" && sha256sum -c SHA256SUMS)
```

The host executable accepts little-endian Float64 source volts at 48 kHz
on standard input and emits 11 Float64 columns. These are MIC, AUX,
detector capacitor, Q4 collector deviation, Q8 collector deviation,
Q3 collector deviation, Q9 gate, Distance-stage voltage, estimated Q5
collector-drive and emitter-drive deviations, and rectifier pump in µA.
The last-tick diagnostics carry input oversampler delay; MIC and AUX
carry the full conversion delay. Only known transport is compensated.
Current law and table generation solve small DC problems offline.

The `spice_archive` sweep entries use the archived SPICE H1 amplitude
and phase and H2–H16 amplitudes. The full native reference and fresh
ngspice holds contribute complex harmonics and waveform residuals.
Only harmonic lines below 24 kHz enter direct digital comparison.
Nonharmonic spectra include state modulation in addition to folding.
The replay link counts complete 48-frame blocks in both output channels,
including all up/downsampling and state updates. It does not include
libDaisy audio I/O or provide M7 elapsed cycles.
