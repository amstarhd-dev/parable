#pragma once

#include "parable_rat.h"
#include <cstdint>
#include <type_traits>

namespace parable::dsp {

struct RecoveryTiming {
    enum Section { up, preamp, clip, down, count };
    uint32_t cycles[count]{};
    uint32_t pairs = 0;
};

struct RecoveryCounters {
    unsigned resets = 0, clamps = 0, containment = 0, rails = 0, slew = 0;
};

class RecoveredRat {
public:
    bool configure(float rate, RatControls p) noexcept;
    void reset() noexcept;
    float process(float volts) noexcept;
    float processProfile(float volts, RecoveryTiming&) noexcept;
    RatNodes lastNodes() const noexcept { return storage_.lastNodes(); }
    const RecoveryCounters& counters() const noexcept { return counters_; }
    static constexpr std::size_t latency = Rat::kFirDelay;
    bool symmetric() const noexcept { return symmetric_; }

private:
    template<std::size_t N>
    struct History {
        std::array<float, 2*N> samples{};
        std::size_t head = 0;
        void step() noexcept { head = head ? head-1 : N-1; }
        void write(float x) noexcept { samples[head] = samples[head+N] = x; }
        const float* current() const noexcept { return samples.data()+head; }
        void clear() noexcept { samples.fill(0); head = 0; }
    };

    struct Companion {
        double terminal, history;
        double advance(double voltage, double old) const noexcept;
    };

    void clear() noexcept;
    double coupledClip(double source) noexcept;
    template<bool Profile> float run(float, RecoveryTiming*) noexcept;
    template<bool Profile> double tick(double, RecoveryTiming*) noexcept;
    Rat storage_;
    History<(Rat::kTaps+3)/4> up_;
    History<Rat::kTaps> down_;
    RecoveryCounters counters_{};
    Companion coupling_{}, gate_{}, output_{};
    double gateRatio_ = 0;
    bool prepared_ = false, symmetric_ = false;
};

}
