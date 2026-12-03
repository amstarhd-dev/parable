# IBM patent amplifier v2

Offline comparison of [Figure 4 of US3417202A](https://patentimages.storage.googleapis.com/6c/df/d8/ce10123dd201cf/US3417202.pdf#page=2). This increment changes only the device and transformer models. The amplifier, record setting, bias resistances, signal route, and output point follow the first patent probe. The companion directory contains the [original baseline](../ibm-211-patent-probe/README.md).

## Listen

The clips are the same three seconds of guitar, with half-second gaps. The transformer tap outputs are RMS matched. The first five clips use 30 mV RMS at the source.

| Starts at | Circuit model |
| --- | --- |
| 0.0 s | Original probe |
| 3.5 s | Saturating transformers with the original transistors |
| 7.0 s | RCA-informed germanium transistors with linear transformers and breakdown disabled |
| 10.5 s | Same germanium plus junction breakdown |
| 14.0 s | Saturating transformers plus germanium and breakdown |
| 17.5 s | Same combined model at 3 mV RMS |

## Model and limits

- The transformer equivalent preserves the original inductance matrix in linear mode. With saturation enabled it integrates winding voltage to obtain flux linkage, then evaluates a smooth, monotonic flux-to-magnetizing-current relation. DC bias is included. The 5 and 24 mV·s knee estimates apply at the driver and output transformer primaries respectively. The deep-saturation differential inductances tend to 10% and 14% of the respective magnetizing inductances. IBM winding and core measurements are unavailable. These scenarios omit hysteresis, remanence, eddy currents, temperature and winding capacitance.
- The three PNP surrogates use RCA's [2N104 low-power audio transistor](https://www.worldradiohistory.com/BOOKSHELF-ARH/Technology/RCA-Books/RCA-Transistor-Manual-1964.pdf#page=129), [2N270 driver transistor](https://www.worldradiohistory.com/BOOKSHELF-ARH/Technology/RCA-Books/RCA-Transistor-Manual-1964.pdf#page=140), and [2N176 power transistor](https://www.worldradiohistory.com/BOOKSHELF-ARH/Technology/RCA-Books/RCA-Transistor-Manual-1964.pdf#page=138) as period references. These are datasheet-informed surrogates with assumed parameters between test points. IBM's actual transistor assignments remain unknown.
- The output-stage breakdown branch is an effective emitter-to-collector reverse current, anchored to RCA's 30 V minimum at 330 mA with base and emitter shorted. The slope and behavior under other base impedances are unknown. The preamp and driver have separate reverse collector-base junction branches, informed by the 2N104 breakdown test and the 2N270 voltage rating respectively. The 2N270 rating establishes a scenario, not a measured junction knee. The model omits secondary breakdown, real device damage and its thermal history.

## Reproduce

Use the same CC BY 4.0 Guitar-TECHS input as the [original probe](../ibm-211-patent-probe/README.md). This version uses the first three seconds of the prepared excerpt. Run with Python 3, NumPy, SciPy and ngspice with XSPICE. The tested ngspice version is 44.2. An unpacked ngspice installation can supply the analog code model with NGSPICE_ANALOG_MODEL pointing to analog.cm.

```sh
python3 probe_v2.py ../ibm-211-patent-probe take03-late20s.wav /tmp/ibm211-v2-results /path/to/ngspice
```

The run writes the uncompressed comparison WAV, per-run ngspice traces, voltage and flux summaries, device fixture results, and the half-timestep and linear-transformer equivalence checks. The distributed listening copy is MP3. The renderer applies RMS matching and short splice fades before encoding.

## Observed at 30 mV RMS

The iron-only probe increased modeled T3 reverse collector-emitter peaks from 63.2 V to 84.5 V. With the datasheet-informed devices held fixed, enabling reverse-junction conduction reduced the linear-transformer T3 reverse collector-emitter peak from 71.1 V to 29.4 V, and reduced the transformer-tap peak from 19.1 V to 6.84 V. With both additions, those peaks were 30.0 V and 7.17 V. The driver and output primaries exceeded their assumed flux knees on 31% and 28% of the combined render's uniform samples, respectively.

The combined 30 mV run reaches 44.7 V of reverse collector-base voltage at T3. RCA lists 40 V as a maximum rating under an open-emitter test condition. The output surrogate constrains its effective C-E breakdown and does not fit a separate T3 C-B breakdown curve, so this is an unresolved device-model limit. The linear equivalent differed from the original by 0.043% relative waveform RMS. Halving the maximum timestep changed the combined output by 0.140% relative waveform RMS.
