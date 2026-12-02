"""Build loaded BJT port maps and fit small-signal coupling from the frozen sweep."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
from scipy.optimize import brentq, least_squares, root

HERE = Path(__file__).resolve().parent
VT = .0258649258
# Supply, collector resistor, collector-to-base resistor, base-to-emitter
# resistor, emitter resistor, source resistance, and parallel AC load.
STAGES = {
    "q3": (7.5857044, 22000, 470000, 120000, 330, 4700),
    "q4": (9., 22000, 1000000, 220000, 680, 14500),
    "q8": (9., 10000, 680000, 150000, 2200, 18000),
    "q5": (9., 10000, 470000, 180000, 10000, 19000),
}
NOMINAL = {
    "q3": (.689294516, 3.281301892, .064566038),
    "q4": (.783250865, 4.002738016, .154460825),
    "q8": (1.544080717, 4.909457143, .899919428),
    "q5": (2.454632255, 7.171315571, 1.831579114),
}
RECTIFIER_CONTROL = np.array([0, 2, 4, 6, 7.5, 8.25, 8.625, 8.8125, 8.90625,
                             8.953125, 8.9765625, 8.98828125, 9.])
RECTIFIER_DRIVE = np.arange(-192, 1)/32
RECTIFIER_RESISTANCE = (10000, 230, 3500)


def transistor(vbe, vbc, pnp=False):
    """Positive convention for PNP, in microamps."""
    sat, beta, reverse, early, knee = (8e-9, 120, 3, 45, 20000) if pnp else (
        6e-9, 600, 4, 80, 30000)
    ef = sat*np.exp(np.clip(vbe/VT, -40, 46))
    er = sat*np.exp(np.clip(vbc/VT, -40, 46))
    scale = 2*(1-vbc/early)/(1+np.sqrt(1+4*ef/knee))
    transport = (ef-er)*scale
    return transport, (ef-sat)/beta, (er-sat)/reverse


def currents(stage, b, c, e, load):
    supply, rc, rb, rf, re, _ = STAGES[stage]
    _, c0, _ = NOMINAL[stage]
    ic, ifb, irb = transistor(b-e, b-c)
    top = supply if stage=="q5" else c
    bottom = 0 if stage=="q5" else e
    base_current = (b-top)*1e6/rb + (b-bottom)*1e6/rf + ifb + irb
    collector_current = ((c-supply)*1e6/rc + (c-c0)*load + ic - irb
                         + ((c-b)*1e6/rb if stage!="q5" else 0))
    emitter_current = e*1e6/re - ic - ifb + ((e-b)*1e6/rf if stage!="q5" else 0)
    return base_current, collector_current, emitter_current


def point(stage, u, load, guess, source_r=None):
    b0, c0, e0 = NOMINAL[stage]
    rd = STAGES[stage][-1] if source_r is None else source_r
    def residual(state):
        b, c, e = state
        ib, ic, ie = currents(stage,b,c,e,load)
        return np.array((b-b0-u+rd*ib*1e-6, ic*.001, ie*.001))
    solution = root(residual, guess, tol=2e-10)
    if max(abs(residual(solution.x))) > 1e-7:
        solution = least_squares(residual, guess, xtol=1e-13, ftol=1e-13, gtol=1e-13)
    if max(abs(residual(solution.x))) > 1e-7:
        raise ValueError((stage, u, solution.x, residual(solution.x)))
    b,c,e = solution.x
    ib,_,_ = currents(stage,b,c,e,load)
    return solution.x, np.array((c-c0, e-e0, ib))


def port_map(stage, load, axis, source_r=None):
    result = np.empty((len(axis),3))
    center = np.searchsorted(axis, 0)
    for indices in (range(center,len(axis)), range(center-1,-1,-1)):
        guess = NOMINAL[stage]
        for i in indices:
            guess, result[i] = point(stage, axis[i], load, guess, source_r)
    return result-result[center]


def fit_linear(rows):
    low = {n:{float(r["frequency_hz"]): complex(float(r["h1_v_rms"])
                    * np.exp(1j*np.deg2rad(float(r["h1_phase_deg"])))) for r in rows
                if r["node"]==n and float(r["input_v_rms"])==.0001}
           for n in ("fet_d","distance","q3c","q4c","q5c","q5e","q8c")}
    f = np.array(sorted(low["distance"]))
    reference = np.array([low["distance"][x]/low["fet_d"][x] for x in f])
    def buffer(parameters):
        gain, hi = parameters
        s = 1j*f
        return gain*s/(s+hi)
    p = least_squares(lambda p: (buffer(p)-reference).view(float), (.975,20),
                      bounds=((.8,1),(1.1,100))).x
    gains = {stage:abs(low[node][997.]/low[prev][997.]) for stage,node,prev in (
        ("q3","q3c","distance"),("q4","q4c","q3c"),("q8","q8c","q4c"),("q5","q5c","q4c"))}
    return p, gains, float(max(abs(buffer(p)-reference))), low


def rectifier(resistance, control):
    # Parameterize by Veb, solve emitter resistor DC, then invert the
    # open-circuit drive voltage of the coupling-capacitor Thevenin port.
    veb = np.arange(-.60, .801, .0005)
    emitter = np.full(len(veb),9.)
    def kcl(e):
        base = e-veb
        ic, ib, _ = transistor(veb,control-base,True)
        return (9-e)/39*1e6-ic-ib
    for _ in range(80):
        e0 = kcl(emitter)
        slope = (kcl(emitter+1e-5)-e0)/1e-5
        step = np.clip(e0/slope, -.35,.35)
        emitter-=step
        if max(abs(step))<1e-9: break
    if max(abs(kcl(emitter)))>1e-3:
        raise ValueError(("rectifier",control))
    base = emitter-veb
    ic, i_f, i_r = transistor(veb,control-base,True)
    drive = (base-9)-resistance*1e-6*(i_f+i_r+(9-base)*1e6/47000)
    _, unique = np.unique(drive,return_index=True)
    b = np.interp(RECTIFIER_DRIVE,drive[unique],base[unique]-9)
    current = np.interp(RECTIFIER_DRIVE,drive[unique],ic[unique])
    return np.c_[np.clip(b,-8,8),np.clip(current,-24000,24000)]


def gate_table():
    # Solve Rg and two gate diodes at vds=0. The separate Q9 shunt
    # law handles signal-dependent IDS. Retain R9 bias motion in DSP.
    result = []
    for delta in np.linspace(0, 3.5, 113):
        def kcl(v):
            return v+2e-8*np.expm1(np.clip(v/VT,-40,45))-delta
        result.append(brentq(kcl,-.001,max(delta,.001)))
    return np.array(result)


def cpp_float(v):
    f = f"{v:.10g}"
    return f + (".0" if "." not in f and "e" not in f else "")+"f"


def floats(out, name, values):
    flat = np.ravel(values)
    out.write(f"inline constexpr float {name}[{len(flat)}] = {{\n")
    for begin in range(0,len(flat),8):
        out.write("    "+", ".join(map(cpp_float,flat[begin:begin+8]))+",\n")
    out.write("};\n")


def integers(out, name, values):
    flat = np.ravel(values)
    out.write(f"inline constexpr short {name}[{len(flat)}] = {{\n")
    for begin in range(0,len(flat),12):
        out.write("    "+", ".join(str(int(v)) for v in flat[begin:begin+12])+",\n")
    out.write("};\n")


def generate(sweep, header, report):
    with sweep.open() as stream:
        rows = list(csv.DictReader(stream))
    params, measured, fit_error, low = fit_linear(rows)
    axes = {
        "q3": np.r_[np.linspace(-2,-.064,65)[:-1], np.linspace(-.064,.064,129),
                     np.linspace(.064,2,65)[1:]],
        "q4": np.linspace(-3.,3.,385),
        "q8": np.linspace(-4.,4.,513),
        "q5": np.linspace(-4.,4.,513),
    }
    results = {}
    with header.open("w") as out:
        out.write("// Generated by reduction/fit.py from the stock netlist and sweep.\n")
        out.write("#pragma once\nnamespace m62v_ports {\n")
        for i,key in enumerate(("bufferGain","bufferHighpassHz")):
            out.write(f"inline constexpr float {key} = {cpp_float(params[i])};\n")
        high_freqs = np.array([f for f in sorted(low["q3c"]) if f>=1500])
        phase = np.angle([-low["q3c"][f]/low["distance"][f] for f in high_freqs])
        phase_fits = []
        for rate in (48000,96000,192000):
            tangent = np.tan(np.pi*high_freqs/rate)
            d = least_squares(lambda d: -2*np.arctan(d[0]*tangent)-phase, [.2],
                              bounds=(.01,.95)).x[0]
            phase_fits.append((1-d)/(1+d))
        floats(out,"q3Phase",phase_fits)
        input_load = float(.0001/abs(low["fet_d"][997.]))
        out.write(f"inline constexpr float inputLoad = {cpp_float(input_load)};\n")
        for stage, axis in axes.items():
            target = measured[stage]
            # Q4 and Q8 measurements are relative to the already
            # loaded upstream collector. Fit stage slope at that port,
            # then insert the driving stage impedance in the shipped map.
            measured_source = 0 if stage in ("q4","q8") else None
            def gain(load, source_r=measured_source):
                y0 = point(stage,-1e-5,load,NOMINAL[stage],source_r)[1][0]
                y1 = point(stage,+1e-5,load,NOMINAL[stage],source_r)[1][0]
                return abs(y1-y0)/2e-5
            g0 = gain(0)
            load = brentq(lambda n: gain(n)-target, 0, 1500) if g0>target else 0.
            y = port_map(stage,load,axis)
            floats(out, stage, y if stage=="q5" else y[:,[0,2]])
            if stage=="q8":
                # Bench-only ideal Q4 drive matches the SPICE port-clamp probe.
                floats(out,"q8Forced",port_map(stage,load,axis,source_r=0)[:,[0,2]])
            results[stage] = dict(measured_gain=target, fitted_gain=gain(load),
                                  isolated_gain=g0, effective_load_micro_siemens=load,
                                  axis_min_v=axis[0],axis_max_v=axis[-1])
            if stage in ("q4","q5","q8"):
                rd=STAGES[stage][-1]
                i0=point(stage,-1e-5,load,NOMINAL[stage])[1][2]
                i1=point(stage,+1e-5,load,NOMINAL[stage])[1][2]
                drive_gain=1/(1-rd*1e-6*(i1-i0)/2e-5)
                out.write(f"inline constexpr float {stage}SourceGain = {cpp_float(drive_gain)};\n")
                out.write(f"inline constexpr float {stage}Resistance = {cpp_float(rd)};\n")
                results[stage].update(driver_resistance_ohms=rd, driver_gain=drive_gain,
                                      effective_loaded_gain=gain(load,rd)*drive_gain)
        for i,resistance in enumerate(RECTIFIER_RESISTANCE):
            table = np.array([rectifier(resistance,c) for c in RECTIFIER_CONTROL])
            # Base deviation at 1/2048 V, collector current at 1 µA.
            table[:,:,0] *= 2048
            integers(out,f"detector{i}",np.rint(table).astype(np.int16))
        floats(out,"gate",gate_table())
        out.write("}\n")
    report.write_text(json.dumps(dict(buffer_gain=params[0],buffer_hp_hz=params[1],
        buffer_max_complex_residual=fit_error,q3_phase_coefficients=phase_fits,
        input_series_loading=input_load,rectifier_resistance=RECTIFIER_RESISTANCE,
        gain_stages=results),indent=2)+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("sweep",type=Path)
    p.add_argument("header",type=Path)
    p.add_argument("receipt",type=Path)
    a=p.parse_args()
    generate(a.sweep,a.header,a.receipt)
