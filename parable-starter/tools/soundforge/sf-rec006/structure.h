#pragma once
#include <array>

namespace soundforge {

// Specific S698 topology with the same sixteen trapezoid companion histories.
struct KlonStructure {
    using State = std::array<float, 19>;
    struct Open {
        float buffer, pre, upper, wiper, drive, post, clipNormal, clipRailBase;
    };
    struct Nodes {
        float buffer, pre, upper, wiper, drivePlus, driveMinus, feedback, driveOut,
              clip, post, ff1, sum, tone, bypass, level, jack;
    };
    bool prepare(float gain, float treble, float level) noexcept;
    Open open(const State& z) const noexcept;
    Nodes solve(const State& z, const Open&, float clip, float rail, bool onRail) const noexcept;
    void advance(const State& z, const Nodes& v, State& next) const noexcept;
    float resistance(bool rail) const noexcept { return rail ? clipRrail : clipR; }

    // Scaling/conditioning receipts in binary64 before coefficients are stored.
    double condCore = 0, condOutput = 0, minDenominator = 0;

    std::array<float, 16> uScale{}, zScale{};
    float bufferGain, ffPre, ffZ, dpPre, dpZ, feedbackDm, feedbackZ;
    float driveDp, driveZ6, driveZ7, dmRail, dmZ6, dmZ7;
    float prePre, preUpper, upperPre, upperUpper;
    float prePost, upperPost, wiperPost, wiperUpper, wiperRhs;
    float preBuffer, preZ3, preZ4, preZ15, upperZ3, upperZ5, upperW;
    float wiperPostRhs, wiperZ11, wiperZ12;
    float postClip, postWiper, postZ9, postZ10;
    float clipR, clipRrail, clipPostGain, clipPostRail, clipZ8, clipZ9;
    float drivePost, clipDriveGain, clipRailGain;
    float sumFF, sumPost, sumWiper, sumZ12, sumZ13;
    float toneSum, toneZ, toneUpper, toneLower;
    float bypassBuffer, levelTone, bypassBypass, bypassLevel, levelBypass, levelLevel;
    float jackBypass, jackLevel;
    bool muted = false;
};

}  // namespace soundforge
