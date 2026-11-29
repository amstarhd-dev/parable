"""Extend the PR100 build-only header. Frozen DSP and ordered code remain intact."""
import sys
from pathlib import Path

def stage(candidate, prior, dest):
    sys.path.insert(0, str(prior))
    import variant
    variant.stage(candidate, dest)
    header = dest / 'klon_graybox.h'
    h = header.read_text()
    h = variant.one(h, '#include <cstddef>', '#include <cstddef>\n#include "structure.h"')
    h = variant.one(h, '    int latency()', '''    float processOrderedProfile(float, KlonProfile&) noexcept;
    float processStructured(float, const KlonStructure&) noexcept;
    float processStructuredProfile(float, const KlonStructure&, KlonProfile&) noexcept;
    // Maximum absolute error of scaled basis responses and relative port resistance.
    std::array<double, 2> auditStructure(const KlonStructure&) const noexcept;
    int latency()''')
    h = variant.one(h, '    float tickFast(float) noexcept;', '''    float tickFast(float) noexcept;
    float tickOrderedProfile(float, KlonProfile&) noexcept;
    template<bool Profile> float structured(float, const KlonStructure&, KlonProfile*) noexcept;
    template<bool Profile> float tickStructured(float, const KlonStructure&, KlonProfile*) noexcept;''')
    header.write_text(h)
    variants = dest / 'variants.cpp'
    v = variants.read_text()
    trace = v[v.index('float KlonGraybox::tickProfile('):v.rfind('}')]
    a, b = trace.index('    Equation next{};'), trace.index('    s_ = next;')
    trace = (trace[:a] + variant.GROUP + trace[b:]).replace(
        'tickProfile(', 'tickOrderedProfile(').replace('processProfile(', 'processOrderedProfile(')
    variants.write_text(v[:v.rfind('}')] + trace + '\n}\n')
    source = (candidate / 'klon_graybox.cpp').read_text()
    p = source[source.index('float KlonGraybox::process('):source.index('std::array<double, 6> KlonGraybox::smallSignal(')]
    p = variant.one(p, 'float KlonGraybox::process(float input) noexcept {',
                    'template<bool Profile> float KlonGraybox::structured(float input, const KlonStructure& network, KlonProfile* scope) noexcept {')
    p = variant.one(p, 'result = tick(input);', 'result = tickStructured<Profile>(input, network, scope);')
    p = variant.one(p, '            unsigned read = upIndex_;',
                    '            unsigned upStart = 0;\n'
                    '            if constexpr (Profile) upStart = scope->clock();\n'
                    '            unsigned read = upIndex_;')
    p = variant.one(p, '            down_[downIndex_] = tick(2 * x);',
                    '            if constexpr (Profile) { scope->cycles[KlonProfile::up] += scope->clock()-upStart; ++scope->pairs; }\n'
                    '            down_[downIndex_] = tickStructured<Profile>(2 * x, network, scope);')
    p = variant.one(p, '                read = downIndex_;',
                    '                unsigned downStart = 0;\n'
                    '                if constexpr (Profile) downStart = scope->clock();\n'
                    '                read = downIndex_;')
    p = variant.one(p, '                    read = (read + 1) % down_.size();\n                }',
                    '                    read = (read + 1) % down_.size();\n                }\n'
                    '                if constexpr (Profile) { scope->cycles[KlonProfile::down] += scope->clock()-downStart; ++scope->pairs; }')
    (dest / 'structured.cpp').write_text((Path(__file__).resolve().parent / 'structured_body.inc').read_text() + '\n' + p + '\n}\n')

if __name__ == '__main__':
    stage(*(Path(x).resolve() for x in sys.argv[1:]))
