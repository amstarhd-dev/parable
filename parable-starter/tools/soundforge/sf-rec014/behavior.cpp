#include "behavior.h"
#include "generated/identified.h"

#include <algorithm>
#include <cmath>

namespace parable::dsp {
namespace {
namespace fit=rat14fit;
constexpr double pi=3.14159265358979323846264;
constexpr float rate=48000;
bool control(float v) {return v>=0 && v<=1;}
double pot(double u,double shape) {return std::expm1(std::log(shape)*u)/(shape-1);}
float pole(double timeConstant,double k) {return float(1/(1+k*timeConstant));}
}

template<unsigned F>
bool BehavioralRat<F>::prepare(RatControls p) noexcept {
    if(!control(p.distortion)||!control(p.filter)||!control(p.volume))return false;
    const double inner=F*rate,k=2*inner;
    inputGain_=float(fit::input[0]);
    inputHigh_.alpha=pole(1/fit::input[1],k);
    inputLow_.alpha=pole(1/fit::input[2],k);

    const auto& h=fit::feedback;
    const double r=h[4]*pot(p.distortion,h[5]);
    shelfBass_.alpha=pole(1/h[1],k);
    shelfTreble_.alpha=pole(1/h[3],k);
    bassWeight_=float(r*h[0]*(1-shelfBass_.alpha));
    trebleWeight_=float(r*h[2]*(1-shelfTreble_.alpha));
    feedbackCap_.alpha=pole(r*h[6],k);
    combinedWeight_=bassWeight_+trebleWeight_;
    feedbackTail_=1-feedbackCap_.alpha;
    const double instantaneous=1+feedbackCap_.alpha*combinedWeight_;
    invDrive_=float(1/instantaneous);
    const double integration=h[8]/k;
    ampPole_=float(1/(1+integration*(1/h[7]+1/instantaneous)));
    ampInput_=float(integration*ampPole_);
    slew_=float(300000./inner);

    const auto& color=fit::color;
    const double gf=1/(color[0]+color[1]*pot(p.filter,color[2]));
    const double gt=k*color[3];
    const auto& j=fit::jack;
    const double gateResistance=color[5]/color[4];
    const double gg=1/(gateResistance+1/(k*color[4]));
    const double sourceResistance=fit::source_ohm+1/(k*fit::coupling_F);
    const double gs=1/sourceResistance;
    const double toneScale=1/(gf+gt+gg);
    const double portR=1/(gs+gf-gf*gf*toneScale);
    sourceWeight_=float(portR*gs);
    loading_=float(portR*gf);
    drivenTone_=float(gf*toneScale);
    toneWeight_=float(gt*toneScale);
    gateWeight_=float(gg*toneScale);
    gateNorm_=float(gateResistance*gg);
    gate_.alpha=pole(color[5],k);
    couplingAlpha_=float(2/(1+k*fit::coupling_F*fit::source_ohm));

    const double bottom=j[2]*p.volume/(1+j[3]*p.volume);
    const double rout=j[0]+j[2]*(1-p.volume)+bottom;
    outGain_=float(.25*bottom/rout);
    output_.alpha=pole(rout*j[4],2*rate);

    map_[0]=0;
    for(unsigned i=1;i<=points;++i) {
        const double demand=i/64.;
        double lo=0,hi=.8;
        for(unsigned step=0;step<28;++step) {
            const double v=(lo+hi)*.5;
            const double current=2*fit::Is_A*std::sinh(v/fit::nV_V);
            if(v+portR*current<demand)lo=v;else hi=v;
        }
        map_[i]=float((lo+hi)*.5);
    }

    double sum=0;
    const double cutoff=.4/F;
    for(unsigned k0=0;k0<=center;++k0) {
        const double n=double(k0)-center, phi=2*pi*k0/(taps-1);
        const double coef=(n==0?2*cutoff:std::sin(2*pi*cutoff*n)/(pi*n))
            *(.42-.5*std::cos(phi)+.08*std::cos(2*phi));
        fir_[k0]=fir_[taps-1-k0]=float(coef);
        sum+=(k0==center?1:2)*coef;
    }
    for(auto& v:fir_)v=float(v/sum);
    prepared_=true;
    reset();
    return true;
}

template<unsigned F>
void BehavioralRat<F>::clear() noexcept {
    inputLow_.state=inputHigh_.state=shelfBass_.state=shelfTreble_.state=feedbackCap_.state=0;
    gate_.state=output_.state=ampState_=limited_=coupling_=toneState_=0;
    up_={};
    down_={};
}

template<unsigned F>
void BehavioralRat<F>::reset() noexcept {
    clear();
    counts_={};
    running_=prepared_;
}

template<unsigned F>
float BehavioralRat<F>::drive(float x) noexcept {
    const float conditioned=inputGain_*inputHigh_.high(inputLow_.low(x));
    // Algebraic elimination of the direct gain inside the measured finite-bandwidth loop.
    const float shelfHistory=bassWeight_*shelfBass_.state+trebleWeight_*shelfTreble_.state;
    const float dynamic=feedbackTail_*feedbackCap_.state-feedbackCap_.alpha*shelfHistory;
    const float demand=ampPole_*ampState_+ampInput_*(conditioned+invDrive_*dynamic);
    const float error=invDrive_*(demand-dynamic);
    const float shelves=combinedWeight_*error-shelfHistory;
    shelfBass_.low(error);
    shelfTreble_.low(error);
    feedbackCap_.low(shelves);
    ampState_=2*demand-ampState_;
    const float target=std::clamp(demand,-4.f,4.f);
    limited_+=std::clamp(target-limited_,-slew_,slew_);
    return limited_;
}

template<unsigned F>
float BehavioralRat<F>::load(float amplifier) noexcept {
    // Eliminate the loaded Filter node before querying the monotone diode port.
    const float history=toneWeight_*toneState_+gateWeight_*gate_.state;
    const float source=amplifier-coupling_;
    const float demand=sourceWeight_*source+loading_*history;
    const float position=std::min(64*std::abs(demand),float(points));
    const unsigned i=std::min(unsigned(position),points-1);
    const float conductive=map_[i]+(position-i)*(map_[i+1]-map_[i]);
    const float clip=std::copysign(conductive,demand);
    const float tone=drivenTone_*clip+history;
    coupling_+=couplingAlpha_*(source-clip);
    toneState_=2*tone-toneState_;
    // The gate high-pass supplies its memory to the same loaded network.
    const float output=gateNorm_*(tone-gate_.state);
    gate_.state+=2*gate_.alpha*(tone-gate_.state);
    return output;
}

template<unsigned F>
void BehavioralRat<F>::interpolate(float x,std::array<float,F>& phases) noexcept {
    up_.push(x);
    const auto* s=up_.samples();
    for(unsigned i=0;i<24;++i)
        phases[0]+=(s[i]+s[48-i])*fir_[F*i];
    phases[0]+=s[24]*fir_[center];
    if constexpr(F==2) {
        for(unsigned i=0;i<24;++i)phases[1]+=(s[i]+s[47-i])*fir_[2*i+1];
    } else {
        float p1=0,p3=0;
        for(unsigned i=0;i<24;++i) {
            const float a=s[i],b=s[47-i],c=fir_[4*i+1],d=fir_[4*(47-i)+1];
            p1+=a*c+b*d;
            p3+=a*d+b*c;
            phases[2]+=(a+b)*fir_[4*i+2];
        }
        phases[1]=p1;
        phases[3]=p3;
    }
}

template<unsigned F>
float BehavioralRat<F>::decimate() noexcept {
    const auto* s=down_.samples();
    float a=0,b=0,c=0,d=0;
    const auto pair=[&](unsigned i) {return (s[i]+s[taps-1-i])*fir_[i];};
    if constexpr(F==4) {
        // Ideal sinc zeroes are at offsets divisible by 5 from tap 96.
        // The stored round-off residues are below 1e-16 at those indices.
        for(unsigned i=0;i<95;i+=5) {
            a+=pair(i);
            b+=pair(i+2);
            c+=pair(i+3);
            d+=pair(i+4);
        }
        a+=pair(95);
    } else {
        for(unsigned i=0;i<center;i+=4) {
            a+=pair(i);
            b+=pair(i+1);
            c+=pair(i+2);
            d+=pair(i+3);
        }
    }
    return (a+b)+(c+d)+s[center]*fir_[center];
}

template<unsigned F>
float BehavioralRat<F>::process(float x) noexcept {
    if(!running_)return 0;
    if(!std::isfinite(x)){++counts_.invalid;return 0;}
    if(std::abs(x)>4){++counts_.overload;x=std::clamp(x,-4.f,4.f);}
    std::array<float,F> phases{};
    interpolate(x,phases);
    down_.push(load(drive(F*phases[0])));
    const float y=outGain_*output_.high(decimate());
    for(unsigned p=1;p<F;++p)down_.push(load(drive(F*phases[p])));
    if(!std::isfinite(y) || !std::isfinite(ampState_)){
        ++counts_.resets;clear();return 0;
    }
    if(std::abs(y)>1)++counts_.clamps;
    return std::clamp(y,-1.f,1.f);
}

template class BehavioralRat<2>;
#if defined(REC014_CORRECTION)
template class BehavioralRat<4>;
#endif
}
