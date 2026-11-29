#include "klon_graybox.h"
#include "lab_wav.h"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <iomanip>
#include <iostream>

namespace soundforge {
struct KlonFirTest {
    static const auto& taps(const KlonGraybox& effect) { return effect.taps_; }
};
}

namespace {
using namespace soundforge;
using Taps = std::array<float, 65>;
constexpr double tau = 6.2831853071795864769;

enum class Variant { modulo, split, mirrored };

template<std::size_t N>
struct Ring {
    std::array<float, N> values{};
    unsigned head = 0;
    unsigned latest = 0;
    void push(float x) {
        latest = head;
        values[head] = x;
        head = head == 0 ? N - 1 : head - 1;
    }
    template<unsigned Count, unsigned Stride, Variant Method>
    float dot(const float* taps) const {
        float sum = 0;
        if constexpr (Method == Variant::modulo) {
            unsigned read = latest;
            for (unsigned i = 0; i < Count; ++i) {
                sum += taps[Stride * i] * values[read];
                read = (read + 1) % N;
            }
        } else {
            const unsigned first = std::min<unsigned>(Count, N - latest);
            unsigned i = 0;
            for (; i < first; ++i) sum += taps[Stride * i] * values[latest + i];
            for (; i < Count; ++i) sum += taps[Stride * i] * values[i - first];
        }
        return sum;
    }
};

template<Variant Method>
struct Filter {
    using Up = std::conditional_t<Method == Variant::mirrored, KlonFirHistory<33>, Ring<33>>;
    using Down = std::conditional_t<Method == Variant::mirrored, KlonFirHistory<65>, Ring<65>>;
    Up up;
    Down down;

    template<unsigned Count, unsigned Stride, class History>
    static float dot(const float* taps, const History& history) {
        if constexpr (Method == Variant::mirrored)
            return klonFirDot<Count, Stride>(taps, history.newest());
        else
            return history.template dot<Count, Stride, Method>(taps);
    }

    // Identity in place of the nonlinear core. Log both phases separately.
    std::array<float, 3> process(float x, const Taps& taps) {
        up.push(x);
        const float a = 2 * dot<33, 2>(taps.data(), up);
        down.push(a);
        const float y = dot<65, 1>(taps.data(), down);
        const float b = 2 * dot<32, 2>(taps.data() + 1, up);
        down.push(b);
        return {a, b, y};
    }
};

float noise(std::uint32_t& rng) {
    rng ^= rng << 13;
    rng ^= rng >> 17;
    rng ^= rng << 5;
    return float(int(rng >> 8) - 0x800000) * 0x1p-23f;
}

template<Variant Method>
double elapsed(const std::array<float, 65536>& in, const Taps& taps) {
    using Clock = std::chrono::steady_clock;
    Filter<Method> filter;
    volatile float sink = 0;
    const auto start = Clock::now();
    for (auto x : in) sink = sink + filter.process(x,taps)[2];
    const auto end = Clock::now();
    return std::chrono::duration<double,std::nano>(end-start).count() / in.size();
}
}

int main() {
    KlonGraybox reference;
    lab::require(reference.prepare(.5f,.5f,.5f), "Prepare");
    const auto& taps = KlonFirTest::taps(reference);
    unsigned mismatchedPairs = 0;
    double tapDifference = 0;
    for (unsigned i=0; i<32; ++i) {
        mismatchedPairs += std::memcmp(&taps[i], &taps[64-i], sizeof(float)) != 0;
        tapDifference = std::max(tapDifference, std::abs(double(taps[i])-taps[64-i]));
    }
    std::cout << std::setprecision(10) << "asymmetric tap pairs " << mismatchedPairs
              << ", peak discrepancy " << tapDifference << '\n';

    Filter<Variant::modulo> a;
    Filter<Variant::split> b;
    Filter<Variant::mirrored> c;
    double splitPeak=0, mirrorPeak=0;
    unsigned peakAt=0;
    float impulsePeak=0;
    std::array<float, 65536> inputs{};
    std::uint32_t rng=0x17a9;
    unsigned checked=0;
    for (unsigned n=0; n<1050000; ++n) {
        if (n==1024 || n==1049472) {
            a = {};
            b = {};
            c = {};
        }
        const float random=noise(rng);
        float x=random;
        if (n<1024 || n>=1049472) x=(n==0 || n==1049472) ? 1.f : 0.f;
        else if (n<4096) x=.5f;
        else if (n<69936) {
            const double t=double(n-4096)/65536;
            x=.6f*float(std::sin(tau*65536*(.001*t+.249*t*t)));
        }
        else if (n<135472) x=.6f*float(std::sin(tau*(double(n%1024)*509/1024)));
        if (n<inputs.size()) inputs[n]=random;
        const auto r=a.process(x,taps), s=b.process(x,taps), m=c.process(x,taps);
        for (unsigned k=0; k<3; ++k) {
            splitPeak=std::max(splitPeak,std::abs(double(r[k])-s[k]));
            mirrorPeak=std::max(mirrorPeak,std::abs(double(r[k])-m[k]));
            ++checked;
        }
        if (n<1024 && std::abs(m[2])>impulsePeak) {
            impulsePeak=std::abs(m[2]);
            peakAt=n;
        }
        if (n==4095) lab::require(std::abs(m[2]-.5f)<1e-6f, "DC gain");
    }
    std::cout << "observations " << checked << ", impulse peak frame " << peakAt
              << ", split peak " << splitPeak << ", mirrored peak " << mirrorPeak << '\n';
    lab::require(peakAt==32 && mirrorPeak<1e-6 && splitPeak<1e-6, "Resampling screen");
    std::array<double,7> aTimes{}, bTimes{}, cTimes{};
    for (unsigned i=0;i<aTimes.size();++i) {
        aTimes[i]=elapsed<Variant::modulo>(inputs,taps);
        bTimes[i]=elapsed<Variant::split>(inputs,taps);
        cTimes[i]=elapsed<Variant::mirrored>(inputs,taps);
    }
    for (auto* v : {&aTimes,&bTimes,&cTimes}) std::sort(v->begin(),v->end());
    std::cout << "isolated median host ns/frame (modulo, split, mirrored): "
              << aTimes[3] << ", " << bTimes[3] << ", " << cTimes[3] << '\n';
}
