#include "behavior.h"
#include "generated/identified.h"

#include <algorithm>
#include <cmath>

namespace parable::dsp {
namespace {
namespace fit=muff15fit;
constexpr double pi=3.14159265358979323846264;
constexpr double stepRate=192000.,companion=2*stepRate,forwardBeta=300;
bool valid(float x) {return x>=0 && x<=1;}

template<typename A,typename B>
double dot(const A& a,const B& b) {
    double y=0;
    for(unsigned i=0;i<a.size();++i)y+=a[i]*b[i];
    return y;
}
template<std::size_t N>
using Matrix=std::array<std::array<double,N>,N>;

template<std::size_t N>
void resistor(Matrix<N>& a,unsigned node,int other,double inverse) {
    a[node][node]+=inverse;
    if(other>=0) {
        a[node][other]-=inverse;
        a[other][node]-=inverse;
        a[other][other]+=inverse;
    }
}
template<std::size_t N>
Matrix<N> amplifier(unsigned index) {
    Matrix<N> m{};
    resistor(m,0,-1,1/(index==0?47000.:100000.));
    resistor(m,1,-1,1/(index==3?15000.:10000.));
    if(index==3)resistor(m,0,-1,1/430000.);
    else resistor(m,0,1,1/470000.);
    return m;
}
template<std::size_t N>
Matrix<N> inverse(Matrix<N> a) {
    Matrix<N> inv{};
    for(unsigned i=0;i<N;++i)inv[i][i]=1;
    for(unsigned j=0;j<N;++j) {
        // Pivoted stopped-side elimination for at most four linear nodes.
        unsigned pivot=j;
        for(unsigned i=j+1;i<N;++i)
            if(std::abs(a[i][j])>std::abs(a[pivot][j]))pivot=i;
        std::swap(a[j],a[pivot]);
        std::swap(inv[j],inv[pivot]);
        const double scale=1/a[j][j];
        for(unsigned h=0;h<N;++h) {a[j][h]*=scale;inv[j][h]*=scale;}
        for(unsigned i=0;i<N;++i)if(i!=j) {
            const double ratio=a[i][j];
            for(unsigned h=0;h<N;++h){a[i][h]-=ratio*a[j][h];inv[i][h]-=ratio*inv[j][h];}
        }
    }
    return inv;
}

template<typename Table>
float lookup(const Table& y,float index) noexcept {
    // Treat a failed predictor as the first entry before integral conversion.
    const float position=index>=0 ? std::min(index,float(y.size()-1)) : 0;
    const auto i=std::min(unsigned(position),unsigned(y.size()-2));
    return y[i]+(position-i)*(y[i+1]-y[i]);
}
}

template<bool Correction>
template<unsigned N,unsigned K,unsigned Q>
void BehavioralMuff<Correction>::Cell<N,K,Q>::configure(
    const std::array<Cap<N>,K>& caps,std::array<std::array<double,N>,N> a,
    const std::array<double,N>& out,double outputScale) noexcept {
    std::array<double,K> g{};
    for(unsigned k=0;k<K;++k) {
        const auto& cap=caps[k];
        g[k]=1/(cap.series+1/(companion*cap.farads));
        for(unsigned i=0;i<N;++i)for(unsigned j=0;j<N;++j)
            a[i][j]+=g[k]*cap.incidence[i]*cap.incidence[j];
    }
    if constexpr(clipped) {
        // The two clipping transistor cells use the measured loaded slope at DC.
        const double gm=1/(fit::effective_emitter_ohm[Q]+fit::nV_V[Q]/fit::bias_forward_A[Q]);
        a[0][0]+=gm/forwardBeta;
        a[1][0]+=gm;
    }
    const auto inv=inverse(a);
    source={};
    for(unsigned n=0;n<N;++n)for(unsigned k=0;k<K;++k) {
        const auto& cap=caps[k];
        const auto h=g[k]*dot(inv[n],cap.incidence);
        history[n][k]=float(h);
        source[n]-=float(h*cap.input);
    }
    for(unsigned k=0;k<K;++k)advance[k]=float(2*(1-caps[k].series*g[k]));
    for(unsigned n=0;n<N;++n)
        observation[n]=float(out[n]+outputScale*g[K-1]*caps[K-1].incidence[n]);
    tailObservation=float(-outputScale*g[K-1]);
    saturatedFloor=float(.15-fit::bias_collector_V[Q]);

    if constexpr(clipped) {
        for(unsigned n=0;n<N;++n)terminal[n]=float(inv[n][0]-inv[n][1]);
        constexpr double cap=1e-6;
        const double r=1/(companion*cap);
        const double conductance=1/(terminal[0]-terminal[1]+r);
        diodeAdvance=float(2*r);
        // Store the inverse *voltage*. Current extends safely beyond the
        // fitted tabulation using the dominant loaded-resistance term.
        for(unsigned j=0;j<mapSize;++j) {
            const double target=j<=256 ? j/256. : 1.+(j-256)/8.;
            double lo=0,hi=1.2;
            for(unsigned i=0;i<27;++i) {
                const double v=(lo+hi)*.5;
                const double requested=v+2*fit::diode[0]*std::sinh(v/fit::diode[1])/conductance;
                if(requested<target)lo=v;else hi=v;
            }
            table[j]=j?float((lo+hi)*.5):0;
        }
        // Saturated port demand has an affine current term. The first
        // coefficient is scaled after the inverse voltage is subtracted.
        capPortConductance=float(conductance);
    } else {
        for(unsigned n=0;n<N;++n)terminal[n]=float(inv[n][0]/forwardBeta+inv[n][1]);
        const double r=fit::effective_emitter_ohm[Q]+terminal[0];
        const double bias=fit::bias_forward_A[Q],thermal=fit::nV_V[Q],isat=fit::Is_A[Q];
        for(unsigned j=0;j<mapSize;++j) {
            const double target=(double(j)-256)/128.;
            double lo=-bias,hi=.02;
            for(unsigned i=0;i<37;++i) {
                const double delta=(lo+hi)*.5;
                const double voltage=r*delta+thermal*std::log((delta+bias+isat)/(bias+isat));
                if(voltage<target)lo=delta;else hi=delta;
            }
            table[j]=j==256?0:float((lo+hi)*.5);
        }
    }
    clear();
}

template<bool Correction>
template<unsigned N,unsigned K,unsigned Q>
std::array<float,N> BehavioralMuff<Correction>::Cell<N,K,Q>::open(float x,float sharedHistory) const noexcept {
    std::array<float,N> n{};
    for(unsigned i=0;i<N;++i) {
        float v=source[i]*x+history[i][K-1]*sharedHistory;
        for(unsigned j=0;j<K-1;++j)v+=history[i][j]*z[j];
        n[i]=v;
    }
    return n;
}

template<bool Correction>
template<unsigned N,unsigned K,unsigned Q>
float BehavioralMuff<Correction>::Cell<N,K,Q>::branchCurrent(const std::array<float,N>& n) const noexcept {
    if constexpr(clipped) {
        const float demand=n[0]-n[1]-diodeState;
        const float amplitude=std::abs(demand);
        const float index=amplitude<1 ? amplitude*256 : 256+8*(amplitude-1);
        const float voltage=std::copysign(lookup(table,index),demand);
        return capPortConductance*(demand-voltage);
    } else {
        return lookup(table,n[0]*128+256);
    }
}

template<bool Correction>
template<unsigned N,unsigned K,unsigned Q>
std::array<float,N> BehavioralMuff<Correction>::Cell<N,K,Q>::loaded(std::array<float,N> n,float current) const noexcept {
    for(unsigned i=0;i<N;++i)n[i]-=terminal[i]*current;
    if constexpr(!clipped)n[1]=std::max(n[1],saturatedFloor);
    return n;
}

template<bool Correction>
template<unsigned N,unsigned K,unsigned Q>
float BehavioralMuff<Correction>::Cell<N,K,Q>::observe(const std::array<float,N>& n,float last) const noexcept {
    if constexpr(Q==0)return n[2];
    if constexpr(Q==1)return n[1];
    if constexpr(Q==2)return observation[2]*n[2]+observation[3]*n[3]+tailObservation*last;
    if constexpr(Q==3)return observation[1]*n[1]+tailObservation*last;
}

template<bool Correction>
template<unsigned N,unsigned K,unsigned Q>
float BehavioralMuff<Correction>::Cell<N,K,Q>::commit(float x,float last,
                                                      const std::array<float,N>& n,float current) noexcept {
    if constexpr(clipped)diodeState+=diodeAdvance*current;
    const float out=observe(n,last);
    z[0]+=advance[0]*(x-n[0]-z[0]);
    if constexpr(Q==3) {
        z[1]+=advance[1]*(n[1]-z[1]);
    } else {
        z[1]+=advance[1]*(n[0]-n[1]-z[1]);
        if constexpr(Q==0)z[2]+=advance[2]*(n[1]-n[2]-z[2]);
        if constexpr(Q==2) {
            z[2]+=advance[2]*(n[2]-z[2]);
            z[3]+=advance[3]*(n[1]-n[3]-z[3]);
        }
    }
    return out;
}

template<bool Correction>
template<unsigned N,unsigned K,unsigned Q>
float BehavioralMuff<Correction>::Cell<N,K,Q>::advanceSample(float x,float sharedHistory) noexcept {
    const float last=borrowed ? sharedHistory : z[K-1];
    const auto n=open(x,last);
    const float current=branchCurrent(n);
    return commit(x,last,loaded(n,current),current);
}

template<bool Correction>
bool BehavioralMuff<Correction>::prepare(MuffConfig p) noexcept {
    if(p.highR15 || !valid(p.sustain)||!valid(p.tone)||!valid(p.volume))return false;
    const double sustain=p.sustain,tone=p.tone,volume=p.volume;
    const auto& load=fit::sustain_load;
    const auto& q2=fit::Q3_load;
    const auto& color=fit::tone;
    const double rw=100000*tone*(1-tone);
    const double bottom=100000*volume/(1+.1*volume);
    const double c4=Correction ? fit::input_charge[0] : load[0];
    const double c5=Correction ? fit::input_charge[1] : load[1];
    assumedQ3Base_=float(load[2]/(10000+load[2]+1/(companion*c5)));
    auto first=amplifier<3>(0);
    resistor(first,2,-1,1/(1000+100000*sustain));
    input_.configure({{{{-1,0,0},1e-6,40000,1},
                      {{1,-1,0},470e-12,0,0},
                      {{0,1,-1},c4,100000*(1-sustain),0},
                      {{0,0,1},c5,10000+load[2],0}}},
                    first,{0,0,1});
    first_.configure({{{{-1,0},c5,10000,1},
                      {{1,-1},470e-12,0,0},
                      {{0,1},q2[1],10000+q2[0],0}}},
                     amplifier<2>(1),{0,1});
    auto toneNetwork=amplifier<4>(2);
    resistor(toneNetwork,1,2,1/39000.);
    resistor(toneNetwork,3,-1,1/22000.);
    resistor(toneNetwork,2,3,1/100000.);
    second_.configure({{{{-1,0,0,0},q2[1],10000,1},
                         {{1,-1,0,0},470e-12,0,0},
                         {{0,0,1,0},10e-9,0,0},
                         {{0,1,0,-1},4e-9,0,0},
                         {{0,0,1-tone,tone},color[1],rw+color[0],0}}},
                      toneNetwork,{0,0,1-tone,tone},-rw);
    recovery_.configure({{{{-1,0},color[1],0,1},
                           {{0,1},fit::volume[0],100000*(1-volume)+bottom,0}}},
                        amplifier<2>(3),{0,0},bottom/9);

    double sum=0;
    for(unsigned i=0;i<=(taps-1)/2;++i) {
        const double n=double(i)-96,phi=2*pi*i/(taps-1);
        const double h=(n==0?.2:std::sin(.2*pi*n)/(pi*n))*(.42-.5*std::cos(phi)+.08*std::cos(2*phi));
        fir_[i]=fir_[taps-1-i]=float(h);
        sum+=(i==96?1:2)*h;
    }
    for(auto& x:fir_)x=float(x/sum);
    prepared_=true;
    reset();
    return true;
}

template<bool Correction>
void BehavioralMuff<Correction>::clear() noexcept {
    input_.clear();first_.clear();second_.clear();recovery_.clear();
    up_={};down_={};
}

template<bool Correction>
void BehavioralMuff<Correction>::reset() noexcept {
    clear();
    counts_={};
    running_=prepared_;
}

template<bool Correction>
float BehavioralMuff<Correction>::stage(float input) noexcept {
    const float cap=first_.z[0];
    float wiper=0;
    if constexpr(Correction) {
        auto q4=input_.open(input,cap);
        const auto trial=input_.loaded(q4,input_.branchCurrent(q4));
        const float preliminary=input_.observe(trial,cap);
        const auto q3=first_.open(preliminary,second_.z[0]);
        const float base=q3[0]-first_.terminal[0]*first_.branchCurrent(q3);
        const float residual=base-assumedQ3Base_*(preliminary-cap);
        for(unsigned n=0;n<q4.size();++n)q4[n]+=input_.history[n][3]*residual;
        const float current=input_.branchCurrent(q4);
        wiper=input_.commit(input,cap+residual,input_.loaded(q4,current),current);
    } else {
        wiper=input_.advanceSample(input,cap);
    }
    const float clipped=first_.advanceSample(wiper,second_.z[0]);
    const float tone=second_.advanceSample(clipped,recovery_.z[0]);
    return recovery_.advanceSample(tone);
}

template<bool Correction>
float BehavioralMuff<Correction>::decimate() const noexcept {
    const auto* s=down_.read();
    const auto symmetric=[&](unsigned j) {return (s[j]+s[taps-1-j])*fir_[j];};
    float a=0,b=0,c=0,d=0;
    for(unsigned i=0;i<95;i+=5) {
        a+=symmetric(i);b+=symmetric(i+2);c+=symmetric(i+3);d+=symmetric(i+4);
    }
    return ((a+symmetric(95))+b)+(c+d)+s[96]*fir_[96];
}

template<bool Correction>
float BehavioralMuff<Correction>::process(float x) noexcept {
    if(!running_)return 0;
    if(!std::isfinite(x)){x=0;++counts_.invalid;}
    if(std::abs(x)>1){x=std::clamp(x,-1.f,1.f);++counts_.overload;}
    up_.push(x);
    const auto* s=up_.read();
    float p0=0,p1=0,p2=0,p3=0;
    for(unsigned i=0;i<24;++i) {
        p0+=(s[i]+s[48-i])*fir_[4*i];
        const float a=s[i],b=s[47-i],c=fir_[4*i+1],d=fir_[4*(47-i)+1];
        p1+=a*c+b*d;p2+=(a+b)*fir_[4*i+2];p3+=a*d+b*c;
    }
    p0+=s[24]*fir_[96];
    down_.push(stage(4*p0));
    const float y=decimate();
    const float v1=stage(4*p1),v2=stage(4*p2),v3=stage(4*p3);
    if(!std::isfinite(y)||!std::isfinite(v1)||!std::isfinite(v2)||!std::isfinite(v3)) {
        ++counts_.resets;clear();return 0;
    }
    down_.push(v1);down_.push(v2);down_.push(v3);
    if(std::abs(y)>1)++counts_.clamps;
    return std::clamp(y,-1.f,1.f);
}

template class BehavioralMuff<false>;
#if defined(REC015_CORRECTION)
template class BehavioralMuff<true>;
#endif
}
