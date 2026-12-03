"""Bracket heatsinking and thermal feedback without presuming an IBM mount."""
import argparse
import json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from lab import Case, INPUT_RATE, Lab, dc_stats, select


def equilibrium(points, ambient, r_ca):
    # R_jc is a scenario value. The source rates the device by flange
    # temperature. There is no usable time-dependent Zth or measured mount.
    r_jc = 1.
    gain = r_jc+r_ca
    candidates = []
    for (lo,p_lo), (hi,p_hi) in zip(points, points[1:]):
        a, b = ambient+gain*p_lo-lo, ambient+gain*p_hi-hi
        if a >= 0 and b <= 0:
            tj = lo+(hi-lo)*a/(a-b)
            p = p_lo+(p_hi-p_lo)*(tj-lo)/(hi-lo)
            candidates.append(dict(estimated_junction_C=tj, estimated_flange_C=ambient+r_ca*p,
                                   feedback_slope=gain*(p_hi-p_lo)/(hi-lo), dissipation_W=p))
    if candidates:
        verdict = "bracketed" if candidates[0]["estimated_flange_C"] <= 80 else "above_flange_rating"
    else:
        high_margin = ambient+gain*points[-1][1]-points[-1][0]
        # High positive margin demands a hotter equilibrium than the tested
        # model range. It does not independently prove thermal runaway.
        verdict = "rising_past_tested_temperature" if high_margin > 0 else "unbracketed"
    return dict(ambient_C=ambient, Rth_junction_to_flange_C_W=r_jc,
                Rth_flange_to_ambient_C_W=r_ca, verdict=verdict, candidates=candidates)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--frozen", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--ngspice", default="ngspice")
    a = p.parse_args()
    lab = Lab(a.frozen, a.ngspice, a.out)
    def idle(temp):
        case = Case(f"idle-{temp}C", np.zeros(round(.14*INPUT_RATE)), temp=temp)
        d = lab.run(case)
        power = dc_stats(d, select(d, .02, .12), case.out_rate, case)
        return temp,power
    temps = (25,45,65,75,85,95)
    with ThreadPoolExecutor(max_workers=2) as pool:
        bias = dict(pool.map(idle, temps))
    points = [(temp, bias[temp]["Q3_positive_avg_W"]) for temp in temps]
    table = [equilibrium(points, ambient, r_ca) for ambient in (25,45) for r_ca in (15,40,70)]
    thermal = dict(idle=bias, scenarios=table,
                   limit="Above 80 C flange the blanket 10 W rating is inapplicable",
                   junction_above_75C="Model evaluation beyond the primary sensitivity interval is for bounding only")
    (a.out/"thermal-idle.json").write_text(json.dumps(thermal,indent=2)+"\n")
    print("idle watts", points, flush=True)
    for record in table:
        print(record, flush=True)


if __name__ == "__main__":
    main()
