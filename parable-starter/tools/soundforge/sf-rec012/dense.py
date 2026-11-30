"""Interpolate a freshly run, refined ngspice trace to each model's own clock."""
import argparse
import csv
from pathlib import Path

import numpy as np


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('trace', type=Path)
    p.add_argument('out', type=Path)
    args = p.parse_args()
    x = np.loadtxt(args.trace, skiprows=1)
    if x.shape[1] != 27 or x[0, 0] > 1e-9 or x[-1, 0] < .012 - 1e-10:
        raise ValueError('Wrong or incomplete SPICE trace')
    with args.out.open('w') as stream:
        w = csv.writer(stream, lineterminator='\n')
        w.writerow(['inner_hz', 'native_tick', *[f'v{i}' for i in range(23)]])
        for factor in (4, 8, 10, 12, 16, 32):
            fs = factor * 48000
            n = np.arange(int(.012 * fs))
            v = np.stack([np.interp(n/fs, x[:, 0], x[:, k]) for k in range(1, 24)], axis=-1)
            for stamp, row in zip(n, v):
                w.writerow((fs, stamp, *row))


if __name__ == '__main__':
    main()
