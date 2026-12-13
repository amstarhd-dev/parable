# KW51 field strain array

The Python adapter uses the 2018 monitoring archive channel order. The later KU Leuven model supplies the structural sensor definitions. The stations in array2018.py are model x coordinates in metres at the first node of each selected girder element. Local bending signs follow the published strain operator. Both diagonal pairs are 0.8 m above the bottom ends of the rectangular tubes, with opposite signed bending offsets.

| Columns, one-based | Placement | Readout |
|---|---|---|
| 1–4 | Main girders 10–11 A, 14–15 A, 17–18 A and C | Four separate quarter bridges |
| 5–7 | 23–24 A bottom and top, 23–24 C | Three separate quarter bridges |
| 8 | 27–28 A | Quarter bridge |
| 9–12 | Two faces each on A-side diagonals 20 and 23 | Four separate quarter bridges |
| 13–16 | Rail channels sgRABB, sgRABL, sgRAAB, sgRAAL | Half-bridge measurements, two per track |

Run with Python, NumPy and SciPy from this directory.

    python array2018.py traindata_20181031_170914.mat replay.npz
    python array2018.py full_displacement.mat projected.npz --sensors sensor_definition.mat

The first command reads predat_sg with all 16 recorded columns. The second accepts full-order U (DOF by time, expanded from reduced coordinates with T), optional fs, and the authors' sensor_definition.mat produced by select_sensors.m. It computes 12 structural strains with Ss times U. The output stores channel labels, dimensionless strain, sample rate in Hz when supplied, and the first 12 channels as ideal differential volts reconstructed with a 350 Ω quarter bridge, GF 2.16 and 5 V excitation. Wiring resistance and calibration offsets are omitted. Missing channels stay NaN.

For independent section results, section_strain accepts node-1 local axial force and bending moments. rail_volts accepts a pair of individual grid strains per channel, assuming adjacent active arms and GF 2.12. The four recorded rail signals are already combined. Grid-level strain, rail chainage and individual rosette installation details cannot be inferred from the four labels alone. The supplied Ss covers structural gauges only.

Checked against the 2 October 2018 16:07:53 and 31 October 2018 17:09:14 passage records. The first has 5 finite channels, the second 6, out of 16 at 825.80645 samples/s. The latter has data in columns 1, 2, 4, 5, 7 and 8. The matrix input path was checked with a synthetic identity operator. Full bridge displacement under guitar excitation is still required for a spatial audio render. The single-member listening model lacks the necessary girder and diagonal motions.

Sources: [monitoring archive](https://doi.org/10.5281/zenodo.3745914), [data paper](https://doi.org/10.1061/%28ASCE%29BE.1943-5592.0001668), [KW51 model and sensor operator](https://doi.org/10.5281/zenodo.17366772). See the [source register](../sources/README.md) for attribution and research-use scope.
