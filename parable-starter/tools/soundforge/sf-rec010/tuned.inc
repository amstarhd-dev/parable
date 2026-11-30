
namespace parable::dsp {
namespace {

double signedLookup(const rat_detail::ClipStage& c, double source) noexcept {
    constexpr unsigned high=rat_detail::ClipStage::kTable-1;
    const double p=std::clamp(source,-16.,16.)*64.+high/2;
    const auto i=static_cast<unsigned>(p);
    if (i>=high) return c.inverse.back();
    const double a=c.inverse[i];
    return a+(p-i)*(double(c.inverse[i+1])-a);
}

#if defined(RAT_REC010_ORDERED)
// The x86 FMA build of PR108 rounds products separately in the vectorized
// legacy loop. ARM uses contractions in its ordered recurrence.
#if defined(__x86_64__) && defined(__FMA__) && defined(__GNUC__)
#pragma GCC push_options
#pragma GCC optimize ("fp-contract=off")
#endif
template<unsigned Order>
double ordered(rat_detail::Filter& f, double x) noexcept {
    double sum=0;
    for (unsigned k=0;k<Order;++k) {
        const double old=f.x[k];
        f.x[k]=x;
        sum+=f.b[k]*x;
        x=old;
    }
    sum+=f.b[Order]*x;
    double y=f.y[0];
    for (unsigned k=1;k<Order;++k) {
        const double old=f.y[k];
        f.y[k]=y;
        sum-=f.a[k]*y;
        y=old;
    }
    sum-=f.a[Order]*y;
    return f.y[0]=tidy(sum);
}
#if defined(__x86_64__) && defined(__FMA__) && defined(__GNUC__)
#pragma GCC pop_options
#endif
#endif

#if defined(RAT_REC010_MIXED)
double mixedDecimate(const float* taps, const float* h, bool symmetric) noexcept {
    if (!symmetric) return decimate(taps,h,false);
    constexpr std::size_t mid=Rat::kTaps/2;
    float a=0,b=0,c=0,d=0;
    const auto product=[&](std::size_t k) { return taps[k]*(h[k]+h[2*mid-k]); };
    for (std::size_t k=0;k<mid;k+=4) {
        a+=product(k);
        b+=product(k+1);
        c+=product(k+2);
        d+=product(k+3);
    }
    return ((double(a)+b)+(double(c)+d))+taps[mid]*h[mid];
}
#endif
}

void RecoveredRat::prepareTuned() noexcept {
    const auto& c=storage_.clipper_;
    histTone_=c.toneG*c.toneInv;
    histGate_=c.gateG*c.toneInv;
    portIn_=c.portR*c.sourceG;
    portLoad_=c.portR*c.filterG;
    jackGain_=c.outG*c.bottomR;
}

[[gnu::noinline]] double RecoveredRat::tunedClip(double source) noexcept {
    auto& c=storage_.clipper_;
    const double sourceDelta=source-c.zCoupling;
    const double history=histTone_*c.zTone+histGate_*c.zGate;
    const double clip=signedLookup(c,portIn_*sourceDelta+portLoad_*history);
    const double tone=c.toneInput*clip+history;
    const double gateDelta=tone-c.zGate;
    const double gate=gateRatio_*gateDelta;
    const double outDelta=gate-c.zOut;
    // Each series companion's coefficients sum to one in real arithmetic.
    // Reuse the port differences in z += terminal*(u-z).
    c.zCoupling=tidy(c.zCoupling+coupling_.terminal*(sourceDelta-clip));
    c.zTone=tidy(2*tone-c.zTone);
    c.zGate=tidy(c.zGate+gate_.terminal*gateDelta);
    c.zOut=tidy(c.zOut+output_.terminal*outDelta);
    c.clip=float(clip);
    c.tone=float(tone);
    return tidy(jackGain_*outDelta);
}
}
