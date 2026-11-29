#pragma once

#include <array>
#include <cstddef>

namespace soundforge {

// Healthy S698 experiment. Call prepare/reset with the audio owner stopped.
class KlonGraybox {
public:
    bool prepare(float gain, float treble, float level, unsigned factor = 2) noexcept;
    void reset() noexcept;
    float process(float inputVolts) noexcept;  // Same jack volts / 8 convention as SF-011.
    int latency() const noexcept { return factor_ == 2 ? 32 : 0; }
    unsigned railEngagements() const noexcept { return rails_; }
    unsigned containment() const noexcept { return containment_; }
    unsigned numericalResets() const noexcept { return resets_; }
    unsigned outputClamps() const noexcept { return outputClamps_; }

    // Host diagnostics for the explicit diode port and small-signal response.
    double portResistance() const noexcept;
    float diodeVoltage(float openVoltage) const noexcept;
    std::array<double, 6> smallSignal(double hz) const noexcept;

private:
    static constexpr int states = 16;
    static constexpr int knots = 512;
    static constexpr int firLength = 65;
    enum Input { Guitar = states, Diode, Rail, Inputs };
    enum Row { Jack = states, Clip, Drive, Wiper, Rows };
    using Equation = std::array<float, Inputs>;
    struct Mode {
        std::array<Equation, Rows> response{};
        std::array<float, knots + 1> diodeTable{};
    };
    bool prepareMode(Mode&, double gain, double treble, double level, bool rail) noexcept;
    float tick(float input) noexcept;
    static float lookup(const Mode&, float openVoltage) noexcept;
    std::array<Mode, 2> modes_{};
    Equation s_{};
    std::array<float, firLength> taps_{}, down_{};
    std::array<float, (firLength + 1) / 2> up_{};
    unsigned upIndex_ = 0, downIndex_ = 0, factor_ = 0;
    unsigned rails_ = 0, containment_ = 0, resets_ = 0, outputClamps_ = 0;
};

}  // namespace soundforge
