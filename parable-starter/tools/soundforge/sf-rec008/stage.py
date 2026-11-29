"""Add the circuit experiment to scratch copies of the exact PR104 build sources."""
from pathlib import Path

HERE = Path(__file__).resolve().parent


def one(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Frozen source anchor differs: ' + old)
    return text.replace(old, new)


def stage(dest):
    header = dest / 'klon_graybox.h'
    text = one(header.read_text(), '    int latency()', '''    float processCircuit(float, const KlonStructure&, KlonFir&) noexcept;
    float processCircuitProfile(float, const KlonStructure&, KlonFir&, KlonProfile&) noexcept;
    int latency()''')
    text = one(text, '    template<bool Profile> float mirrored(', '''    template<bool Profile> float circuit(float, const KlonStructure&, KlonFir&, KlonProfile*) noexcept;
    template<bool Profile> float tickCircuit(float, const KlonStructure&, KlonProfile*) noexcept;
    template<bool Profile> float mirrored(''')
    header.write_text(text)

    structured = dest / 'structured.cpp'
    text = structured.read_text()
    start = text.index('template<bool Profile>\nfloat KlonGraybox::mirrored(')
    fir = text[start:text.rindex('} // namespace soundforge')]
    fir = fir.replace('::mirrored(', '::circuit(').replace('tickStructured<', 'tickCircuit<')
    fir = fir.replace('::processFir(', '::processCircuit(').replace('::processFirProfile(', '::processCircuitProfile(')
    fir = fir.replace('return mirrored<', 'return circuit<')

    # Keep one source for all electrical equations. The optimized tick no
    # longer needs the open Clip values, the materialized Nodes or u array.
    source = (dest / 'structure.cpp').read_text()
    a = source.index('KlonStructure::Open KlonStructure::open(')
    b = source.index('KlonStructure::Nodes KlonStructure::solve(', a)
    c = source.index('void KlonStructure::advance(', b)
    opened, solve = source[a:b], source[b:c]
    opened = one(opened, 'KlonStructure::Open KlonStructure::open(const State& z) const noexcept {',
                 'KlonStructure::Open KlonStructure::openCircuit(const State& z) const noexcept {')
    a = opened.index('    const float h =')
    opened = opened[:a] + '    return {buffer,pre,upper,wiper,drive,post,0.f,0.f};\n}\n\n'

    solve = solve[solve.index('    const float post ='):solve.index('    return {')]
    # In the frozen solver, feedback is rounded to binary32 when Nodes is
    # returned. Preserve that boundary before subtracting DriveMinus: GCC
    # may otherwise fuse the opposite product in the feedback dot.
    solve = one(solve, '    const float fb = ', '    const volatile float fb = ')
    advance = source[source.index('    const std::array<float, 16> u{', c):source.index('    for (unsigned i=', c)]
    a = advance.index('        v.buffer')
    b = advance.index('\n    };', a)
    voltage = ' '.join(advance[a:b].split()).split(', ')
    voltage = [term.replace('v.', '')
               .replace('drivePlus', 'dp').replace('driveMinus', 'dm').replace('driveOut', 'drive')
               .replace('feedback', 'fb').replace('ff1', 'ff').replace('level', 'top')
               for term in voltage]
    voltage = [term.replace('buffer', 'o.buffer') for term in voltage]
    assert len(voltage) == 16
    step = '''bool KlonStructure::stepCircuit(State& z, const Open& o, float clip,
                                float rail, bool onRail, float& output) const noexcept {
''' + solve + '''    // All named terminal values above are from the previous histories.
    // Each recurrence below reads only its own old history.
    const auto update = [&](auto index, float voltage) {
        constexpr unsigned i = decltype(index)::value;
        const float candidate = uScale[i]*voltage + zScale[i]*z[i];
        if (!(std::abs(candidate) < 96)) return false;
        z[i] = candidate;
        return true;
    };
'''
    step += ''.join('    if (!update(std::integral_constant<unsigned, {}>{{}}, {})) return false;\n'
                    .format(i, term) for i, term in enumerate(voltage))
    step += '    z[16] = z[17] = z[18] = 0;\n    output = jack;\n    return true;\n}\n\n'
    structured.write_text(text + '\nnamespace soundforge {\n' + opened + step
                          + (HERE / 'tick.inc').read_text() + '\n' + fir + '}\n')

    header = dest / 'structure.h'
    header.write_text(one(header.read_text(), '    float resistance', '''    Open openCircuit(const State&) const noexcept;
    bool stepCircuit(State&, const Open&, float clip, float rail, bool onRail, float& output) const noexcept;
    float resistance'''))

    live = dest / 'live.cpp'
    text = live.read_text()
    start = text.index('            const auto& net =')
    end = text.index('            const float y =', start)
    text = text[:start] + '''            const auto& net = networks[selectedGain];
            if constexpr (Mode == fast) raw = effect.processCircuit(x, net, fir);
            else if constexpr (Mode == structuredProfile)
                raw = sampled ? effect.processCircuitProfile(x, net, fir, scope)
                              : effect.processCircuit(x, net, fir);
            else if constexpr (Mode == profile)
                raw = sampled ? effect.processFirProfile(x, net, fir, scope)
                              : effect.processFir(x, net, fir);
            else raw = effect.processFir(x, net, fir);
''' + text[end:]
    text = one(text, '    soundforge::KlonGraybox comparison;', '    soundforge::KlonGraybox comparison;\n    soundforge::KlonFir referenceFir;')
    text = one(text, '            comparison = presets[g];\n            fir.reset();',
               '            comparison = presets[g];\n            fir.reset();\n            referenceFir.reset();')
    text = one(text, 'const double a = presets[g].processStructured(x, networks[g]);',
               'const double a = presets[g].processFir(x, networks[g], referenceFir);')
    text = one(text, 'const double b = comparison.processFir(x, networks[g], fir);',
               'const double b = comparison.processCircuit(x, networks[g], fir);')
    live.write_text(text)
