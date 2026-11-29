bool approved = false;

template<class Input>
void compare(float gain, float treble, float level, int frames, Input x, Totals& t) {
    KlonGraybox base, compact, profile;
    KlonStructure network;
    soundforge::KlonFir fir, trace;
    lab::require(base.prepare(gain,treble,level,2) && network.prepare(gain,treble,level), "Prepare");
    lab::require(base.latency()==32, "Wrong reported latency");
    compact = profile = base;
    soundforge::KlonProfile sections;
    const auto reference = [&](float volts) {
        return approved ? base.process(volts) : base.processStructured(volts,network);
    };
    double refEnergy=0, errorEnergy=0, peak=0;
    unsigned previousA=0, previousB=0;
    bool safety = false;
    for (int n=0; n<frames; ++n) {
        const float input=float(x(n)), a=reference(input), b=compact.processFir(input,network,fir);
        const float traced=profile.processFirProfile(input,network,trace,sections);
        lab::require(std::memcmp(&b,&traced,sizeof(b)) == 0, "Instrumented FIR output differs");
        const auto railsA=base.railEngagements(), railsB=compact.railEngagements();
        t.railFrames += railsA-previousA != railsB-previousB;
        previousA=railsA; previousB=railsB;
        const double abs=std::abs(double(a)-b);
        if (abs>t.maxAbs) {
            t.maxAbs=abs; t.worstFrame=n;
            t.worstGain=gain; t.worstTreble=treble; t.worstLevel=level;
        }
        lab::require(std::isfinite(a) && std::isfinite(b), "Nonfinite output");
        peak=std::max(peak,abs); refEnergy+=double(a)*a; errorEnergy+=abs*abs;
        safety |= base.containment()!=compact.containment() ||
                  base.outputClamps()!=compact.outputClamps() ||
                  base.numericalResets()!=compact.numericalResets();
    }
    t.samples+=frames; t.railA+=previousA; t.railB+=previousB; ++t.conditions;
    const double ratio=refEnergy>=double(frames)*1e-14 ? std::sqrt(errorEnergy/refEnergy) : 0;
    t.maxRatio=std::max(t.maxRatio,ratio);
    t.safetyMisses+=safety;
    t.failed+=safety || peak>1e-5 || ratio>1e-4;
    if (safety || peak>1e-5 || ratio>1e-4)
        std::cerr << "FAIL " << gain << '/' << treble << '/' << level << ", frames " << frames
                  << ", peak " << peak << ", relative RMS " << 20*std::log10(ratio) << '\n';

    base.reset();
    compact.reset();
    fir.reset();
    for (int n=0; n<std::min(frames,256); ++n)
        lab::require(std::abs(reference(float(x(n)))-compact.processFir(float(x(n)),network,fir))<=1e-5,
                     "Reset mismatch");
}

