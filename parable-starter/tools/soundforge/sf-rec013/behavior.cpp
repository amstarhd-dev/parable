#include "behavior.h"
#include "generated/identified.h"
#include <algorithm>
#include <cmath>

namespace parable::dsp {
namespace {
namespace fit=identified;
constexpr double pi=3.14159265358979323846;
constexpr float rate=48000;
constexpr float inner=2*rate;

float alpha(double p,double fs) {
    return float(p/(2*fs+p));
}
double levelControl(const double (&v)[9],double l) {
    for(unsigned k=1;k<9;++k) {
        if(l<=fit::level[k]) {
            const auto mix=std::max(0.,(l-fit::level[k-1])/(fit::level[k]-fit::level[k-1]));
            return v[k-1]+mix*(v[k]-v[k-1]);
        }
    }
    return v[8];
}
bool inRange(float x) {return x>=0 && x<=1;}
}

template<bool Correction>
bool BehavioralTs808<Correction>::prepare(float fs,Ts808Controls settings) noexcept {
    if(fs!=rate || settings.openD2 ||
       !inRange(settings.drive) || !inRange(settings.tone) || !inRange(settings.level))
        return false;
    inGain_=float(fit::input[0]);
    inputLo_.alpha=alpha(fit::input[1],rate);
    inputHi_.alpha=alpha(fit::input[2],rate);
    emphasis_.alpha=alpha(fit::selective[1],inner);
    emphasisGain_=float(1e6*fit::selective[0]);
    level_.alpha=alpha(levelControl(fit::one_rad_s,settings.level),rate);
    jackGain_=float(settings.level*levelControl(fit::one_gain,settings.level)*.25);

    const auto& t=fit::tone;
    const double u=settings.tone;
    const double tau=t[3]+t[4]*u*(1-u);
    const double b=tau+t[5]*u;
    const double d1=(t[0]*tau+t[1]+(1-u)*t[2])/t[0];
    const double d2=t[1]*tau/t[0];
    const double slow=.5*(d1+std::sqrt(std::max(0.,d1*d1-4*d2)));
    const double fast=d2/slow;
    toneGain_=float(1/t[0]);
    toneLead_=float(b/slow);
    toneLo_.alpha=alpha(1/slow,inner);
    toneHi_.alpha=alpha(1/fast,inner);

    const double drive=std::expm1(std::log(20.)*settings.drive)/19;
    memoryConductance_=Correction ? float(1e6*inner*fit::amp_model_memory_F) : 0;
    const double g=1e6/(fit::feedback_ohm[0]+fit::feedback_ohm[1]*drive)+memoryConductance_;
    map_[0]={};
    for(unsigned i=1;i<=Cells;++i) {
        const double x=CellScale*double(i)*i;
        double lo=0, hi=.9;
        for(unsigned bisect=0;bisect<35;++bisect) {
            const double v=(lo+hi)*.5;
            const double current=g*v+2e6*fit::isat_A*std::sinh(v/fit::thermal_V);
            if(current<x)lo=v;else hi=v;
        }
        const float v=float((lo+hi)*.5);
        map_[i]={v,map_[i-1].area+(.5f*CellScale)*(2*i-1)*(map_[i-1].value+v)};
    }

    if constexpr(Correction) {
        // Same physical cutoff and duration as the frozen 16x FIR.
        constexpr double cutoff=.2;
        double sum=0;
        for(unsigned i=0;i<=48;++i) {
            const double k=double(i)-48, angle=2*pi*i/96;
            const double ideal=k==0 ? 2*cutoff : std::sin(2*pi*cutoff*k)/(pi*k);
            fir_[i]=fir_[96-i]=float(ideal*(.42-.5*std::cos(angle)+.08*std::cos(2*angle)));
            sum+=fir_[i]*(i==48?1.:2.);
        }
        for(auto& v:fir_)v=float(v/sum);
    } else {
        // Same 31-tap half-band as the historical probe.
        double sum=.5;
        for(unsigned i=0;i<fir_.size();++i) {
            const double k=2.*i-15, angle=2*pi*i/15;
            fir_[i]=float(std::sin(pi*.5*k)/(pi*k)*(.42-.5*std::cos(angle)+.08*std::cos(2*angle)));
            sum+=2*fir_[i];
        }
        center_=float(.5/sum);
        for(auto& v:fir_)v=float(v/sum);
    }
    prepared_=true;
    reset();
    return true;
}

template<bool Correction>
void BehavioralTs808<Correction>::clear() noexcept {
    inputLo_.state=inputHi_.state=emphasis_.state=toneLo_.state=toneHi_.state=level_.state=0;
    up_={};even_={};odd_={};
    previousCurrent_=previousArea_=previousV_=previousDry_=0;
}

template<bool Correction>
void BehavioralTs808<Correction>::reset() noexcept {
    clear();
    faults_=clips_=overload_=invalid_=0;
    running_=prepared_;
}

template<bool Correction>
float BehavioralTs808<Correction>::sumEven(const Ring<16>& buffer) const noexcept {
    const auto* x=buffer.recent();
    float value=0;
    for(unsigned k=0;k<8;++k)value+=(x[k]+x[15-k])*fir_[k];
    return value;
}

template<bool Correction>
float BehavioralTs808<Correction>::step(float x) noexcept {
    float demand=emphasisGain_*emphasis_.high(x);
    if constexpr(Correction)demand+=memoryConductance_*previousV_;
    const float load=std::clamp(demand,-1024.f,1024.f);
    const float magnitude=std::abs(load);
    const unsigned k=std::min(unsigned(std::sqrt(magnitude/CellScale)),Cells-1);
    const float dx=magnitude-CellScale*float(k*k);
    const auto e=map_[k], n=map_[k+1];
    const float v=e.value+dx/((2*k+1)*CellScale)*(n.value-e.value);
    const float endpoint=std::copysign(v,load);
    const float area=e.area+.5f*dx*(e.value+v);
    const float delta=load-previousCurrent_;
    const float average=std::abs(delta)>1e-4f*(1+magnitude)
        ? (area-previousArea_)/delta : .5f*(endpoint+previousV_);
    const float full=.5f*(x+previousDry_)+average;
    previousCurrent_=load;previousArea_=area;previousV_=endpoint;previousDry_=x;

    const float low=toneLo_.low(full);
    return toneGain_*toneHi_.low(low+toneLead_*(full-low));
}

template<bool Correction>
float BehavioralTs808<Correction>::process(float volts) noexcept {
    if(!running_)return 0;
    if(!std::isfinite(volts)) {++invalid_;return 0;}
    if(std::abs(volts)>2) {volts=std::clamp(volts,-2.f,2.f);++overload_;}
    const float input=inGain_*inputHi_.high(inputLo_.high(volts));
    up_.push(input);
    float y=0;
    if constexpr(Correction) {
        const float* x=up_.recent();
        float a=0,b=0;
        for(unsigned i=0;i<48;++i) {
            a+=x[i]*fir_[2*i];
            b+=x[i]*fir_[2*i+1];
        }
        a+=x[48]*fir_[96];
        even_.push(step(2*a));
        const float* h=even_.recent();
        float s0=0,s1=0,s2=0,s3=0;
        for(unsigned k=0;k<48;k+=4) {
            s0+=(h[k]+h[96-k])*fir_[k];
            s1+=(h[k+1]+h[95-k])*fir_[k+1];
            s2+=(h[k+2]+h[94-k])*fir_[k+2];
            s3+=(h[k+3]+h[93-k])*fir_[k+3];
        }
        y=(s0+s1)+(s2+s3)+h[48]*fir_[48];
        even_.push(step(2*b));
    } else {
        even_.push(step(2*sumEven(up_)));
        y=sumEven(even_)+center_*odd_.recent()[7];
        odd_.push(step(2*center_*up_.recent()[7]));
    }
    const float result=jackGain_*level_.high(y);
    if(!std::isfinite(result)){++faults_;clear();return 0;}
    if(std::abs(result)>1)++clips_;
    return std::clamp(result,-1.f,1.f);
}

template class BehavioralTs808<false>;
template class BehavioralTs808<true>;
}
