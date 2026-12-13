# Mars in Capricorn · KW51 structural drive

The listening demo uses the same original synthetic drop-D phrase as the earlier listening study. The renderer also accepts a guitar DI or amp line-out WAV.

**Path** · Guitar → voltage amplifier → LDS V650 → compliant point attachment → KW51 structural model → axial foil gauge → Wheatstone quarter bridge → clean instrumentation amplifier.

## Model

The HPA-K-inspired source uses a linear voltage stage at 20 V peak with assumed 5 Hz and 4 kHz filter corners and 0.08 Ω output resistance. Moving-coil resistance, inductance and force factor are set to 2 Ω, 0.4 mH and 25 N/A respectively. The suspension damping ratio is 0.12. These are provisional listening parameters. The documented 2.24 kg and 15.8 kN/m are retained. Both masses are 1.12 kg and the internal link targets the 3.8 kHz unloaded eigenfrequency with 3% flexural damping. The reciprocal force/back-EMF equations couple the current to the load. The test input stays in the modeled linear regime.

The virtual point attachment uses a 120 MN/m spring and 80 N·s/m damper in parallel. Their dynamic stiffness is in series with the bridge receptance at the drive. The delivered force drives the bridge, and its motion reflects back to the shaker. The body is fixed in the simulation. The mounting and gauge coordinates are virtual.

A local Timoshenko finite-element model uses the published KW51 Section 6 transverse-beam length, cross-section and material parameters. Local end conditions are pinned relative to the deck. The drive is at 31% of the span. The gauge is at 57%, aligned along the beam, at an assumed 0.25 m from the neutral axis. It averages axial bending strain over 6.35 mm. Local loss is 0.6% modal damping. Fourteen global modes use rounded frequency and damping medians from the published monitoring release. They enter the drive-point receptance as common deck motion with an assumed 230 t driving-point effective mass per mode. The axial gauge response comes from the local FE mode curvature. This is a reduced model anchored to one KW51 member and the measured global frequencies, with assumed loading and damping in the guitar band. The global modal masses and coupling and the local high-frequency response lack field validation.

The 350 Ω gauge uses GF 2.16 and 5 V excitation, consistent with the structural gauge family in the KW51 monitoring paper. Its single active arm gives differential voltage Vex·GF·ε/[2(2+GF·ε)]. A clean generic gain of 40 and a 6.5 kHz low-pass model the listening front end. The listening bandwidth and gain are render settings. The historical data logger configuration remains documented separately. There is no clipping stage or added room sound in the render. The playback copies have a 20 Hz high-pass and constant, separate gains so the drive and gauge can be compared at equal RMS.

## Reproduce

Run with Python 3, NumPy and SciPy.

    python3 render.py --output ./rendered
    python3 render.py --input guitar-di.wav --output ./my-render

The renderer writes two mono 48 kHz WAVs, a JSON report with peaks in physical units and playback gains, and an NPZ containing the full unnormalized stage traces. The drive WAV is the conditioned amplifier command. The KW51 WAV is the clean readout. The included demo uses no third-party audio.

## Sources

- Brüel & Kjær, [LDS V650 and V651 Shakers, BP 2405–12](https://em.susu.ru/wp-content/uploads/2017/01/LDS-V650.pdf).
- Maes, van de Velde and Lombaert, [Finite element model of railway bridge KW51](https://doi.org/10.5281/zenodo.17366772), Section 6 in model_kw51.m. The renderer contains an independent member calculation using factual section parameters.
- Maes and Lombaert, [KW51 monitoring data](https://doi.org/10.5281/zenodo.3745914), trackedmodes.mat fields f and xi, and [acquisition paper](https://doi.org/10.1061/%28ASCE%29BE.1943-5592.0001668).

### Listening revision

For the revised Guitar-TECHS real guitar audition, pass `--member-damping .03 --listen-highpass 38`. The local beam modal damping ratio is increased from 0.6% to 3% as a listening assumption, and the playback high-pass corner is raised from 20 Hz to 38 Hz to reduce sub-bass motion. The archived physical traces precede that playback filter. The V650, attachment, gauge and clean readout are unchanged. The published revised WAV is level-matched to the previous Guitar-TECHS render by an additional constant gain.

For a gauge-placement comparison, add `--gauge-fraction .3333333333` to the revised audition settings. This virtual gauge lies near a curvature node of the modeled 1.05 kHz mode. It changes the modal strain projections without changing the response at the drive attachment. The published comparison copies are level-matched. The location follows the reduced model and has no field strain validation.

## Full-span listening study

Run from this directory with NumPy and SciPy. The input is an eight-second mono DI excerpt.

    python span_audio.py guitar.wav output

This independently assembled 3D Timoshenko frame uses both arches and girders, 32 diagonals, four arch braces, 33 transverse beams, four translationally pinned supports and two equivalent longitudinal deck strips with distributed ballast. It uses the KW51 section data, arch polynomial and member stations from the linked KU Leuven model. The strips approximate the ribs and plate. The model simplifies the end offsets, welds, braces, diagonal ends and deck connections. The diagonal stations use the published tube offsets measured along idealized centerlines. Coarse mesh dispersion and omitted shell modes affect the upper band.

A virtual vertical force on the middle crossbeam drives the model. All mass-normalized eigenvectors participate in the collocated compliance and twelve strain projections. Displacement is evaluated in modal coordinates. The implementation projects each mode's section forces to strain before summation to avoid storing every time step at all nodes. The same loaded V650 solve feeds every gauge. Damping rises from 0.6% toward 1.5% as an assumption. The frequency response uses a logarithmic grid, interpolated in complex form, a shifted Laplace contour and 64 s of padding. The readout applies the ideal quarter-bridge law and constant playback gain. No output filter, reverb or limiter. Five seconds of response follow the take. The very slow modes still carry energy at the file boundary.

The 582-node model has 3,480 free DOFs and 3,424 computed modes below 4 kHz. The static displacement from the modal sum agreed with the direct stiffness solution within 4.8e-8 relative norm. First frequency 0.5405 Hz versus tracked 0.511 Hz. The next computed mode is 0.7695 Hz, absent from the selected tracked list. A frequency comparison alone cannot establish mode identity. No measured guitar-band validation is available.

Individual WAVs have independent constant gains. all-gauges.wav preserves interchannel levels in array2018 order. girder-pair uses 17–18 A and C. diagonal-pair uses opposite faces at 20 A. bending subtracts opposite faces on each of the two diagonals, 20 A left and 23 A right. The NPZ retains physical traces. Channels are simulated, including locations with missing data in the field archive. Rail channels lie outside the structural strain operator.
