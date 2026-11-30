#pragma once

#include "parable_rat.h"
#include <cstdint>

namespace parable::dsp {

struct RateCounts {
    uint64_t ticks=0, rails=0, slew=0, railEvents=0, slewEvents=0;
    uint64_t longestRail=0, longestSlew=0;
    unsigned resets=0, clamps=0, containment=0;
    double peakOpamp=0, maxStep=0;
};

enum class RateProbe { jack, rail, diode };

template<unsigned F, bool Local=false>
class RateRat {
public:
    bool configure(RatControls settings) noexcept;
    void reset() noexcept;
    float process(float input, RateProbe probe=RateProbe::jack) noexcept;
    const RateCounts& counts() const noexcept { return counts_; }
    const RatNodes& nodes() const noexcept { return nodes_; }
    static_assert(!Local || F==4,"Local reconstruction is defined for 4x nonlinear ticks");
    static constexpr unsigned preFactor=Local ? 2 : F;
    static constexpr unsigned latency=Local ? 50 : 48;
    static constexpr unsigned factor=F;
    static constexpr unsigned taps=F*48+1;
    const std::array<float,taps>& coefficients() const noexcept { return taps_; }

private:
    template<unsigned N>
    struct History {
        std::array<float,2*N> slots{};
        unsigned head=0;
        void step() noexcept { head=head?head-1:N-1; }
        void write(float v) noexcept { slots[head]=slots[head+N]=v; }
        const float* samples() const noexcept { return slots.data()+head; }
        void clear() noexcept { slots.fill(0);head=0; }
    };
    void clear() noexcept;
    double preamp(double) noexcept;
    double tick(double, RateProbe) noexcept;
    double downsample() const noexcept;

    rat_detail::Filter input_,gain_;
    rat_detail::ClipStage clip_;
    std::array<float,taps> taps_{};
    std::array<float,Local ? 97 : 1> lowerTaps_{};
    std::array<double,Local ? 8 : 1> reconstruction_{}, linear_{};
    unsigned linearHead_=0;
    History<49> up_;
    History<taps> down_;
    RatNodes nodes_{};
    RateCounts counts_{};
    double rail_=4,slewStep_=0,opamp_=0;
    double zCouplingStep_=0,zGateStep_=0,zOutStep_=0;
    double toneHistory_=0,gateHistory_=0,gateRatio_=0,portInput_=0,portLoad_=0,jackScale_=0;
    uint64_t railRun_=0,slewRun_=0;
    bool prepared_=false,symmetric_=false;
};

#if defined(RAT_LOCAL_4X)
using Candidate = RateRat<4,true>;
#else
using Candidate = RateRat<2>;
#endif
}

