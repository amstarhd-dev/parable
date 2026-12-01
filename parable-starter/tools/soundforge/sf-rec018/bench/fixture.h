#pragma once

namespace capbench {
constexpr unsigned fixtureFrames = 768;
constexpr unsigned fixtureModes = 3;
constexpr float calibrationRegister[]{.42f, 1.f, 1.f};
constexpr float liveRegister[]{0.f, .42f, 1.f};
constexpr float peaks[]{.025f, .2f, .8f};

// A loud periodic input, silence long enough for leakage, then a weak note.
// Integer arithmetic and binary fractions keep host and target stimuli exact.
inline float fixture(unsigned sample) noexcept {
    const int shape = int((sample*37)%97)-48;
    if (sample<144) return float(shape)/64.f;
    if (sample<624) return 0.f;
    return float(shape)/4096.f;
}
}
