"""Rerun the existing hard SF-010 deck and compare jack output at fixed sample times."""
import argparse
import csv
from pathlib import Path
import re
import subprocess

import numpy as np


def compare(source, digital, scratch, result, ngspice):
    deck = (source / 'tests/fixtures/ts808/netlists/transient-0-slew-5e-07.cir').read_text()
    deck, tran = re.subn(r'^tran .*$', 'tran .125u .022 0 .125u', deck, flags=re.M)
    deck, wr = re.subn(r'^wrdata .*$', 'wrdata continuous.txt v(jack)', deck, flags=re.M)
    if tran != 1 or wr != 1:
        raise ValueError('Unexpected frozen SF-010 deck')
    scratch.mkdir(exist_ok=True)
    (scratch / 'hard.cir').write_text(deck)
    with (scratch / 'ngspice.log').open('w') as log:
        subprocess.run([ngspice, '-b', 'hard.cir'], cwd=scratch, check=True,
                       stdout=log, stderr=subprocess.STDOUT)
    analog = np.loadtxt(scratch / 'continuous.txt', skiprows=1)
    held = np.genfromtxt(digital, delimiter=',', names=True)
    with result.open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(('interval', 'model', 'reference_rms_V', 'model_rms_V',
                    'raw_rms_delta_dB', 'peak_error_V', 'rms_error_V'))
        for name, start, stop in (('onset', 0, .005), ('steady', .005, .02)):
            b = held[(held['seconds'] >= start) & (held['seconds'] < stop)]
            x = np.interp(b['seconds'], analog[:, 0], analog[:, 1])
            rms = lambda v: np.sqrt(np.mean(v*v))
            for model in ('reference', 'candidate'):
                y = b[model + '_jack_V']
                row = (rms(x), rms(y), 20*np.log10(rms(y)/rms(x)), max(abs(y-x)), rms(y-x))
                w.writerow((name, model, *(format(v, '.10g') for v in row)))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'digital', 'scratch', 'result'):
        p.add_argument(name, type=Path)
    p.add_argument('--ngspice', default='ngspice')
    a = p.parse_args()
    compare(a.source, a.digital, a.scratch, a.result, a.ngspice)
