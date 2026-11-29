"""Make a host-only attribution replay of the rejected PR102 factored port."""
import argparse
import shutil
from pathlib import Path


def generate(b, d):
    d.mkdir()
    for name in ('klon_graybox.h', 'klon_graybox.cpp', 'structured.cpp', 'structure.cpp',
                 'structure.h', 'fir_history.h'):
        shutil.copyfile(b / name, d / name)
    h = d / 'klon_graybox.h'
    s = h.read_text()
    s = s.replace('class KlonGraybox {', '''struct KlonPortProbe {
    unsigned mode, ticks = 0, openChanged = 0, clipChanged = 0, railChanged = 0;
    double maxOpenDelta = 0, maxClipDelta = 0, maxDriveDelta = 0, maxOrderedDrive = 0;
};
class KlonGraybox {''')
    s = s.replace('    int latency()', '''    float processProbe(float, const KlonStructure&, KlonFir&, KlonPortProbe&) noexcept;
    int latency()''')
    s = s.replace('    float tick(float input)', '''    float tickProbe(float, const KlonStructure&, KlonPortProbe&) noexcept;
    float tick(float input)''')
    h.write_text(s)
    p = d / 'structured.cpp'
    s = p.read_text()
    a = s.index('template<bool Profile>\nfloat KlonGraybox::mirrored(')
    b = s.index('float KlonGraybox::processFir(', a)
    fir = s[a:b].replace('template<bool Profile>\n', '', 1)
    fir = fir.replace('::mirrored(', '::processProbe(').replace('KlonProfile* scope', 'KlonPortProbe& probe')
    fir = fir.replace('tickStructured<Profile>(input, network, scope)', 'tickProbe(input, network, probe)')
    fir = fir.replace('tickStructured<Profile>(', 'tickProbe(').replace('network, scope)', 'network, probe)')
    fir = fir.replace('            if constexpr (Profile) return scope->measure(KlonProfile::up, dot);\n'
                      '            else return dot();', '            return dot();')
    fir = fir.replace('        if constexpr (Profile) result = scope->measure(KlonProfile::down, decimate);\n'
                      '        else result = decimate();', '        result = decimate();')
    p.write_text(s + '\nnamespace soundforge {\n' + PROBE + '\n' + fir + '}\n')


PROBE = r'''
float KlonGraybox::tickProbe(float input, const KlonStructure& net, KlonPortProbe& p) noexcept {
    s_[Guitar] = input;
    s_[Diode] = s_[Rail] = 0;
    auto dot = [&](const Equation& a) {
        float sum = 0;
        for (int k = 0; k < Inputs; ++k) sum += a[k] * s_[k];
        return sum;
    };
    const auto fail = [&] { s_.fill(0); ++containment_; ++resets_; return 0.f; };
    const auto valid = [](float x) { return std::isfinite(x) && std::abs(x) <= openLimit; };
    const auto o = net.open(s_);
    const float ordered = dot(modes_[0].response[Clip]);
    const float e0 = p.mode & 1 ? o.clipNormal : ordered;
    if (!valid(e0)) return fail();
    float clip = lookup(modes_[0], e0);
    const float lookupOrdered = lookup(modes_[0], ordered);
    const float lookupFactored = lookup(modes_[0], o.clipNormal);
    s_[Diode] = (e0-clip)/-modes_[0].response[Clip][Diode];
    const float orderedDrive = dot(modes_[0].response[Drive]);
    s_[Diode] = 0;
    const float factoredDrive = o.drive+net.drivePost*(o.post+net.postClip*clip);
    const float drive = p.mode & 2 ? factoredDrive : orderedDrive;
    const bool onRail = std::abs(drive) > driveLimit;
    const float rail = onRail ? std::copysign(driveLimit, drive) : 0.f;
    ++p.ticks;
    p.openChanged += ordered != o.clipNormal;
    p.clipChanged += lookupOrdered != lookupFactored;
    p.railChanged += (std::abs(orderedDrive) > driveLimit) != (std::abs(factoredDrive) > driveLimit);
    p.maxOpenDelta = std::max(p.maxOpenDelta, std::abs(double(ordered)-o.clipNormal));
    p.maxClipDelta = std::max(p.maxClipDelta, std::abs(double(lookupOrdered)-lookupFactored));
    p.maxDriveDelta = std::max(p.maxDriveDelta, std::abs(double(orderedDrive)-factoredDrive));
    p.maxOrderedDrive = std::max(p.maxOrderedDrive, std::abs(double(orderedDrive)));
    if (onRail) {
        s_[Rail] = rail;
        const float e = p.mode & 1 ? o.clipRailBase+net.clipRrail*net.clipRailGain*rail
                                   : dot(modes_[1].response[Clip]);
        if (!valid(e)) return fail();
        clip = lookup(modes_[1], e);
        ++rails_;
    }
    const auto v = net.solve(s_, o, clip, rail, onRail);
    Equation next;
    net.advance(s_, v, next);
    for (int k = 0; k < states; ++k)
        if (!(std::abs(next[k]) < 96)) return fail();
    s_ = next;
    return v.jack;
}
'''

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline', type=Path)
    parser.add_argument('out', type=Path)
    a = parser.parse_args()
    generate(a.baseline, a.out)
