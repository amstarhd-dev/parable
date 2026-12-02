"""Compile the nominal M62V netlist into a sparse nodal solver for one sample rate."""
import argparse
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.optimize import root

HERE = Path(__file__).resolve().parent
VT = 0.0258649258


def read_network():
    resistors = [("mic", "0", 47000.), ("aux", "0", 47000.)]
    capacitors = []
    bjts = []
    for line in (HERE / "m62v.cir").read_text().splitlines():
        if not line or line.startswith(("*", ".")):
            continue
        name, *fields = line.split()
        kind = name[0].upper()
        if kind in "RC":
            p, n, token = fields
            suffixes = (("Meg", 1e6), ("k", 1e3), ("u", 1e-6), ("n", 1e-9), ("p", 1e-12))
            value = next((float(token[:-len(unit)])*scale for unit, scale in suffixes
                          if token.endswith(unit)), None)
            if value is None:
                value = 150. if token == "{source_ohms}" else float(token)
            (resistors if kind == "R" else capacitors).append((p, n, value))
        elif kind == "Q":
            c, b, e, model = fields
            bjts.append((c, b, e, model == "P593"))
            cje, cjc = (15e-12, 6e-12) if model == "P593" else (12e-12, 4e-12)
            capacitors.extend(((b, e, cje), (b, c, cjc)))
        elif kind == "J":
            d, g, s, _ = fields
            jfet = (d+"_int", g, s+"_int")
            resistors.extend(((d, jfet[0], 10.), (s, jfet[2], 10.)))
            capacitors.extend(((g, jfet[0], 4e-12), (g, jfet[2], 5e-12)))
        elif name != "Vbattery":
            raise ValueError(line)
    return resistors, capacitors, bjts, jfet


def dc_point(nodes, resistors, bjts, jfet):
    # Start near the independently recorded ngspice DC point.
    guess = dict(fet_d=5.95, fet_s=5.95, fet_d_int=5.95, fet_s_int=5.95, b=7.58,
                 q1b=3.05, q12c=6.27, q2b=2.51, q2e=1.87, q3b=.689, q3c=3.28,
                 q3e=.065, q4b=.783, q4c=4.00, q4e=.154, q8b=1.544, q8c=4.909,
                 q8e=.9, q5b=2.455, q5c=7.17, q5e=1.83, q6b=9, q7b=9, q6e=9, q7e=9)

    def currents(x):
        v = dict(zip(nodes, x))
        v.update({"a": 9., "0": 0., "src": 0.})
        i = defaultdict(float)

        def branch(p, n, current):
            i[p] += current
            i[n] -= current

        for p, n, resistance in resistors:
            branch(p, n, (v[p]-v[n])/resistance)
        for c, b, e, pnp in bjts:
            sign, sat, bf, br, va, ik = (-1, 8e-15, 120, 3, 45, .02) if pnp else (
                1, 6e-15, 600, 4, 80, .03)
            be, bc = sign*(v[b]-v[e]), sign*(v[b]-v[c])
            forward, reverse = sat*np.expm1(np.clip(np.array([be, bc])/VT, -40, 48))
            q = .5*(1+np.sqrt(1+4*max(forward, 0)/ik))
            branch(c, e, sign*(forward-reverse)*(1-bc/va)/q)
            branch(b, e, sign*forward/bf)
            branch(b, c, sign*reverse/br)
        d, g, s = jfet
        low, high = sorted((s, d), key=v.get)
        vd = v[high]-v[low]
        over = max(v[g]-v[low]+2, 0.)
        triode = min(over, vd)
        branch(high, low, .001*(1+.005*vd)*triode*(2*over-triode))
        for n in (d, s):
            branch(g, n, 1e-14*np.expm1(np.clip((v[g]-v[n])/VT, -40, 48)))
        return np.array([i[n] for n in nodes])*1e6

    result = root(currents, [guess.get(n, 0.) for n in nodes], tol=1e-11)
    if np.max(abs(currents(result.x))) > 1e-6:
        raise ValueError(result.message)
    return result.x


def generate(rate, integration="trap"):
    resistors, capacitors, bjts, jfet = read_network()
    fixed = ("0", "a", "src")
    passive = resistors + capacitors
    nodes = sorted({node for p, n, _ in passive for node in (p, n)} - set(fixed))
    dc = dict(zip(nodes, dc_point(nodes, resistors, bjts, jfet)))
    groups = [set((p, n)) for p, n, _ in passive]
    groups += [set(t[:3]) for t in bjts] + [set(jfet)]
    graph = {node: set().union(*(g for g in groups if node in g)) - set(fixed) - {node}
             for node in nodes}
    remaining = set(nodes)
    ordered = []
    while remaining:
        pivot = min(remaining, key=lambda n: (len(graph[n] & remaining), n))
        remaining.remove(pivot)
        for n in graph[pivot] & remaining:
            graph[n].update(graph[pivot] & remaining - {n})
        ordered.append(pivot)

    index = {n: i for i, n in enumerate(ordered)}
    size = len(index)
    slots = [(index[n], index[m]) for n in ordered for m in sorted(graph[n] | {n})]
    # Chordal fill is symmetric even though the device Jacobian is directed.
    slots = sorted(set(slots) | {(j, i) for i, j in slots})
    slot = {key: i for i, key in enumerate(slots)}
    conductance = defaultdict(float)
    cap_scale = (2 if integration == "trap" else 1.5) * rate * 1e6
    lines = []
    emit = lines.append

    def lit(val):
        return f"T({val:.15g})"

    def volts(node):
        if node in fixed:
            return {"0": "T(0)", "a": "T(9)", "src": "source"}[node]
        return f"v[{index[node]}]"

    def pair(p, n):
        return f"({volts(p)} - {volts(n)})"

    def add_rhs(p, n, expr):
        if p in index:
            emit(f"    r[{index[p]}] -= {expr};")
        if n in index:
            emit(f"    r[{index[n]}] += {expr};")

    def stamp(p, n, gradients):
        for row, sign in ((p, "+="), (n, "-=")):
            if row not in index:
                continue
            for column, expr in gradients.items():
                if column in index:
                    emit(f"    if constexpr (Jacobian) m[{slot[index[row], index[column]]}] {sign} {expr};")

    def conduct(p, n, g):
        for row, a in ((p, 1), (n, -1)):
            for col, b in ((p, 1), (n, -1)):
                if row in index and col in index:
                    conductance[index[row], index[col]] += a*b*g

    for p, n, resistance in resistors:
        conduct(p, n, 1e6/resistance)
    for p, n, capacitance in capacitors:
        conduct(p, n, cap_scale*capacitance)

    emit("// Generated by generate.py from m62v.cir.")
    emit(f"static constexpr unsigned Rate = {rate};")
    emit(f"static constexpr unsigned Nodes = {size}, Capacitors = {len(capacitors)};")
    emit(f"static constexpr unsigned Matrix = {len(slots)};")
    emit("static constexpr T Initial[Nodes] = {" + ", ".join(lit(dc[n]) for n in ordered) + "};")
    emit("static constexpr T Passive[Matrix] = {")
    for i in range(0, len(slots), 8):
        emit("    " + ", ".join(lit(conductance[s]) for s in slots[i:i+8]) + ",")
    emit("};")
    for node in ("aux", "mic", "control", "q4c", "q8c"):
        emit(f"static constexpr unsigned {node.upper()} = {index[node]};")
    emit("template <bool Jacobian>")
    emit("void stampSystem(T source, T* m, T* r) const {")
    emit("    if constexpr (Jacobian)")
    emit("        for (unsigned i = 0; i < Matrix; ++i) m[i] = Passive[i];")
    emit("    for (unsigned i = 0; i < Nodes; ++i) r[i] = T(0);")
    for i, (p, n, resistance) in enumerate(resistors):
        emit(f"    const T ir{i} = {lit(1e6/resistance)} * {pair(p, n)};")
        add_rhs(p, n, f"ir{i}")
    for i, (p, n, capacitance) in enumerate(capacitors):
        if p in index or n in index:
            emit(f"    const T ic{i} = {lit(cap_scale*capacitance)} * ({pair(p, n)} - cv[{i}]) - ci[{i}];")
            add_rhs(p, n, f"ic{i}")
    for i, (c, b, e, pnp) in enumerate(bjts):
        name = f"q{i}"
        emit(f"    const auto {name} = bjt<{str(pnp).lower()}>({pair(b, e)}, {pair(b, c)});")
        add_rhs(c, e, name+".it")
        add_rhs(b, e, name+".ibe")
        add_rhs(b, c, name+".ibc")
        stamp(c, e, {b: f"({name}.de + {name}.dc)", e: f"-{name}.de", c: f"-{name}.dc"})
        stamp(b, e, {b: name+".gbe", e: "-"+name+".gbe"})
        stamp(b, c, {b: name+".gbc", c: "-"+name+".gbc"})
    d, g, s = jfet
    emit(f"    const auto j = fet({pair(d, s)}, {pair(g, s)}, {pair(g, d)});")
    add_rhs(d, s, "j.ids")
    add_rhs(g, d, "j.igd")
    add_rhs(g, s, "j.igs")
    stamp(d, s, {d: "j.dd", s: "j.ds", g: "j.dg"})
    stamp(g, d, {g: "j.ggd", d: "-j.ggd"})
    stamp(g, s, {g: "j.ggs", s: "-j.ggs"})
    emit("}")

    def at(i, j):
        return f"m[{slot[i, j]}]"

    emit("static void factor(T* m) {")
    for i in range(size):
        upper = [k for k in range(i+1, size) if (i, k) in slot]
        emit(f"    {at(i, i)} = T(1) / {at(i, i)};")
        for j in upper:
            emit(f"    {at(j, i)} *= {at(i, i)};")
            for k in upper:
                emit(f"    {at(j, k)} -= {at(j, i)} * {at(i, k)};")
    emit("}")
    emit("static void solve(const T* m, T* r) {")
    for i in range(size):
        for j in range(i+1, size):
            if (i, j) in slot:
                emit(f"    r[{j}] -= {at(j, i)} * r[{i}];")
    for i in reversed(range(size)):
        for j in range(i+1, size):
            if (i, j) in slot:
                emit(f"    r[{i}] -= {at(i, j)} * r[{j}];")
        emit(f"    r[{i}] *= {at(i, i)};")
    emit("}")
    emit("void updateCaps(T source, bool reset) {")
    emit("    (void)source;")
    for i, (p, n, capacitance) in enumerate(capacitors):
        emit(f"    const T cap{i} = {pair(p, n)};")
        # BDF2 stores C*fs/2 times the previous voltage displacement.
        # Trapezoidal integration stores the previous entire capacitor current.
        scale = cap_scale if integration == "trap" else cap_scale/3
        history = f" - ci[{i}]" if integration == "trap" else ""
        emit(f"    ci[{i}] = reset ? T(0) : {lit(scale*capacitance)} * (cap{i} - cv[{i}]){history};")
        emit(f"    cv[{i}] = cap{i};")
    emit("}")
    emit("static T limitJunctionStep(const T* r) {")
    emit("    T step = T(0);")
    pairs = [(b, e) for c,b,e,_ in bjts] + [(b,c) for c,b,e,_ in bjts] + [(g,s),(g,d)]
    for p, n in pairs:
        emit(f"    step = maximum(step, absolute(r[{index[p]}] - r[{index[n]}]));")
    emit("    return step;")
    emit("}")
    emit("T forwardJunctionStep(const T* r) const {")
    emit("    T step = T(0);")
    oriented = [(b, e, pnp) for c,b,e,pnp in bjts] + [(b,c,pnp) for c,b,e,pnp in bjts]
    oriented += [(g, s, False), (g, d, False)]
    for p, n, pnp in oriented:
        p, n = (n, p) if pnp else (p, n)
        delta = f"r[{index[p]}] - r[{index[n]}]"
        emit(f"    if ({pair(p, n)} + ({delta}) > T(.5))")
        emit(f"        step = maximum(step, {delta});")
    emit("    return step;")
    emit("}")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rate", type=int, choices=(48000, 96000, 192000, 384000))
    parser.add_argument("output", type=Path)
    parser.add_argument("--integration", choices=("trap", "bdf2"), default="trap")
    args = parser.parse_args()
    args.output.write_text(generate(args.rate, args.integration))
