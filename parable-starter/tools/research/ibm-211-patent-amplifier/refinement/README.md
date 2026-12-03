# IBM 211 patent amplifier · reference refinement

Offline SoundForge experiment for the Capricorn drive candidate. The frozen IBM
patent amplifier ZIP and the original source directory belong to commit
`cd14f55c98c34fb3a4cd85a26d1991720785eb57`. This increment changes the uncertainty
and device models of a new specimen. The founder will choose the auditioned
reference before any reduction or embedded work.

- [Findings and qualification](REPORT.md)
- [Circuit and audio provenance](PROVENANCE.md)
- [All WAVs, exact inputs and measurements](ibm-211-refinement-auditions.zip)
- [Individual downloads and clip order](AUDITIONS.md)

The repository's production C++ and firmware are outside this offline experiment.
There is no physical IBM sample, verified production board, connector or speaker
monitor qualification in this study.

## Run from the extracted audition archive

Python 3.12, NumPy 2.3.5, SciPy 1.17.0, and ngspice 44.2 with XSPICE ran the
reference. Matplotlib 3.10.8 generated the optional plot. Install the standard
ngspice analog code models. With an unpacked build set `NGSPICE_ANALOG_MODEL` to
its `analog.cm`, and add `--ngspice /path/to/ngspice` to the simulation commands.
The contrast and moderate screens are simulations and use relatively expensive
transient solves. Allow several minutes for the full run on a multicore host.

```bash
sha256sum -c SHA256SUMS
unzip -q frozen/ibm-211-patent-amplifier-experiment.zip -d frozen/model
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python3 model/junctions.py --frozen frozen/model --out rerun
python3 model/thermal.py --frozen frozen/model --out rerun
python3 model/lab.py --frozen frozen/model --out rerun --workers 4 measure
python3 model/dynamics.py --frozen frozen/model --inputs inputs --out rerun
python3 model/audition.py --frozen frozen/model --inputs inputs --out rerun
python3 model/plot.py rerun/operating-envelope.csv rerun/envelope.png
```

The frozen input and old WAVs are also present inside the frozen ZIP. To regenerate
only the new audition, run the checksum, extraction and `audition.py` commands.
The transients accept 24 kHz piecewise-linear input. Most sweep samples use a
48 kHz measurement grid with a 10.417 µs maximum internal step. The nominal
30 mV case and audition traces use a 96 kHz grid and a 5.208 µs maximum step.
Convergence independently halves the nominal step or measures at 192 kHz.
Audition outputs are resampled to 48 kHz with anti-aliasing. Common fixed gain and
per-condition RMS matches are recorded in the manifest. There is no EQ,
compressor, cabinet response, or output waveshaper in the rendering path.

The exact inputs are included. `inputs.py` also documents the prepared-source
positions and reproduces the files given the three pinned mono DI sources and
access to the pinned P1 mirror. The original external dataset archive is much
larger than the included excerpt set.
