
namespace soundforge {

template<bool Profile>
float KlonGraybox::mirrored(float input, const KlonStructure& network, KlonFir& fir,
                            KlonProfile* scope) noexcept {
    static_assert(firLength == 65);
    if (!factor_) return 0;
    if (!std::isfinite(input)) {
        ++containment_;
        return 0;
    }
    if (std::abs(input) > 2) {
        ++containment_;
        input = std::clamp(input, -2.f, 2.f);
    }

    float result = 0;
    if (factor_ == 1) {
        result = tickStructured<Profile>(input, network, scope);
    } else {
        fir.up.push(input);
        const auto interpolate = [&](auto phase) {
            const auto dot = [&] {
                constexpr unsigned offset = decltype(phase)::value;
                return klonFirDot<33 - offset, 2>(taps_.data() + offset, fir.up.newest());
            };
            if constexpr (Profile) return scope->measure(KlonProfile::up, dot);
            else return dot();
        };
        fir.down.push(tickStructured<Profile>(
            2 * interpolate(std::integral_constant<unsigned, 0>{}), network, scope));
        const auto decimate = [&] { return klonFirDot<65, 1>(taps_.data(), fir.down.newest()); };
        if constexpr (Profile) result = scope->measure(KlonProfile::down, decimate);
        else result = decimate();
        fir.down.push(tickStructured<Profile>(
            2 * interpolate(std::integral_constant<unsigned, 1>{}), network, scope));
    }

    result /= 8;
    if (!std::isfinite(result)) {
        s_.fill(0);
        fir.up.clear();
        fir.down.clear();
        ++containment_;
        ++resets_;
        return 0;
    }
    if (std::abs(result) > 1) {
        ++containment_;
        ++outputClamps_;
        return std::clamp(result, -1.f, 1.f);
    }
    return result;
}

float KlonGraybox::processFir(float input, const KlonStructure& network, KlonFir& fir) noexcept {
    return mirrored<false>(input, network, fir, nullptr);
}

float KlonGraybox::processFirProfile(float input, const KlonStructure& network, KlonFir& fir,
                                      KlonProfile& profile) noexcept {
    return mirrored<true>(input, network, fir, &profile);
}

} // namespace soundforge
