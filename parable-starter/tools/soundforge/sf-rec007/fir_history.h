#pragma once

#include <array>
#include <cstddef>

namespace soundforge {

// Decrementing write head. Each write appears twice, so the newest N samples
// are readable as one ascending span, including across the original wrap.
template<std::size_t N>
struct KlonFirHistory {
    void push(float x) noexcept {
        head = head == 0 ? N - 1 : head - 1;
        samples[head] = samples[head + N] = x;
    }

    const float* newest() const noexcept { return samples.data() + head; }

    // Numerical containment clears the samples without changing phase.
    void clear() noexcept { samples.fill(0); }

    std::array<float, 2 * N> samples{};
    unsigned head = 0;
};

struct KlonFir {
    KlonFirHistory<33> up;
    KlonFirHistory<65> down;

    void reset() noexcept { *this = {}; }
};

// Each accumulator visits the original coefficients in chronological order.
// The compiler can contract multiply-add exactly as for the original FIR.
template<unsigned Count, unsigned Stride>
float klonFirDot(const float* taps, const float* history) noexcept {
    float value = 0.f;
    #pragma GCC unroll 4
    for (unsigned n = 0; n < Count; ++n)
        value += taps[Stride * n] * history[n];
    return value;
}

} // namespace soundforge
