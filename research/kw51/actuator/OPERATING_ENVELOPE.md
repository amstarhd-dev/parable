# Gate decision — FAIL for physical characterization

The manufacturer's nominal envelope is reproducible. There are zero measured V650/HPA-K points for complex current, velocity or delivered load force in this research branch. Thus no voltage-to-force frequency band passes Gate A1. Bench code, ratings and synthetic numerical tests are available independently. No integrated audio or target benchmark was generated in A1.

## Frequency and drive

For a single sine with centered motion, maximum displacement amplitude x = 12.7 mm. The kinematic acceleration ceiling is min[(2πf)²x, 2πf v_max, a_max]. It is an upper bound; allowable drive and load can lower it. At 5 Hz the stroke alone limits unloaded sinusoidal acceleration to about 12.53 m/s² (1.28 g). The 100 g rating does not apply uniformly down to 5 Hz. From about 18.8 to 104 Hz, velocity is the tighter kinematic ceiling. At higher frequencies acceleration is tighter, before power, heating, payload or flexible-mode limits intervene.

| Frequency | Supported statement |
|---|---|
| Below 5 Hz | Outside the adopted BP 2405–12 band. The later BU 3104 family table uses DC as a range endpoint without a usable-force tolerance or dwell curve. |
| 5 to below 20 Hz | Shaker nominally usable; HPA-K full-power specification starts at 20 Hz. Load and stroke govern. |
| 20 Hz to below 3.8 kHz | Overlap with full-power amplifier bandwidth. No measured shaker magnitude/phase flatness established. A guitar fundamental can lie here without its upper harmonics having the same response. |
| Around 3.8 kHz to 4 kHz | Internal armature resonance is specified. Its Q, residue and response shift with load are unresolved. Rigid-table extrapolation is unreliable here. |
| Above 4 kHz | Outside adopted shaker band; amplifier full-power bandwidth ends at 5 kHz and modulation range at 10 kHz. Neither extends the shaker rating. |

## Figures and tests

[evidence/A1-envelope.png](evidence/A1-envelope.png) shows nine frequency-domain panels. The blue trace uses a synthetic specimen at 1 V RMS. Dashed ratings are comparisons only. Actual shaker impedance, force, current, displacement, velocity, acceleration, margin and phase remain unidentified at every frequency. Mechanical impedance in the figure is at the coil port. Force is coil force, not a force measured at the table. Headroom panels give rated RMS divided by requested RMS in dB. The pre-existing validation/kinematic-limits.png shows kinematic ceilings alone. The manufacturer bar chart in BU 3104 p. 1 compares system ratings; it contains no complex response for overlay. Phase of the older synthetic one-body example is in validation/synthetic-bench.png.

Reproduce from research/kw51/actuator using Python, NumPy, SciPy and Matplotlib:

    python3 -B -m unittest discover -s ../validation -p 'test_*.py'
    python3 -B ../validation/check_time_domain.py
    python3 -B gate_a1_checks.py -v
    python3 -B gate_a1_checks.py --plots

| Evidence | What passed | Physical claim |
|---|---|---|
| Equations | Reciprocal back EMF and force, real power balance including internal losses, fixed-body reaction and load balance, free/blocked limits | Analytical consistency |
| Numerics | Two eigenmode peaks, passive thermal resistance law, load dependence, time-domain versus phasor regression, independent synthetic fit and holdout including a deliberately mismatched point | Implementation and screening behavior |
| Rating transcription | Sine operating bounds, rated resistive point, current and out-of-band flags | Manufacturer arithmetic only |
| Hardware | No synchronized unit sweep acquired | No validated physical response, drive band or protection transfer |

The smallest discriminating evidence is a calibrated synchronized terminal voltage/current/table-motion sweep at a documented field and winding temperature, with independent known-mass holdout. A blocked-coil impedance measurement and flexible-mode measurements are needed to extend the fit beyond a demonstrated rigid band. The HPA-K reactive-load/protection characterization remains a separate dependency.
