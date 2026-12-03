"""Static surrogate checks, selected bias conditions and forward storage prior."""
import argparse
import json
from pathlib import Path

import numpy as np

from lab import BASE, HERE, Lab, include, write_csv


def run(lab, condition, source, meter, sweep, extra=""):
    net = "IBM 211 2N176 device terminal fixture\n" + include(HERE/"power.lib")
    net += "".join(f".param {key}={value}\n" for key,value in BASE.items())
    net += f".temp 25\n{source}\n{extra}\n.control\n{str(sweep)}\n"
    net += "set wr_singlescale\nset numdgt=15\nwrdata fixture.dat "+meter+"\nquit\n.endc\n.end\n"
    path = lab.out/"junctions"/condition
    lab.execute(path, net)
    data = np.loadtxt(path/"fixture.dat")
    if not np.isfinite(data).all():
        raise ValueError(f"Invalid junction fixture {condition}")
    return data


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--frozen", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--ngspice", default="ngspice")
    args = p.parse_args()
    lab = Lab(args.frozen, args.ngspice, args.out)
    rows, summary = [], {}
    for label, rbe in (("base_emitter_short", .001), ("base_return_30ohm", 30),
                       ("base_return_300ohm", 300), ("base_open_1T", 1e12)):
        # The fixture sweeps collector voltage only, through and slightly past
        # the manufacturer test point. High-current rows are hypothetical.
        wiring = f"Vtest c 0 -10\nRreturn b 0 {rbe}\nXdevice c b 0 ice icb ieb p176_v3"
        data = run(lab, label, wiring, "i(Vtest) v(b) i(v.xdevice.vce) i(v.xdevice.vcb)",
                   "dc Vtest -10 -32 -.1")
        voltage = -data[:,0]
        reached = np.flatnonzero(data[:,1]>=.330)
        point = np.argmin(abs(voltage-30))
        summary[label] = dict(Ic_A_at_30V=float(data[point,1]),
                              first_V_at_330mA=float(voltage[reached[0]]) if len(reached) else None,
                              abs_base_terminal_V_at_30V=float(abs(data[point,2])))
        for row in data:
            rows.append(dict(fixture=label, reverse_V=-row[0], supply_A=row[1],
                             return_terminal_V=row[2], CE_branch_A=row[3], CB_branch_A=row[4]))
    wiring = "Vtest c 0 -10\nRe_open e 0 1T\nXdevice c 0 e ice icb ieb p176_v3"
    data = run(lab, "emitter_open_1T", wiring, "i(Vtest) v(e) i(v.xdevice.vce) i(v.xdevice.vcb)",
               "dc Vtest -10 -45 -.1")
    for row in data:
        rows.append(dict(fixture="emitter_open_1T", reverse_V=-row[0], supply_A=row[1],
                         return_terminal_V=row[2], CE_branch_A=row[3], CB_branch_A=row[4]))
    summary["emitter_open_1T"] = {str(int(v)):dict(total_A=float(row[1]), C_B_branch_A=float(row[4]))
                                      for v in (30,40,45)
                                      for row in [data[np.argmin(abs(-data[:,0]-v))]]}
    wiring = "Vtest e 0 -2\nRc_open c 0 1T\nXdevice c 0 e ice icb ieb p176_v3"
    data = run(lab, "collector_open_1T", wiring, "i(Vtest) v(c) i(v.xdevice.vce) i(v.xdevice.veb)",
               "dc Vtest -2 -15 -.1")
    for row in data:
        rows.append(dict(fixture="collector_open_1T_EB",reverse_V=-row[0],supply_A=row[1],
                         return_terminal_V=row[2],CE_branch_A=row[3],CB_branch_A=0.0, EB_branch_A=row[4]))
    summary["collector_open_EB"] = {str(int(v)): dict(total_A=float(row[1]), E_B_branch_A=float(row[4]))
                                     for v in (10,12,15)
                                     for row in [data[np.argmin(abs(-data[:,0]-v))]]}
    wiring = "Vfix c 0 -13.7\nVtest b 0 -.24\nXdevice c b 0 ice icb ieb p176_v3 ce=0 cb=0 eb=0"
    data = run(lab, "forward", wiring, "i(Vfix) i(Vtest)", "dc Vtest -.22 -.26 -.002")
    row = data[np.argmin(abs(data[:,0]+.24))]
    summary["forward_anchor"] = dict(VCE=13.7,VEB=.24,Ic_A=float(row[1]),beta_at_this_test=float(row[1]/row[2]))
    wiring = "Vfix c 0 -2\nVtest b 0 -.24\nXdevice c b 0 ice icb ieb p176_v3 ce=0 cb=0 eb=0"
    data = run(lab, "beta", wiring, "i(Vfix) i(Vtest)", "dc Vtest -.18 -.4 -.001")
    row = data[np.argmin(abs(data[:,1]-.5))]
    summary["beta_check"] = dict(VCE=2,Ic_A=float(row[1]),beta_at_this_test=float(row[1]/row[2]))
    assert 29.5 <= summary["base_emitter_short"]["first_V_at_330mA"] <= 30.7
    assert .44 <= summary["forward_anchor"]["Ic_A"] <= .56
    emitter_open = summary["emitter_open_1T"]
    assert emitter_open["30"]["total_A"] <= .0031
    assert emitter_open["45"]["C_B_branch_A"] > emitter_open["40"]["C_B_branch_A"] > 0
    for row in rows:
        row.setdefault("EB_branch_A", 0.0)
    write_csv(lab.out/"junction-sweeps.csv", rows)
    (lab.out/"junction-fixtures.json").write_text(json.dumps(summary, indent=2)+"\n")
    print(json.dumps(summary,indent=2))


if __name__ == "__main__":
    main()
