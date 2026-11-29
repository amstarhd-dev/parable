
#include "recovered.h"

namespace parable::dsp {
namespace {
template<bool Profile, class F>
auto section(RecoveryTiming* timing, RecoveryTiming::Section name, F work) noexcept {
#if defined(__arm__)
    if constexpr (Profile) {
        auto* const dwt = reinterpret_cast<volatile uint32_t*>(0xe0001004);
        const auto begin = *dwt;
        const auto value = work();
        timing->cycles[name] += *dwt - begin;
        ++timing->pairs;
        return value;
    }
#endif
    (void)timing; (void)name;
    return work();
}

float accumulateTap(float sample, float coefficient, float sum) noexcept {
#if defined(__FMA__) || (defined(__arm__) && defined(__ARM_FEATURE_FMA))
    // The frozen circular interpolator contracts this scalar recurrence.
    return std::fma(coefficient,sample,sum);
#else
    return sum + coefficient*sample;
#endif
}

[[gnu::noinline]] std::array<float,4> interpolate(const float* taps, const float* history) noexcept {
    static_assert(Rat::kTaps==193);
    float p0=0, p1=0, p2=0, p3=0;
    #pragma GCC unroll 1
    for (std::size_t k=0; k<48; ++k) {
        const float sample = history[k];
        const float* coeff = taps+4*k;
        p0=accumulateTap(sample,coeff[0],p0);
        p1=accumulateTap(sample,coeff[1],p1);
        p2=accumulateTap(sample,coeff[2],p2);
        p3=accumulateTap(sample,coeff[3],p3);
    }
    return {accumulateTap(history[48],taps[192],p0),p1,p2,p3};
}

double decimate(const float* taps, const float* history, bool symmetric) noexcept {
    double sum = 0;
#if defined(RAT_RECOVERY_PAIR)
    if (symmetric) {
        // Both stored coefficients were checked for exact equality at prepare.
        // The pair sum changes the product rounding; the isolated screen
        // and full nonlinear replay compare the resulting output to 193 taps.
        constexpr std::size_t mid = Rat::kTaps/2;
        #pragma GCC unroll 4
        for (std::size_t k=0; k<mid; ++k)
            sum += taps[k]*(history[k]+history[Rat::kTaps-1-k]);
        return sum + taps[mid]*history[mid];
    }
#else
    (void)symmetric;
#endif
    #pragma GCC unroll 4
    for (std::size_t k=0; k<Rat::kTaps; ++k)
        sum += taps[k]*history[k];
    return sum;
}
}

double RecoveredRat::Companion::advance(double voltage, double old) const noexcept {
    return tidy(terminal*voltage + history*old);
}

double RecoveredRat::coupledClip(double source) noexcept {
    auto& c = storage_.clipper_;
    const double history = (c.toneG*c.zTone + c.gateG*c.zGate)*c.toneInv;
    const double v = c.lookup(c.portR*(c.sourceG*(source-c.zCoupling) + c.filterG*history));
    const double tone = c.toneInput*v + history;
    const double gate = gateRatio_*(tone-c.zGate);
    const double outputCurrent = c.outG*(gate-c.zOut);
    // The same four trapezoid histories, with series branch ratios prepared.
    c.zCoupling = coupling_.advance(source-v,c.zCoupling);
    c.zTone = tidy(2*tone-c.zTone);
    c.zGate = gate_.advance(tone,c.zGate);
    c.zOut = output_.advance(gate,c.zOut);
    c.clip = float(v);
    c.tone = float(tone);
    return tidy(outputCurrent*c.bottomR);
}

bool RecoveredRat::configure(float rate, RatControls p) noexcept {
    if (!storage_.configure(rate,p,RatCircuit{},RatRate::Oversampled4x)) return false;
    const auto& c = storage_.clipper_;
    const auto prepareCompanion = [](double seriesFraction) {
        return Companion{2*(1-seriesFraction),2*seriesFraction-1};
    };
    gateRatio_ = c.gateR*c.gateG;
    coupling_ = prepareCompanion(c.clipR*c.sourceG);
    gate_ = prepareCompanion(gateRatio_);
    output_ = prepareCompanion(c.outR*c.outG);
    symmetric_ = true;
    for (std::size_t i=0; i<Rat::kTaps/2; ++i)
        symmetric_ &= storage_.fir_[i]==storage_.fir_[Rat::kTaps-1-i];
    prepared_ = true;
    reset();
    return true;
}

void RecoveredRat::clear() noexcept {
    storage_.input_.reset();
    storage_.gain_.reset();
    storage_.clipper_.reset();
    storage_.previousOpamp_ = 0;
    storage_.nodes_ = {};
    up_.clear();
    down_.clear();
}
void RecoveredRat::reset() noexcept {
    clear();
    counters_ = {};
}

template<bool Profile>
[[gnu::noinline]] double RecoveredRat::tick(double input, RecoveryTiming* timing) noexcept {
    auto& r = storage_;
    const double linear = section<Profile>(timing,RecoveryTiming::preamp,[&] {
        return r.gain_.process(r.input_.process(input));
    });
    if (!std::isfinite(linear) || std::abs(linear)>1e6) {
        clear();
        ++counters_.resets;
        return 0;
    }
    const double target = std::clamp(linear,-r.rail_,r.rail_);
    const double change = target-r.previousOpamp_;
    const double opamp = r.previousOpamp_+std::clamp(change,-r.slewStep_,r.slewStep_);
    counters_.rails += target!=linear;
    counters_.slew += std::abs(change)>r.slewStep_;
    r.previousOpamp_ = tidy(opamp);
    const double jack = section<Profile>(timing,RecoveryTiming::clip,[&] {
        return coupledClip(opamp);
    });
    r.nodes_ = {float(linear),float(opamp),r.clipper_.clip,r.clipper_.tone,float(jack)};
    return jack/4.;
}

template<bool Profile>
float RecoveredRat::run(float input, RecoveryTiming* timing) noexcept {
    if (!prepared_) return 0;
    if (!std::isfinite(input)) { ++counters_.containment; return 0; }
    counters_.containment += std::abs(input)>4;
    const float x = float(tidy(std::clamp(double(input),-4.,4.)));
    up_.step(); up_.write(x);

    const auto phases = section<Profile>(timing,RecoveryTiming::up,[&] {
        return interpolate(storage_.fir_.data(),up_.current());
    });
    const auto resetAtStart = counters_.resets;
    const auto step = [&](unsigned phase) {
        // If a prior internal tick cleared history, the original input FIR
        // would see silence for the remaining phases of this outer sample.
        const float y = counters_.resets==resetAtStart ? phases[phase] : 0.f;
        down_.step();
        down_.write(float(tidy(tick<Profile>(y*4.,timing))));
    };
    step(0);
    const double result = section<Profile>(timing,RecoveryTiming::down,[&] {
        return decimate(storage_.fir_.data(),down_.current(),symmetric_);
    });
    step(1);
    step(2);
    step(3);
    if (!std::isfinite(result)) {
        clear();
        ++counters_.resets;
        return 0;
    }
    counters_.clamps += std::abs(result)>1;
    return float(tidy(std::clamp(result,-1.,1.)));
}

float RecoveredRat::process(float volts) noexcept { return run<false>(volts,nullptr); }
float RecoveredRat::processProfile(float volts, RecoveryTiming& timing) noexcept {
    return run<true>(volts,&timing);
}
}
