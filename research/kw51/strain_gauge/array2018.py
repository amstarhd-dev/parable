"""KW51 strain channels. All arrays have channels last and strain in m/m."""
from pathlib import Path
import argparse
import numpy as np
from scipy.io import loadmat

# Label, member, girder station in m, signed coefficients of My/Iy and Mz/Iz in m.
# Local node-1 moment signs follow select_sensors.m, including reversed side C.
PLACES = [
    ("sgBD1011A", "A", 32.5915, -.150, -.1919),
    ("sgBD1415A", "A", 48.3245, -.150, -.1919),
    ("sgBD1718A", "A", 60.1245, -.150, -.1919),
    ("sgBD1718C", "C", 60.4245,  .150, -.1919),
    ("sgBD2324AB", "A", 83.7245, -.0125, -.0969),
    ("sgBD2324AT", "A", 83.7245, -.0125,  .3731),
    ("sgBD2324C", "C", 83.7245,  .150, -.1919),
    ("sgBD2728A", "A", 99.3080, -.150, -.1919),
    ("sgDI20ALB", "A20", None, 0., .1685),
    ("sgDI20ALL", "A20", None, 0., -.1685),
    ("sgDI23ALB", "A23", None, 0., .1685),
    ("sgDI23ALL", "A23", None, 0., -.1685),
]
STRUCTURAL = tuple(row[0] for row in PLACES)
RAIL = ("sgRABB", "sgRABL", "sgRAAB", "sgRAAL")


def section_strain(forces):
    """Map (member, station) to local (N, My, Mz) in N and N m, one row per sample."""
    channels = []
    for _, member, station, z, y in PLACES:
        axial, my, mz = np.moveaxis(np.asarray(forces[member, station]), -1, 0)
        area, iy, iz = ((.07688, .00144, .0101) if station is not None
                        else (.02089, .000384, .000376))
        channels.append((axial/area + my*z/iy + mz*y/iz)/200e9)
    return np.stack(channels, axis=-1)


def quarter_volts(strain):
    delta = 2.16*np.asarray(strain)
    return 5*delta/(2*(2+delta))


def rail_volts(positive, negative, excitation=5.):
    """Adjacent active arms, tensile-positive first grid. Supply individual grid strains."""
    first, second = 1+2.12*np.asarray(positive), 1+2.12*np.asarray(negative)
    return excitation*(first-second)/(2*(first+second))


def export(path, output, sensor_file=None):
    data = loadmat(path, simplify_cells=True)
    if sensor_file:
        sensors = loadmat(sensor_file, simplify_cells=True)
        labels = tuple(sensors["labels_s"])
        if labels != STRUCTURAL:
            raise ValueError("Expected KW51 structural channel order")
        displacement = np.asarray(data["U"])
        if displacement.ndim == 1:
            displacement = displacement[:, None]
        strain = (sensors["Ss"] @ displacement).T
        fs = data.get("fs", np.nan)
    else:
        record = data["predat_sg"]
        labels = tuple(record["labels"])
        if labels != STRUCTURAL + RAIL:
            raise ValueError("Expected the 16-channel KW51 passage format")
        strain = record["tdata"]
        fs = record["fs"]
    if strain.shape[-1] != len(labels):
        raise ValueError("Channel count disagrees with labels")
    np.savez_compressed(output, strain=strain, labels=labels, fs=fs,
                        structural_V=quarter_volts(strain[:, :12]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--sensors", type=Path, help="Published sensor_definition.mat for FE displacement input")
    args = parser.parse_args()
    export(args.input, args.output, args.sensors)
