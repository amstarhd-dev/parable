#include "behavior.h"

#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>

int main() {
    constexpr float levels[]{.005f,.08f,.4f};
    constexpr float knobs[]{0.f,.49f,1.f};
    constexpr double tau=6.2831853071795864769;
    for (float sustain : knobs) for (float tone : knobs) for (float volume : knobs) {
        parable::dsp::BehavioralMuff<true,true,true> model;
        if (!model.prepare({false,sustain,tone,volume})) return 1;
        for (float level : levels) {
            model.reset();
            for (unsigned n=0; n<16384; ++n) {
                double signal=0;
                if (n<11000 && n%1333<900) {
                    const auto edge=(n%127==0 ? .12 : 0);
                    signal=.65*std::sin(tau*431*n/48000)+.23*std::sin(tau*7294.921875*n/48000)+edge;
                }
                const float sample=model.process(float(level*signal));
                if (std::fwrite(&sample,sizeof(sample),1,stdout)!=1) return 2;
            }
        }
    }
}
