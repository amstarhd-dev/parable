"""Append the FIR experiment while inheriting PR102's structured kernel and bench."""
from pathlib import Path

HERE = Path(__file__).resolve().parent


def stage(prior_bench, source, prior004, prior005, dest):
    from variant import one

    prior_bench(source, prior004, prior005, dest)
    (dest / 'fir_history.h').write_bytes((HERE / 'fir_history.h').read_bytes())
    header = dest / 'klon_graybox.h'
    text = one(header.read_text(), '#include "structure.h"',
               '#include "structure.h"\n#include "fir_history.h"')
    text = one(text, '    int latency()', '''    float processFir(float, const KlonStructure&, KlonFir&) noexcept;
    float processFirProfile(float, const KlonStructure&, KlonFir&, KlonProfile&) noexcept;
    int latency()''')
    text = one(text, '    template<bool Profile> float structured(',
               '    template<bool Profile> float mirrored(float, const KlonStructure&, KlonFir&, KlonProfile*) noexcept;\n'
               '    template<bool Profile> float structured(')
    text = one(text, 'private:\n    static constexpr int states',
               'private:\n    friend struct KlonFirTest;\n    static constexpr int states')
    header.write_text(text)

    structured = dest / 'structured.cpp'
    with structured.open('a') as output:
        output.write((HERE / 'mirrored.inc').read_text())

    live = dest / 'live.cpp'
    text = one(live.read_text(), 'soundforge::KlonStructure networks[3];',
               'soundforge::KlonStructure networks[3];\nsoundforge::KlonFir fir;')
    text = one(text, '    presets[selectedGain].reset();', '    presets[selectedGain].reset();\n    fir.reset();')
    a = text.index('            const auto& net =')
    b = text.index('            const float y =', a)
    text = text[:a] + '''            const auto& net = networks[selectedGain];
            if constexpr (Mode == fast) raw = effect.processFir(x, net, fir);
            else if constexpr (Mode == structuredProfile)
                raw = sampled ? effect.processFirProfile(x, net, fir, scope)
                              : effect.processFir(x, net, fir);
            else if constexpr (Mode == profile)
                raw = sampled ? effect.processStructuredProfile(x, net, scope)
                              : effect.processStructured(x, net);
            else raw = effect.processStructured(x, net);
''' + text[b:]
    text = one(text, '            comparison = presets[g];', '            comparison = presets[g];\n            fir.reset();')
    text = one(text, 'const double a = presets[g].processFast(x);',
               'const double a = presets[g].processStructured(x, networks[g]);')
    text = one(text, 'const double b = comparison.processStructured(x, networks[g]);',
               'const double b = comparison.processFir(x, networks[g], fir);')
    live.write_text(text)
