# SF-REC-002 — Measuring the SF-011 Klon as a virtual specimen

Issue [#93](https://github.com/amstarhd-dev/parable/issues/93). The healthy reference shows two distinct regimes. At Gain 0, the jack tracks input level almost linearly. At medium and high Gain, the diode region contributes strong intermodulation, and the loaded path labeled clean2 changes with input level. A compact model should preserve complex summation and give that branch access to the clipping-region signal. Three independent EQs driven solely from input are a poor starting point.

[Response plots](sf-rec002/response.svg) · [Sine grid CSV](sf-rec002/sine.csv) · [Intermodulation CSV](sf-rec002/intermod.csv) · [Attack and release CSV](sf-rec002/attacks.csv)

## Specimen and method

Main was verified at `767a3c402b972fc20df8aea0729adf794f4b7a38`. The measured source matches [SF-011 at 07321ed](https://github.com/amstarhd-dev/parable/tree/07321edbe7b894a323e9155a60bfc8a7fcd4a10a/parable-starter). Git blob prefixes are `dc9dc6bd` for the implementation, `62ca88e0` for the device header and `ad865c40` for the public taps. They match the pinned main and the files actually compiled. `git diff` confirms that the reference source, headers and SPICE fixture directory agree across both revisions. No original model or fixture was modified. The existing lab's tap definitions and shared `soundforge::stats` are reused. [PR #90](https://github.com/amstarhd-dev/parable/pull/90) is still separate. [SF-REC-001](https://github.com/amstarhd-dev/parable/blob/7a9bc5d641608fc6310e7213a18e170fd3c9212d/parable-starter/docs/SF_REC001_KLON_DIAGNOSTIC.md) motivates characterization before optimization.

Farina's exponential sweep separates harmonic impulse responses in time, and Novak, Lotton and Simon's synchronized sweep gives a phase-consistent way to estimate higher harmonic frequency responses. Here, stepped coherent cosines use the same input voltage at each frequency and collect all loaded taps at once after a reset. This makes level, phase and settling easy to audit on a small grid. Yeh, Abel and Smith's circuit simulation work motivates local discretized circuit sections and nonlinear elements. These sources inform the method. The harness imports no external algorithm or dependency. [Farina](https://www.angelofarina.it/Public/Papers/134-AES00.PDF) · [Novak et al.](https://ant-novak.com/pages/sss/) · [Yeh et al.](https://doi.org/10.1162/comj.2008.32.2.23)

- **Sine grid.** Healthy, 48 kHz, SF-011 12× mode, Treble and Level 0.5. Gain is 0, 0.5 or 0.95. Each of the nine primary Gain/level pairs combines 25, 200 or 400 mV peak with 15 frequencies from 40 Hz to 10 kHz. The 5 mV comparison adds 45 points because 25 mV already compresses at high Gain. Even 5 mV is only a low-level probe, especially at Gain 0.95. Each run begins from prepared bias with an abrupt cosine onset. Capture uses 9,600 settling and 9,600 measurement frames. Frequencies are multiples of 5 Hz, so 200 ms contains an integer number of cycles. Six independent reset repeats use 19,200 settling frames at 40 Hz and 1 kHz, 400 mV, all three Gain settings.
- **Spectral units.** The CSV stores raw complex *peak* phasors, calculated as the sum of samples times `exp(-j*2π*f*n/Fs)*2/N` over the coherent window. DC is the real arithmetic mean, and RMS and absolute peak are retained at the jack. Input is in physical model volts. The reported jack multiplies the normalized process result by exactly eight. There is no per-run level matching. Fundamentals plotted as gain divide by the recorded input phasor. Harmonics are raw H2–H5 phasors at the jack, with the plot showing dBc relative to measured H1. Bins at or above Nyquist are empty. Coherent capture avoids window leakage for settled periodic components. The low-frequency repeats expose finite settling error. A coherent bin can still include residual alias energy or numerical residue, and the FIR rolls off near its 19.2 kHz nominal cutoff. Deep nulls are not calibrated distortion-floor or alias measurements.
- **Timing and internal taps.** Raw CSV phase is indexed by outer frame `n`. Jack output is decimated at phase 0 and includes nominal 48 frames of combined FIR delay. The plot rotates that phase by `+2πf*48/Fs` before unwrapping. Internal tap readings are made at frame `n+11/12`, after a 24-frame input interpolation group delay and before output decimation. To remove nominal internal transport from a tap/input ratio, rotate by `+2πf*(24-11/12)/Fs`. Relative phases and ratios between two internal taps already share the same time grid. Bias is subtracted from voltage nodes using the prepared equilibrium. The feedback contribution states are already bias-subtracted. The currents are recorded as returned by the model, using capture phasors that reject DC. All taps are loaded circuit quantities, and observations at 48 kHz can alias internal higher harmonics. Interpret internal evidence at the measured fundamentals and low-frequency intermodulation bins. No internal H2–H5 or alias-floor claim is made.
- **Held-out probes.** At midpoint Gain/Treble/Level, coherent 700 and 1,100 Hz input tones at 25 or 200 mV each use the same settling and window as the pilot. The second probe compares the same quiet 700 Hz burst (25 mV envelope peak) after silence or after a hard 400 mV conditioning envelope. Both use a 1 ms onset and a 15 ms exponential decay, with bursts ending at 40 and 100 ms and the quiet burst beginning at 60 ms. The measured 5 ms RMS windows are tagged by stimulus time. The attack test uses 100 ms of preceding silence. These probes are reserved for future validation rather than identification or fitting.

## What the measurements establish

All 180 primary and low-level points plus six convergence repeats completed with zero solver failures, invalid inputs, or input/output clamps. The sweep registered amplifier rail encounters in 17 regular points, all at Gain 0.95 and 0.2 or 0.4 V. There were zero slew events. Maximum raw jack peak was 1.268 V, or 0.15853 normalized. The two-tone and attack runs also passed their containment checks. Doubling settlement changed jack H1 by at most 79 µV, 0.00075 dB and 0.004°. The largest individual H2–H5 phasor change was 54.8 µV at 40 Hz. Very weak low-frequency products should be interpreted in light of that convergence result.

| Gain | 1 kHz jack gain at 5 mV | 25 mV | 200 mV | 400 mV | H3 at 25 / 400 mV |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0 | −2.68 dB | −2.68 dB | −2.68 dB | −2.68 dB | below −150 dBc in both captures |
| 0.5 | 16.89 dB | 16.79 dB | 11.42 dB | 7.26 dB | −52.1 / −18.0 dBc |
| 0.95 | 31.28 dB | 27.11 dB | 13.01 dB | 7.40 dB | −22.2 / −16.3 dBc |

**Parallel paths and cancellation.** The three complex feedback contributions reconstruct the AC `SumOut−SumMinus` fundamental within 2.66 nV (CSV precision), with a maximum instantaneous residual of 2.75 nV and KCL residual of 13.1 fA. This is the pre-tone sum. In the 675 Hz, 200 mV, Gain 0 example, the sum is about 7.5 dB below the sum of individual branch magnitudes. Cancellation depends on phase. At 1 kHz, increasing the stimulus from 5 to 400 mV changes clean2's phasor per input volt by −14.88 dB / −13.0° at midpoint Gain and −24.77 dB / +10.6° at high Gain. Clean1 is much closer to linear at midpoint Gain (maximum 0.35 dB shift across the grid), but its shift reaches 3.37 dB at high Gain. Keep that high-level region for validation rather than assuming isolation. The reference wiring and this result both point to the clean-wiper network's C11 connection to the postclip node as a candidate coupling to retain.

**Where nonlinear products appear.** For the midpoint 200 mV-per-tone pair, the 300 Hz `2f1−f2` product is −86.6 dBV at DriveOut, −27.5 dBV at Clip, −10.5 dBV in the pre-tone sum, and −16.9 dBV at the jack. The last value is about −12.0 dBc relative to the 700 Hz jack fundamental. A linear tone filter alone cannot explain creation of the product. This points toward the clipping region and subsequent summing, while the high-Gain rail observations motivate a separate high-level preamp check.

**Memory and dynamics.** After the hard burst stops, the jack gives 71.5 mV RMS in the 40–45 ms window and 0.151 mV in the 55–60 ms window. Both runs give about 90.4 mV RMS in the first quiet-probe window, and the conditioning changes that RMS by only 12 µV. Decimation delay, coupling-filter tails and residual circuit state are included in those windows. This experiment establishes decay and tests one short history, but it does not identify nonlinear state independently of linear state. A local memoryless diode relation **inside** a loaded network with dynamic linear states is credible as the first hypothesis. A static transfer curve alone cannot reproduce the observed envelope and parallel phase, and a stronger nonlinear memory mechanism is not justified by this single probe.

## Smallest candidate architecture to investigate next

1. Use a common low-order input network and one coupled Gain control. Start with a low-order IIR for the clean1 feedforward and a gain-dependent low-order pre-emphasis/feedback filter for the drive. Fit complex transfers, preserve polarity and phase, and retain exact Gain endpoints. Keep Tone and Level as shared post-sum controls.
2. Use one bounded local diode port with a physically motivated transfer or WDF relation and coupling-cap history. Route its postclip signal **and** the conditioned input through the clean2/wiper network. Preserve the C11 exchange and a shared loading term where measurements warrant it. Use low-order IIR for the linear parts of these paths, a common sum filter, and coherent alignment through any oversampling boundaries. Do not approximate the clean2 branch with independent level-indexed EQ curves.
3. Before choosing the order or fitting DSP, isolate the linear network around the clipping port offline. Export complex responses from input and a small injected current or linearized voltage at the diode port to PostClip, CleanWiper, and the summing currents. Use the existing SPICE schematic/AC fixtures as a cross-check. Extend around the measured clipping knee and sweep a few intermediate Gain points; retain paired level/history probes outside the fit. Determine whether one local electrical state plus linear memory predicts the two-tone products and the clean2 complex shift. If not, test the smallest added coupling state. Probe the observed high-Gain rails separately before including any upstream limiter.
4. Predeclare amplitude/phase, raw gain, onset/decay and intermod tolerances before candidate fitting. Sweep the controls and validate held-out synthetic and original Guitar-TECHS take03 DI (SHA256 `75ae5e73c72e6774fb75e6318dc91ba66347fb65290949e947144033eb648f52`), then perform a separate level-matched listening review and cab-off alias test. Verify healthy vs 100 kΩ contact behavior before adding any fault control. Coefficient updates and alias suppression must be measured on the exact version that is auditioned. The future drive target is 48,000–96,000 cycles at 480 MHz / 48 kHz / 48 frames, with a 336,000-cycle whole-patch target including overhead. There is no target timing, candidate fit or new listening claim here.

Transferable finding for other drives: check complex phase and the level dependence of named “clean” paths before splitting a circuit into independent branches. A path can be implemented with linear filters and still require a nonlinear source or shared port to behave correctly.

## Reproduction and scope

From repo root, using GCC 14.2.0 on Linux x86-64 and Python 3:

```sh
mkdir -p /tmp/sf-rec002-run
c++ -std=c++17 -O3 -DNDEBUG -Wall -Wextra -Werror \
  -I parable-starter/include -I parable-starter/tools/soundforge \
  parable-starter/tools/soundforge/klon_characterize.cpp \
  parable-starter/src/parable_klon.cpp -o /tmp/sf-rec002-run/characterize
/tmp/sf-rec002-run/characterize --self-test
/tmp/sf-rec002-run/characterize /tmp/sf-rec002-run
python3 parable-starter/tools/soundforge/plot_klon_characterization.py /tmp/sf-rec002-run
```

The host harness checks an analytic one-pole response and polynomial DC, H1, H2 and H3 with a nonzero phase at absolute error below `1e-10`. The recorded render took about 44 seconds wall time, including excitation, diagnostics and CSV generation. That is lab runtime. No separate CPU benchmark or hardware measurement was performed. The 5 mV rows are additional pilot data. The fault, Treble/Level endpoints, full control surface, and any future grey-box verification were deferred. No new guitar render was requested. No production or CI changes or broad regression runs were made.

A second full run produced byte-identical CSVs and plot on this host. The SVG also passed XML parsing. Published artifact SHA256 digests:

| Artifact | SHA256 |
| --- | --- |
| sine.csv | `5c02bc59e511ba2e1eaf01859e7c87deaa0b511587c603ddf5d0acbe4b779af8` |
| intermod.csv | `ce926553a20137f59db1f255ba39f4f491a06e6a44256c05493409ede3356947` |
| attacks.csv | `8e1d0b6c8b03983da7e0cbc136097466ca157c333430c2ad91ede730ec1b5bf2` |
| response.svg | `45745e637d3dc5310955a8a7d43d7484634568d359ea5769408949311491cc11` |
