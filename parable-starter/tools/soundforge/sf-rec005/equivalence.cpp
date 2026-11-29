#include "klon_graybox.h"
#include "lab_wav.h"
#include "analysis.h"

#include <cmath>
#include <cstring>
#include <iostream>
#include <limits>

namespace {
constexpr int rate = 48000;
constexpr double tau = 6.2831853071795864769;
struct Totals { unsigned long samples = 0, rails = 0, clamps = 0, rejected = 0; };

template<class Input>
void compare(float gain, float treble, float level, int frames, Input stimulus, Totals& t) {
    soundforge::KlonGraybox base, fast, traced;
    lab::require(base.prepare(gain, treble, level, 2), "Prepare failed");
    fast = traced = base;
    soundforge::KlonProfile profile;
    for (int n = 0; n < frames; ++n) {
        const auto x = float(stimulus(n));
        const float a = base.process(x), b = fast.processFast(x), c = traced.processProfile(x, profile);
        if (std::memcmp(&a, &b, sizeof(a)) || std::memcmp(&a, &c, sizeof(a))) {
            std::cerr << "Sample " << n << " gain " << gain << " input " << x
                      << std::hexfloat << " base " << a << " optimized " << b << " profiled " << c << '\n';
            throw std::runtime_error("Nonzero bitwise null");
        }
        ++t.samples;
    }
    for (auto* other : {&fast, &traced})
        lab::require(base.numericalResets() == other->numericalResets() &&
                     base.railEngagements() == other->railEngagements() &&
                     base.outputClamps() == other->outputClamps() &&
                     base.containment() == other->containment(), "Counter mismatch");
    t.rails += base.railEngagements();
    t.clamps += base.outputClamps();
    t.rejected += base.containment();
}

double cosine(int hz, int n) { return std::cos(tau * (hz * (n % rate) % rate) / rate); }

void print(const char* name, const Totals& t) {
    std::cout << name << ',' << t.samples << ',' << t.rails << ',' << t.clamps
              << ',' << t.rejected << ",0,0,0\n";
}
}

int main(int argc, char** argv) {
    try {
        lab::require(argc == 2, "Supply pinned take03 WAV");
        const auto input = lab::read(argv[1]);
        lab::require(input.rate == rate && input.samples.size() == 960000, "Wrong take03 format");
        const double scale = .2 / soundforge::stats(input.samples).peak;
        Totals tones, intermod, attacks, bench, guitar, stress;
        for (float g : {0.f, .5f, .95f}) {
            for (int f : {85, 385, 1235, 4185, 8575})
                for (double a : {.013, .11, .31})
                    compare(g, .5, .5, 19200, [=](int n) { return a*cosine(f,n); }, tones);
            for (double a : {.005, .025, .2, .4})
                compare(g, .5, .5, 19200, [=](int n) { return a*cosine(1000,n); }, tones);
            for (float a : {.025f, .2f, .4f})
                compare(g, .5, .5, 144000, [=](int n) {
                    const float t = 6.28318530718f*(n % 480)/rate;
                    return a*(.65f*std::sin(700*t)+.35f*std::sin(7300*t));
                }, bench);
            compare(g, .5, .5, int(input.samples.size()), [&](int n) { return input.samples[n]*scale; }, guitar);
        }
        for (double a : {.025,.2})
            compare(.5, .5, .5, 19200, [=](int n) { return a*(cosine(700,n)+cosine(1100,n)); }, intermod);
        for (double hard : {0., .4})
            compare(.5, .5, .5, 14448, [=](int n) {
                if (n < 4800) return 0.;
                n -= 4800;
                const double t = double(n)/rate;
                const double local = t < .04 ? t : t-.06;
                const double a = t < .04 ? hard : t >= .06 && t < .10 ? .025 : 0.;
                return a*std::sin(tau*.25*std::clamp(local/.001,0.,1.))*
                       std::exp(-std::max(local,0.)/.015)*cosine(700,n);
            }, attacks);
        for (float g : {0.f,.5f,1.f})
            for (float tr : {0.f,.5f,1.f})
                for (float l : {0.f,.5f,1.f})
                    compare(g,tr,l,2500, [](int n) {
                        if (n == 2400) return std::numeric_limits<double>::infinity();
                        if (n == 2401) return std::numeric_limits<double>::quiet_NaN();
                        if (n >= 2402) return n % 2 ? -2.2 : 2.2;
                        return 2*cosine(7300,n);
                    },stress);
        std::cout << "stimulus,samples,rail_ticks,software_clamps,containment,bit_mismatches,"
                     "peak_abs_normalized_error,rms_error\n";
        print("heldout_and_compression",tones); print("two_tone",intermod);
        print("attacks",attacks); print("bench_9x3000",bench);
        print("take03_three_gain",guitar); print("stress",stress);
    } catch (const std::exception& e) {
        std::cerr << e.what() << '\n';
        return 1;
    }
}
