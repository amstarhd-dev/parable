template<bool Profile>
float KlonGraybox::tickCircuit(float input, const KlonStructure& net, KlonProfile* scope) noexcept {
    s_[Guitar] = input;
    s_[Diode] = s_[Rail] = 0;
    auto dot = [&](const Equation& a) {
        float result = 0;
        for (int k = 0; k < Inputs; ++k) result += a[k] * s_[k];
        return result;
    };
    const auto fail = [&] { s_.fill(0); ++containment_; ++resets_; return 0.f; };
    const auto o = section<Profile>(scope, KlonProfile::matrix, [&] { return net.openCircuit(s_); });
    const auto valid = [](float x) { return std::isfinite(x) && std::abs(x) <= openLimit; };
    const float e0 = section<Profile>(scope, KlonProfile::diode, [&] {
        return dot(modes_[0].response[Clip]);
    });
    if (!valid(e0)) return fail();
    float clip = section<Profile>(scope, KlonProfile::diode, [&] {
        return lookup(modes_[0], e0);
    });
    const float drive = section<Profile>(scope, KlonProfile::rail, [&] {
        s_[Diode] = (e0-clip)/-modes_[0].response[Clip][Diode];
        const float value = dot(modes_[0].response[Drive]);
        s_[Diode] = 0;
        return value;
    });
    const bool onRail = std::abs(drive) > driveLimit;
    const float rail = onRail ? std::copysign(driveLimit, drive) : 0.f;
    if (onRail) {
        s_[Rail] = rail;
        const float e = section<Profile>(scope, KlonProfile::diode, [&] {
            return dot(modes_[1].response[Clip]);
        });
        if (!valid(e)) return fail();
        clip = section<Profile>(scope, KlonProfile::diode, [&] { return lookup(modes_[1], e); });
        ++rails_;
    }
    return section<Profile>(scope, KlonProfile::matrix, [&] {
        float jack;
        // The audio owner has exclusive access; a failed step clears all
        // histories, including any earlier writes in this step.
        return net.stepCircuit(s_, o, clip, rail, onRail, jack) ? jack : fail();
    });
}
