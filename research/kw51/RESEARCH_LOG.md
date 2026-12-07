# KW51 structural drive — engineering research log

## Recommendation and scope

**Refine. Phase A remains open.** The strongest result so far is a configuration-specific rating check and a reciprocal bench reference. The existing listening files use an ideal current command, assumed shaker damping, an equivalent span or isolated specimen and an idealized clipping stage. They do not qualify as integrated reference recordings. No physical rig was measured or auditioned in this phase.

## Repository audit

Base commit 767a3c402b972fc20df8aea0729adf794f4b7a38, branch research/kw51-structural-drive. Reviewed the starter README, constitution, implementation status, AGENTS guidance, ADR-014 and DSP Soundforge laboratory guide. Existing drives put circuit-specific devices in parable-starter/src, portable processors in include/src, native labs in tools and independent references and manifests in tests/fixtures. Python tools generate SPICE reference data (e.g. wavefolder_spice_reference.py). The host registry checks provenance separately from fidelity. CMake/CTest and GitHub Actions run host tests; ARM link evidence and physical Seed3 timing have separate gates. The real-guitar labs use permitted external DI inputs and document their receipts. excitation.h is synthetic. Raw, common-gain and RMS-matched renders serve different purposes; record gains and retain DC/physical units. No new roster entry, patch, third-party import, DSP kernel, or firmware change.

## Stage A — independent bench model

Read BP 2405–12 including the amplifier table and test-condition footnotes; see sources/README.md and actuator/parameters.json. The HPA-K system carries the 2.20 kN sine peak and 1.54 kN random RMS ratings. The PA1000L plus an external field supply carries the 1.62/1.09 kN ratings. V651 differs in armature insert threading. Use the metric V650 designation for this commission. The 3.8 kHz armature resonance describes armature flexure. The undamped rigid-body suspension frequency calculated from 15.8 kN/m and 2.24 kg is 13.37 Hz. This number assumes a fixed body, free armature and no attached payload.

For the independent bench test let Zm = ms + c + k/s + Zload and Ze = R + sL. Then v = Bℓ i/Zm and terminal V = Ze i + Bℓ v. The terminal impedance is Ze + (Bℓ)²/Zm. Amplifier output impedance is in series with that impedance. Thus a loaded mechanical system changes both the current and the delivered force. The code returns load force separately from electromagnetic force. Phasors below compression only. A fixture with assigned electrical values tests the equations and phase; these values are labeled synthetic in code, plots and tests.

**Checks and evidence.** Multiplying 2.24 kg by 100 standard gravities predicts 2196.7 N, 0.15% below the 2200 N rating. The alternative amplifier's 73.7 g gives 1619 N. The HPA-K 100 V RMS and 50 A RMS ratings are consistent with 5 kVA. The stroke is 12.7 mm peak. On the HPA-K configuration the sine stroke/velocity and velocity/acceleration bounds intersect near 18.8 Hz and 104 Hz. These are kinematic ceilings before load, temperature, power or protection limits. Synthetic input power balances resistive loss and damper dissipation; blocked/free load limits and terminal voltage balance pass. The figures separate kinematic limits from dummy-fixture spectra. No complex measured impedance or calibrated response curve for the V650 was available in the material reviewed.

## Open parameters and smallest decisive measurements

| Parameter | Status | What would resolve it |
|---|---|---|
| Armature DC resistance and complex blocked impedance | Unknown. Amplifier rated V/I is not coil resistance. R must be positive; no defensible numerical interval established. | Four-wire resistance with winding temperature, and low-level blocked terminal voltage/current spectra with field condition recorded. |
| Force constant and back EMF | Unknown. Peak system force and continuous amplifier current need not refer to the same operating point. Reciprocity constrains their SI coefficients to equality under linear conditions. | Synchronized bench load-cell force/current or back-EMF/velocity test at known excitation field. |
| Suspension loss and internal armature mode | Mass and axial stiffness known; loss positive for a passive specimen. 3.8 kHz peak location alone supplies neither gain nor Q. | Complex unloaded and known-dummy-mass sweeps at matched field and drive, plus table acceleration. |
| Source impedance, current limiting, thermal/protection dynamics | Rated input sensitivity, voltage, current, VA and resistive-load THD available. Threshold/time curve and recovery at a representative reactive load unknown. | Amplifier service curves or independent loaded voltage/current/burst measurements. No numerical saturation law selected. |
| High-band structural/strain fidelity | Public assembly and sensor matrices exist. Previous independent solve used a single member and assumed supports. | Passive modal agreement and measured bandwidth must be established independently of any listening render. |
| Gauge installation and NI response | Nominal configurations known, channel-specific lead resistance, unit calibration, analog overrange and recovery unresolved. | Installation records, calibration or matched bridge-simulator traces with sample clock, excitation and channel documented. |

## Monitoring-chain correction from the original data paper

For the structural deck/diagonal gauges, Maes and Lombaert document CEA-06-250UN-350, 350 Ω, GF 2.16, quarter bridge, 5 V excitation, external 350 Ω completion resistor with the NI-9237 and measured lead resistance in conversion. The rail rosettes are CEA-06-250UR-350, GF 2.12, with a half bridge. Do not extrapolate this installation to another campaign. For an ideal single active lower arm in the structural configuration, Vdiff = Vex·GF·ε/[2(2+GF·ε)] with the indicated tensile-positive convention. The zero-strain sensitivity is 2.70 μV per microstrain before lead effects. The earlier listening assumption of 2.5 V and GF 2.05 differs from the record.

The NI-9237 has four simultaneous 24-bit bridge channels. ±25 mV/V becomes ±125 mV differential at 5 V excitation. At this range one nominal ideal code spans about 14.9 nV differential. This is a code step, not RMS noise or effective resolution. For the original campaign the paper specifies 1651.6 samples/s before downsampling and distinct offline filtering of structural strain (16 Hz) and rail strain (80 Hz). Module maximum rate and archived signal bandwidth must remain distinct. Historic acquisition overload, phase response under overrange and an audible physical distortion mechanism have not been demonstrated.

## Later gates

Attachment selection, applied-force placement and local force/strain reconstruction for the operational railway bridge are outside the implementation delivered here. The bench model accepts a passive dummy load for independent laboratory validation. The structural monitoring data support passive comparison. Audio stage recordings, level-matched integrated comparisons, drive topology selection and real-time optimization all depend on an admissible validated reference. Actual Daisy cycles, peak load, RAM and musical acceptance are unmeasured. The 480,000-cycle callback deadline is a budget only.

## Reproduce

From the repository root run python3 parable-starter/tools/soundforge/validate_registry.py and python3 -B research/kw51/validation/test_bench.py. Regenerate figures with python3 -B research/kw51/validation/plot_reference.py (NumPy and Matplotlib). Configure a separate build with cmake -S parable-starter -B build -DCMAKE_BUILD_TYPE=Release, then cmake --build build and ctest --test-dir build --output-on-failure --no-tests=error. See validation/BASELINE.md for results.

## Bench identification follow-up

Added a fit for R, L, reciprocal force factor and viscous damping using terminal voltage/current and velocity phasors of a bench fixture. The holdout uses a distinct run and permits a second known dummy mass. The round-trip fixture recovered its assigned parameters and predicted the independent synthetic run within 1e-9 relative complex RMS error. Source inputs and curve-fitting instructions are in actuator/CALIBRATION.md. The synthetic recovery tests data plumbing and parameter identifiability under the assumed linear model. No measured V650 phasors were available to establish parameter estimates or load-dependent residuals. No commercial asset or reference waveform has been imported.

NI specification cross-check for the source audit: Table 17 gives 130 nV/V RMS from DC to 1 kHz at 5 V excitation and 50 kS/s for a full bridge, equivalent to 0.65 µV RMS differential. This is a manufacturer test configuration, not a measured floor for the field installation's quarter bridge and sample rate. Scaling one ADC code into volts cannot establish practical strain sensitivity.

## Gate A1 — manufacturer evidence and independent identification

**FAIL for a characterized V650/HPA-K voltage-to-force response.** Reconciled the configuration and band limits across BP 2405–12, BU 3077–11 and BU 3104. Source audit, per-parameter provenance, uncertainty register and bench model under actuator/. Added an optional two-body passive model and phasor uncertainty workflow with independent holdout residuals. Published force maxima, internal resonance and allowable motion constrain but do not identify the response. The synthetic tests exercise both accepted and rejected frequencies. Physical holdout count remains zero. Review actuator/OPERATING_ENVELOPE.md for the decision, plots and test commands. No bridge integration, listening render or Daisy work was undertaken.

## Mars in Capricorn listening model

The subsequent listening exercise uses provisional coil and loss coefficients, a compliant attachment, a reduced KW51 model and a linear readout. The configuration, reproduction commands and parameter provenance are in integrated_model/README.md. The render is a listening simulation with a synthetic guitar source. The physical Gate A1 characterization remains unvalidated.
