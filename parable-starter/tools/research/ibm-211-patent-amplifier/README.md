# IBM 211 patent amplifier experiment

[Download the full experiment ZIP](https://raw.githubusercontent.com/amstarhd-dev/parable/refs/heads/research/ibm-211-patent-amplifier/parable-starter/tools/research/ibm-211-patent-amplifier/ibm-211-patent-amplifier-experiment.zip). The two original WAVs and licensed four-second guitar input are inside the ZIP. The notes, measurements and model sources are also available below. Extract the complete ZIP before running the reproduction commands.

This standalone listening experiment follows the voice recording amplifier in Figure 4 of [US3417202A](https://patentimages.storage.googleapis.com/6c/df/d8/ce10123dd201cf/US3417202.pdf#page=2). The stock IBM Executary 211 board is unverified. The package includes both full WAV comparisons, simulation sources, measurements, and the exact four seconds of input used by the renderers.

The original contains four clips and runs 18 seconds. The expanded comparison contains six clips and runs 21 seconds. See each experiment's README for clip timings and model assumptions.

## Reproduce

Run from the extracted archive root with Python 3, NumPy, SciPy, and ngspice with XSPICE. The reference runs used ngspice 44.2.

```sh
python3 ibm-211-patent-probe/probe.py guitar-techs-input-4s.wav results-original
python3 ibm-211-patent-probe-v2/probe_v2.py ibm-211-patent-probe guitar-techs-input-4s.wav results-v2
```

If using an unpacked ngspice installation, pass its executable as the last argument and set NGSPICE_ANALOG_MODEL to the path of analog.cm. Each results folder receives a PCM comparison WAV and measurements.json. SHA256SUMS covers the shipped files.

## Input credit

The included 4-second excerpt is from P3_music/audio/directinput/directinput_03.wav in [Guitar-TECHS](https://zenodo.org/records/14963133) by Hegel Emmanuel Pedroza Villalobos, Termeh Taheri, Wallace Abreu, Ryan M. Corey, and Iran R. Roman, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). It uses the first channel, from 9.28 to 13.28 seconds, quantized from 24 to 16 bits in the prepared Parable source and excerpted here without additional processing.
