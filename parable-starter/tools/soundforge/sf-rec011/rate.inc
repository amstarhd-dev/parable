
#include "rate.h"

namespace parable::dsp {

template<unsigned F,bool Local>
bool RateRat<F,Local>::configure(RatControls settings) noexcept {
    for(float c:{settings.distortion,settings.filter,settings.volume})
        if(!(c>=0 && c<=1)) return false;
    constexpr double fs=48000.*F;
    const RatCircuit c;
    if (!rat_detail::preparePreamp(input_,gain_,48000.*preFactor,settings,c)) return false;
    clip_.prepare(fs,settings,c);
    rail_=c.supplyVolts/2-c.railMarginVolts;
    slewStep_=c.opampSlewVoltsPerUs*1e6/fs;
    gateRatio_=clip_.gateR*clip_.gateG;
    zCouplingStep_=2*(1-clip_.clipR*clip_.sourceG);
    zGateStep_=2*(1-gateRatio_);
    zOutStep_=2*(1-clip_.outR*clip_.outG);
    toneHistory_=clip_.toneG*clip_.toneInv;
    gateHistory_=clip_.gateG*clip_.toneInv;
    portInput_=clip_.portR*clip_.sourceG;
    portLoad_=clip_.portR*clip_.filterG;
    jackScale_=clip_.outG*clip_.bottomR;
    const auto fir=[](auto& values,double sampleRate) {
        double sum=0;
        const double cutoff=19200./sampleRate;
        for(unsigned k=0;k<values.size();++k) {
            const double n=double(k)-(values.size()-1)/2.;
            const double ideal=n==0 ? 2*cutoff : std::sin(2*pi*cutoff*n)/(pi*n);
            const double angle=2*pi*k/(values.size()-1);
            values[k]=float(ideal*(.42-.5*std::cos(angle)+.08*std::cos(2*angle)));
            sum+=values[k];
        }
        for(auto& k:values) k=float(k/sum);
    };
    fir(taps_,fs);
    if constexpr(Local) {
        fir(lowerTaps_,96000.);
        // The integer phase is a pure four-input-tick delay. The odd
        // phase is normalized separately to unity at DC.
        double sum=0;
        for(unsigned k=0;k<8;++k) {
            const int offset=int(2*k+1)-8;
            const double phase=2*pi*(2*k+1)/16;
            reconstruction_[k]=std::sin(pi*.5*offset)/(pi*offset)*
                (.42-.5*std::cos(phase)+.08*std::cos(2*phase));
            sum+=reconstruction_[k];
        }
        for(auto& v:reconstruction_) v/=sum;
    }
    symmetric_=true;
    for(unsigned k=0;k<taps/2;++k)
        symmetric_ &= taps_[k]==taps_[taps-1-k];
    prepared_=true;
    reset();
    return true;
}

template<unsigned F,bool Local>
void RateRat<F,Local>::clear() noexcept {
    input_.reset();gain_.reset();clip_.reset();
    up_.clear();down_.clear();
    opamp_=0;nodes_={};railRun_=slewRun_=0;
    linear_.fill(0);linearHead_=0;
}

template<unsigned F,bool Local>
void RateRat<F,Local>::reset() noexcept { clear();counts_={}; }

template<unsigned F,bool Local>
double RateRat<F,Local>::preamp(double input) noexcept {
    const double pre=ordered<2>(input_,input);
    return gain_.order==4 ? ordered<4>(gain_,pre) : gain_.process(pre);
}

template<unsigned F,bool Local>
[[gnu::noinline]] double RateRat<F,Local>::tick(double ideal, RateProbe probe) noexcept {
    if(!std::isfinite(ideal) || std::abs(ideal)>1e6) { clear();++counts_.resets;return 0; }
    const double target=std::clamp(ideal,-rail_,rail_);
    const double change=target-opamp_;
    const double step=std::clamp(change,-slewStep_,slewStep_);
    const double op=opamp_+step;
    opamp_=tidy(op);
    const bool r=ideal!=target,s=change!=step;
    counts_.railEvents+=r && !railRun_;
    counts_.slewEvents+=s && !slewRun_;
    railRun_=r ? railRun_+1 : 0;
    slewRun_=s ? slewRun_+1 : 0;
    counts_.longestRail=std::max(counts_.longestRail,railRun_);
    counts_.longestSlew=std::max(counts_.longestSlew,slewRun_);
    ++counts_.ticks;
    counts_.rails+=r;counts_.slew+=s;
    counts_.peakOpamp=std::max(counts_.peakOpamp,std::abs(op));
    counts_.maxStep=std::max(counts_.maxStep,std::abs(step));

    auto& c=clip_;
    const double sourceDelta=op-c.zCoupling;
    const double hist=toneHistory_*c.zTone+gateHistory_*c.zGate;
    const double v=signedLookup(c,portInput_*sourceDelta+portLoad_*hist);
    const double tone=c.toneInput*v+hist;
    const double gateDelta=tone-c.zGate;
    const double gate=gateRatio_*gateDelta;
    const double outDelta=gate-c.zOut;
    c.zCoupling=tidy(c.zCoupling+zCouplingStep_*(sourceDelta-v));
    c.zTone=tidy(2*tone-c.zTone);
    c.zGate=tidy(c.zGate+zGateStep_*gateDelta);
    c.zOut=tidy(c.zOut+zOutStep_*outDelta);
    c.clip=float(v);c.tone=float(tone);
    const double jack=tidy(jackScale_*outDelta);
    nodes_={float(ideal),float(op),c.clip,c.tone,float(jack)};
    if (probe==RateProbe::rail) return op/4;
    if (probe==RateProbe::diode) return v/4;
    return jack/4;
}

template<unsigned F,bool Local>
double RateRat<F,Local>::downsample() const noexcept {
    const float* h=down_.samples();
    constexpr unsigned mid=taps/2;
    if (symmetric_ && (F==2 || Local)) {
        float a=0,b=0,c=0,d=0;
        const auto product=[&](unsigned k) { return taps_[k]*(h[k]+h[2*mid-k]); };
        for(unsigned k=0;k<mid;k+=4) {
            a+=product(k);b+=product(k+1);c+=product(k+2);d+=product(k+3);
        }
        return ((double(a)+b)+(double(c)+d))+taps_[mid]*h[mid];
    }
    // Higher-rate offline stage uses binary64 accumulation to avoid
    // confusing summation drift with alias convergence.
    double sum=0;
    if(symmetric_) {
        for(unsigned k=0;k<mid;++k) sum+=double(taps_[k])*(double(h[k])+h[2*mid-k]);
        return sum+double(taps_[mid])*h[mid];
    }
    for(unsigned k=0;k<taps;++k) sum+=double(taps_[k])*h[k];
    return sum;
}

template<unsigned F,bool Local>
float RateRat<F,Local>::process(float input, RateProbe probe) noexcept {
    if(!prepared_) return 0;
    if(!std::isfinite(input)) { ++counts_.containment;return 0; }
    counts_.containment+=std::abs(input)>4;
    const float x=float(tidy(std::clamp(double(input),-4.,4.)));
    up_.step();up_.write(x);
    std::array<float,preFactor> p{};
    const float* h=up_.samples();
    const float* coefficients=Local ? lowerTaps_.data() : taps_.data();
    for(unsigned k=0;k<48;++k) {
        const float v=h[k];
        for(unsigned phase=0;phase<preFactor;++phase)
            p[phase]=accumulateTap(v,coefficients[preFactor*k+phase],p[phase]);
    }
    p[0]=accumulateTap(h[48],coefficients[preFactor*48],p[0]);
    const auto resets=counts_.resets;
    double result=0;
    const auto push=[&](double ideal,bool capture) {
        down_.step();
        down_.write(float(tidy(tick(ideal,probe))));
        if(capture) result=downsample();
    };
    for(unsigned phase=0;phase<preFactor;++phase) {
        const float y=counts_.resets==resets ? p[phase] : 0;
        const double ideal=preamp(double(y)*preFactor);
        if constexpr(Local) {
            if(!std::isfinite(ideal) || std::abs(ideal)>1e6) {
                clear();++counts_.resets;return 0;
            }
            linearHead_=(linearHead_+7)&7;
            linear_[linearHead_]=ideal;
            double half=0;
            for(unsigned k=0;k<8;++k)
                half+=reconstruction_[k]*linear_[(linearHead_+k)&7];
            push(linear_[(linearHead_+4)&7],phase==0);
            push(half,false);
        } else push(ideal,phase==0);
    }
    if(!std::isfinite(result)) { clear();++counts_.resets;return 0; }
    counts_.clamps+=std::abs(result)>1;
    return float(tidy(std::clamp(result,-1.,1.)));
}

template class RateRat<2>;
#if defined(RAT_LOCAL_4X) && defined(RAT_RATE_ARM)
template class RateRat<4,true>;
#endif
#if !defined(RAT_RATE_ARM)
template class RateRat<4>;
template class RateRat<4,true>;
template class RateRat<16>;
template class RateRat<32>;
template class RateRat<64>;
#endif
}
