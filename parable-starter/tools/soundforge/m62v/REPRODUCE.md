# Reproduce the M62V experiment

Use a scratch directory and let `LAB` point at this directory in a clean
checkout. The archived runs used ngspice 44.2, Python 3.12, NumPy 2.3.5,
SciPy 1.17.0, host GCC 14.2.0 and Debian Arm GNU Toolchain 14.2.1.
ISA replay also uses Unicorn 2.1.4 and pyelftools 0.33. The compiler
targets Cortex-M7 with the hardware FPv5 instruction set. The replay
ELF contains the processing block in a diagnostic linker layout.

```bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
# Set NGSPICE to the absolute ngspice executable path.
# Optionally set ARM_PREFIX to the path prefix ending in arm-none-eabi-.
bash "$LAB/build.sh" full96 96000
bash "$LAB/build.sh" full192 192000
options=(-DM62V_PREDICT -DM62V_REUSE_FACTORS)
bash "$LAB/build.sh" reuse48 48000 "${options[@]}"
bash "$LAB/build.sh" reuse96 96000 "${options[@]}"
bash "$LAB/build.sh" float96 96000 "${options[@]}" -DM62V_FLOAT
for rate in 192000 384000; do
    M62V_INTEGRATION=bdf2 bash "$LAB/build.sh" "bdf$rate" "$rate" \
        -DM62V_FORWARD_LIMIT -DM62V_MAX_ITERATIONS=24
done

python3 "$LAB/characterize.py" "$NGSPICE" spice --jobs 4 --diagnostics
python3 "$LAB/compare.py" full192/host 192000 spice/spice-sweep.csv comparison192
python3 "$LAB/compare.py" reuse96/host 96000 spice/spice-sweep.csv comparison96 \
    --high-host bdf384000/host --high-rate 384000
python3 "$LAB/compare.py" reuse48/host 48000 spice/spice-sweep.csv comparison48 \
    --high-host bdf384000/host --high-rate 384000
python3 "$LAB/compare.py" bdf192000/host 192000 spice/spice-sweep.csv bdf-comparison192
python3 "$LAB/compare.py" bdf384000/host 384000 spice/spice-sweep.csv bdf-comparison384
python3 "$LAB/convergence.py" "$NGSPICE" reuse96/host full192/host > convergence.csv
python3 "$LAB/replay.py" full96/replay.elf 96000 full-fp64 > arm-full96.csv
python3 "$LAB/replay.py" reuse96/replay.elf 96000 reuse-fp64 > arm-reuse96.csv
python3 "$LAB/replay.py" reuse48/replay.elf 48000 reuse-fp64 > arm-reuse48.csv
python3 "$LAB/replay.py" float96/replay.elf 96000 reuse-fp32 > arm-float96.csv

python3 "$LAB/guards.py" full192/host 192000
python3 "$LAB/guards.py" bdf384000/host 384000 > guards-bdf384.json || test -s guards-bdf384.json
python3 "$LAB/guards.py" reuse96/host 96000 > guards-reuse96.json || test -s guards-reuse96.json
c++ -std=c++17 -O1 -g -fno-math-errno -fno-pie -no-pie \
    -fsanitize=address,undefined -fno-omit-frame-pointer -Ireuse96 \
    "${options[@]}" "$LAB/host.cpp" -o host-sanitize
python3 "$LAB/guards.py" ./host-sanitize 96000 > guards-sanitize96.json || test -s guards-sanitize96.json
c++ -std=c++17 -O1 -g -fno-math-errno -fno-pie -no-pie \
    -fsanitize=address,undefined -fno-omit-frame-pointer -Ibdf384000 \
    -DM62V_FORWARD_LIMIT -DM62V_MAX_ITERATIONS=24 "$LAB/host.cpp" -o host-sanitize384
python3 "$LAB/guards.py" ./host-sanitize384 384000

# Set ARCHIVE to P3_music.zip downloaded from the source in AUDIO_NOTICE.md.
python3 "$LAB/../../klon_input.py" --archive "$ARCHIVE" --output prepared
python3 "$LAB/audition.py" bdf384000/host prepared/take03-20s-mono16.wav m62v-aux-audition.zip
python3 "$LAB/summarize.py" "$LAB/data"
python3 "$LAB/plot_sweep.py" spice/spice-sweep.csv frequency-sweep.png
(cd "$LAB" && sha256sum -c data/SHA256SUMS)
```

The SPICE sweep may take several minutes. Its input is the open-circuit
generator voltage ahead of the 150 Ω source resistor. Time-domain
harmonic analysis starts at the first full input period at or after
1.1 seconds. The native comparison uses the same window and restricts
both spectra to harmonics below 24 kHz. Harmonics above that cutoff
appear only in the analog SPICE CSV. The alias diagnostic reports
nonharmonic RMS in the first 24 kHz of the native and high-rate renders
and the complex residual between them. It includes any slow state
modulation or integration residual still present in the finite window.
The analytic tone sources already exist at the internal sample rates.

The native wrapper accepts little-endian Float64 source volts on stdin.
It returns interleaved Float64 MIC, AUX, detector, Q4 collector and Q8
collector voltages. Its startup point is generated from the device
equations. ARM replay measures a 1 ms processing block following 48 ms
of warmup. The measured instructions cover circuit processing alone.
Board I/O and rate conversion would add to the callback.
