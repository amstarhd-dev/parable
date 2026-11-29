"""Stage separate methods while keeping the archived baseline implementation byte-identical."""
from pathlib import Path

PROFILE = """struct KlonProfile {
    enum Section { up, down, matrix, diode, rail, count };
    unsigned cycles[count]{};
    unsigned pairs = 0;
    static unsigned clock() noexcept {
#if defined(__arm__)
        return *reinterpret_cast<volatile unsigned*>(0xe0001004);
#else
        return 0;
#endif
    }
    template<class F> auto measure(Section section, F action) noexcept {
        const unsigned begin = clock();
        auto result = action();
        cycles[section] += clock() - begin;
        ++pairs;
        return result;
    }
};
"""

GROUP = """    Equation next;
    for (int k = 0; k < states; k += 4) {
        const auto& a = mode->response[k];
        const auto& b = mode->response[k + 1];
        const auto& c = mode->response[k + 2];
        const auto& d = mode->response[k + 3];
        float w = 0, x = 0, y = 0, z = 0;
        for (int j = 0; j < Inputs; ++j) {
            const float input = s_[j];
            w += a[j] * input;
            x += b[j] * input;
            y += c[j] * input;
            z += d[j] * input;
        }
        if (!(std::abs(w) < 96 && std::abs(x) < 96 &&
              std::abs(y) < 96 && std::abs(z) < 96)) return fail();
        next[k] = w;
        next[k + 1] = x;
        next[k + 2] = y;
        next[k + 3] = z;
    }
    // The reference's tail columns are zero after the state update.
    next[Guitar] = next[Diode] = next[Rail] = 0;
"""


def one(text, old, new):
    if text.count(old) != 1:
        raise RuntimeError("Frozen source anchor differs: " + old)
    return text.replace(old, new)


def stage(source, destination):
    h = (source / 'klon_graybox.h').read_text()
    cpp = (source / 'klon_graybox.cpp').read_bytes()
    (destination / 'klon_graybox.cpp').write_bytes(cpp)
    h = one(h, 'namespace soundforge {', 'namespace soundforge {\n\n' + PROFILE)
    h = one(h, '    int latency()', '    float processFast(float) noexcept;\n'
            '    float processProfile(float, KlonProfile&) noexcept;\n    int latency()')
    h = one(h, '    float tick(float input) noexcept;',
            '    float tick(float input) noexcept;\n    float tickFast(float) noexcept;\n'
            '    float tickProfile(float, KlonProfile&) noexcept;')
    (destination / 'klon_graybox.h').write_text(h)
    text = cpp.decode()
    tick_ix = text.index('float KlonGraybox::tick(')
    process_ix = text.index('float KlonGraybox::process(')
    end = text.index('std::array<double, 6> KlonGraybox::smallSignal(')
    tick, process = text[tick_ix:process_ix], text[process_ix:end]

    fast_tick = one(tick, '::tick(', '::tickFast(')
    start_state, finish_state = fast_tick.index('    Equation next{};'), fast_tick.index('    s_ = next;')
    fast_tick = fast_tick[:start_state] + GROUP + fast_tick[finish_state:]
    fast_process = one(process, '::process(', '::processFast(').replace('tick(', 'tickFast(')
    # FIR arithmetic and wrapping remain exactly as in the reference.

    tp = one(tick, '::tick(float input)', '::tickProfile(float input, KlonProfile& p)')
    for mode in ('*mode',):
        tp = tp.replace(f'port({mode})', f'p.measure(KlonProfile::diode, [&] {{ return port({mode}); }})')
    tp = one(tp, 'const float drive = dot(mode->response[Drive]);',
             'const float drive = p.measure(KlonProfile::rail, [&] { return dot(mode->response[Drive]); });')
    tp = one(tp, '    const float y = dot(mode->response[Jack]);',
             '    const unsigned matrixStart = p.clock();\n    const float y = dot(mode->response[Jack]);')
    tp = one(tp, '    s_ = next;', '    s_ = next;\n'
             '    p.cycles[KlonProfile::matrix] += p.clock() - matrixStart;\n    ++p.pairs;')
    pp = one(process, '::process(float input)', '::processProfile(float input, KlonProfile& p)')
    pp = one(pp, 'result = tick(input);', 'result = tickProfile(input, p);')
    pp = one(pp, '            unsigned read = upIndex_;', '            const unsigned upStart = p.clock();\n'
             '            unsigned read = upIndex_;')
    pp = one(pp, '            down_[downIndex_] = tick(2 * x);',
             '            p.cycles[KlonProfile::up] += p.clock() - upStart;\n'
             '            ++p.pairs;\n'
             '            down_[downIndex_] = tickProfile(2 * x, p);')
    pp = one(pp, '                read = downIndex_;', '                const unsigned downStart = p.clock();\n'
             '                read = downIndex_;')
    pp = one(pp, '                    read = (read + 1) % down_.size();\n                }',
             '                    read = (read + 1) % down_.size();\n                }\n'
             '                p.cycles[KlonProfile::down] += p.clock() - downStart;\n                ++p.pairs;')
    prefix = ('#include "klon_graybox.h"\n#include <algorithm>\n#include <cmath>\n'
              'namespace soundforge {\nnamespace {\n'
              'constexpr float tableLimit = 64.f, driveRail = 3.f;\n}\n')
    (destination / 'variants.cpp').write_text(prefix + fast_tick + fast_process + tp + pp + '\n}\n')


if __name__ == '__main__':
    import sys
    stage(*(Path(p).resolve() for p in sys.argv[1:]))
