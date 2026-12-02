"""Repeat selected SPICE/native measurements at matched times and time steps."""
import argparse
import csv
from pathlib import Path
import sys

import numpy as np

from characterize import NODES, measurements, simulate
from compare import PORTS, tone


def run(ngspice, hosts, writer):
    writer.writerow(("frequency_hz", "input_v_rms", "reference", "window_start_s",
                     "max_step_s", "mic_h1_rms_v", "aux_h1_rms_v", "aux_thd_pct",
                     "mean_control_v"))
    for frequency, rms in ((40, .02), (140, .02), (997, .4)):
        period = 1/frequency
        start, last = (round(t*frequency)*period for t in (1.1, 2.1))
        periods = max(12, round(.06*frequency))
        stop = last+(periods+1)*period
        times = [t+np.arange(periods*256)*period/256 for t in (start, last)]

        def measure(timestamps, wave, nodes, label, step):
            columns = [nodes.index(node) for node in ("mic", "aux", "control")]
            for timestamp, time in zip((start, last), times):
                wave_slice = np.column_stack([np.interp(time, timestamps, wave[:, i])
                                              for i in columns])
                dc, _, lines, thd = measurements(wave_slice, periods)
                writer.writerow((frequency, rms, label, timestamp, step,
                                 abs(lines[0, 0])/np.sqrt(2), abs(lines[0, 1])/np.sqrt(2),
                                 thd[1], dc[2]))
                sys.stdout.flush()

        for step in (5e-6, 2.5e-6):
            raw = simulate(ngspice, f"Vsig src 0 SIN(0 {np.sqrt(2)*rms:.15g} {frequency})",
                           stop, start-period, step)
            measure(raw[:, 0], raw[:, 1:], NODES, "spice", step)
        for host, rate in hosts:
            wave, _, _ = tone(host, rate, frequency, rms, stop)
            measure(np.arange(len(wave))/rate, wave, PORTS, "native", 1/rate)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ngspice", type=lambda p: str(Path(p).resolve()))
    parser.add_argument("host96", type=Path)
    parser.add_argument("host192", type=Path)
    args = parser.parse_args()
    run(args.ngspice, ((args.host96, 96000), (args.host192, 192000)),
        csv.writer(sys.stdout, lineterminator="\n"))
