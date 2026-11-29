#include "klon_graybox.h"
#include <algorithm>
#include <cmath>

namespace soundforge {
namespace {
constexpr float openLimit = 64.f, driveLimit = 3.f;

template<bool Profile, class F>
auto section(KlonProfile* scope, KlonProfile::Section which, F work) noexcept {
    if constexpr (Profile) return scope->measure(which, work);
    else return work();
}
}

template<bool Profile>
float KlonGraybox::tickStructured(float input, const KlonStructure& net, KlonProfile* scope) noexcept {
    s_[Guitar] = input;
    s_[Diode] = s_[Rail] = 0;
    auto dot = [&](const Equation& a) {
        float result = 0;
        for (int k = 0; k < Inputs; ++k) result += a[k] * s_[k];
        return result;
    };
    const auto fail = [&] { s_.fill(0); ++containment_; ++resets_; return 0.f; };
    const auto o = section<Profile>(scope, KlonProfile::matrix, [&] { return net.open(s_); });
    const auto valid = [](float x) { return std::isfinite(x) && std::abs(x) <= openLimit; };
    const float e0 = section<Profile>(scope, KlonProfile::diode, [&] {
        return dot(modes_[0].response[Clip]);
    });
    if (!valid(e0)) return fail();
    float clip = section<Profile>(scope, KlonProfile::diode, [&] {
        return lookup(modes_[0], e0);
    });
    const float drive = section<Profile>(scope, KlonProfile::rail, [&] {
        s_[Diode] = (e0-clip)/-modes_[0].response[Clip][Diode];
        const float value = dot(modes_[0].response[Drive]);
        s_[Diode] = 0;
        return value;
    });
    const bool onRail = std::abs(drive) > driveLimit;
    const float rail = onRail ? std::copysign(driveLimit, drive) : 0.f;
    if (onRail) {
        s_[Rail] = rail;
        const float e = section<Profile>(scope, KlonProfile::diode, [&] {
            return dot(modes_[1].response[Clip]);
        });
        if (!valid(e)) return fail();
        clip = section<Profile>(scope, KlonProfile::diode, [&] { return lookup(modes_[1], e); });
        ++rails_;
    }
    return section<Profile>(scope, KlonProfile::matrix, [&] {
        const auto v = net.solve(s_, o, clip, rail, onRail);
        Equation next;
        net.advance(s_, v, next);
        for (int k = 0; k < states; ++k)
            if (!(std::abs(next[k]) < 96)) return fail();
        s_ = next;
        return v.jack;
    });
}

float KlonGraybox::processStructured(float input, const KlonStructure& net) noexcept {
    return structured<false>(input, net, nullptr);
}

float KlonGraybox::processStructuredProfile(float input, const KlonStructure& net,
                                           KlonProfile& scope) noexcept {
    return structured<true>(input, net, &scope);
}

std::array<double, 2> KlonGraybox::auditStructure(const KlonStructure& net) const noexcept {
    double responseError = 0, portError = 0;
    for (int rail = 0; rail <= 1; ++rail) {
        const auto& mode = modes_[rail];
        const double r = -mode.response[Clip][Diode];
        portError = std::max(portError, std::abs(net.resistance(rail)/r-1));
        for (int j = 0; j < Inputs; ++j) {
            Equation q{};
            q[j] = j == Diode ? .001f : 1.f;
            const auto o = net.open(q);
            const float e = rail ? o.clipRailBase+net.clipRrail*net.clipRailGain*q[Rail] : o.clipNormal;
            const float clip = e-net.resistance(rail)*q[Diode];
            const auto out = net.solve(q, o, clip, q[Rail], rail);
            Equation next;
            net.advance(q, out, next);
            for (int row = 0; row < states; ++row)
                responseError = std::max(responseError,
                    std::abs(double(next[row])-double(mode.response[row][j])*q[j]));
            const std::array observed{out.jack, out.clip, out.driveOut, out.wiper};
            for (unsigned k = 0; k < observed.size(); ++k)
                responseError = std::max(responseError,
                    std::abs(double(observed[k])-double(mode.response[Jack+k][j])*q[j]));
        }
    }
    return {responseError, portError};
}
