#pragma once
#include <array>
#include <cstdint>

namespace tsbench {
constexpr unsigned rate=48000, fixtureFrames=224;
constexpr float drives[]{.05f,.5f,.95f};

inline float nextFixture(std::uint32_t& state,unsigned n) {
    state=1664525u*state+1013904223u;
    const int bipolar=int((state>>16)&65535)-32768;
    return n<32 ? 0.f : float(bipolar)/65536.f*(n<112 ? .15f : .8f);
}
}
