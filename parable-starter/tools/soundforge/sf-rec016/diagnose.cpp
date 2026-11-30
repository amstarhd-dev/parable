#include "behavior.cpp"
#include "behavior.h"
#include "generated/identified.h"
#include "lab_wav.h"

#include <cmath>
#include <iomanip>
#include <iostream>

using parable::dsp::BehavioralMuff;
using parable::dsp::Muff;
using parable::dsp::MuffConfig;
using parable::dsp::MuffRate;

namespace {
using B=BehavioralMuff<true>;
constexpr double tau=6.28318530717958648;
constexpr unsigned count=15;
enum Mode { baseline, wiper, firstClip, secondCollector, tone, noRecoveryFloor,
    capC5, capC13, blockQ3, blockQ2, bothBlocking, capC3, measuredQ3Base, capC4, capInput };
constexpr const char* names[count]={"B","exchange_wiper","exchange_Q3","impose_Q2_collector","exchange_Tone",
 "remove_Q1_floor","exchange_C5_charge","exchange_C13_charge","exchange_Q3_blocking_charge",
 "exchange_Q2_blocking_charge","exchange_both_blocking_charges","exchange_C3_charge",
 "exchange_Q3_base_prediction","exchange_C4_charge","exchange_input_charge"};
struct Tail {
    double low,high;
};
Tail toneSensitivity(float t) {
    const double chi=384000*4e-9,clo=384000*10e-9;
    const double c=1/100000.;
    const double y=1/(muff15fit::tone[0]+100000*t*(1-t)+1/(384000*muff15fit::tone[1]));
    const double a=1/39000.+c+clo+y*(1-t)*(1-t);
    const double b=-c+y*t*(1-t);
    const double d=1/22000.+c+chi+y*t*t;
    const double det=a*d-b*b;
    return {(d/39000.-b*chi)/det,(a*chi-b/39000.)/det};
}

struct State {
    float sw,c3,c2,tone,b3,c4,c1;
    float c5,c13,c6,c7,c3tone,cap4,cap1;
};
std::array<float,8> stage(B& m,float x,const State& s,Mode mode,Tail t) {
    if(mode==capC5)m.first_.z[0]=s.c5;
    if(mode==capC13)m.second_.z[0]=s.c13;
    if(mode==blockQ3||mode==bothBlocking)m.first_.diodeState=s.c6;
    if(mode==blockQ2||mode==bothBlocking)m.second_.diodeState=s.c7;
    if(mode==capC3)m.recovery_.z[0]=s.c3tone;
    if(mode==capC4)m.input_.z[2]=s.cap4;
    if(mode==capInput)m.input_.z[0]=s.cap1;
    if(mode==noRecoveryFloor)m.recovery_.saturatedFloor=-1e5f;
    const float cap=m.first_.z[0];
    auto q4=m.input_.open(x,cap);
    const auto trial=m.input_.loaded(q4,m.input_.branchCurrent(q4));
    const float pre=trial[2];
    const auto q3=m.first_.open(pre,m.second_.z[0]);
    const auto pred=q3[0]-m.first_.terminal[0]*m.first_.branchCurrent(q3);
    const auto base=mode==measuredQ3Base ? s.b3 : pred;
    const float residual=base-m.assumedQ3Base_*(pre-cap);
    for(unsigned i=0;i<q4.size();++i)q4[i]+=m.input_.history[i][3]*residual;
    const auto current=m.input_.branchCurrent(q4);
    q4=m.input_.loaded(q4,current);
    const float u=m.input_.commit(x,cap+residual,q4,current);
    const auto v=m.first_.advanceSample(mode==wiper?s.sw:u,m.second_.z[0]);
    const auto source=mode==firstClip?s.c3:v;
    const auto open=m.second_.open(source,m.recovery_.z[0]);
    const auto d=m.second_.branchCurrent(open);
    auto q2=m.second_.loaded(open,d);
    const auto c2=q2[1];
    if(mode==secondCollector) {
        const auto delta=s.c2-c2;
        q2[1]=s.c2;
        q2[2]+=float(t.low*delta);
        q2[3]+=float(t.high*delta);
    }
    const auto mixed=m.second_.commit(source,m.recovery_.z[0],q2,d);
    const auto drive=mode==tone?s.tone:mixed;
    const float out=m.recovery_.advanceSample(drive);
    return {out,q4[1],u,v,c2,mixed,pred,trial[2]};
}

constexpr unsigned rate=48000;
template<class Signal>
void capture(const char* label,MuffConfig p,unsigned nFrames,const Signal& input,bool raw=false) {
    Muff ref;
    lab::require(ref.prepare(192000,p,MuffRate::Reference1x),"Original offline configure");
    std::array<B,count> models;
    for(auto& m:models)lab::require(m.prepare(p),"Model configure");
    const auto b=ref.biasNodes();
    const auto tb=(1-p.tone)*b[Muff::ToneLow]+p.tone*b[Muff::ToneHigh];
    const auto k=toneSensitivity(p.tone);
    B::Ring<193> original;
    const auto& fir=models[0].fir_;
    auto& up=models[0].up_;
    std::array<double,count> squared{},peak{},signedLevel{};
    std::array<double,7> nativeSquare{},nativeEnergy{};
    double energy=0;
    unsigned binFrames=0;
    for(unsigned n=0;n<nFrames+48;++n) {
        up.push(n<nFrames?input(n):0);
        const float* h=up.read();
        for(unsigned phase=0;phase<4;++phase) {
            float x=0;
            for(unsigned t=phase,j=0;t<193;t+=4,++j)x+=fir[t]*h[j];
            x*=4;
            float charge[13];
            for(unsigned c=0;c<13;++c)charge[c]=float(ref.caps_[c].z);
            const auto y=ref.process(x);
            const auto& q=ref.nodes();
            State s{float(q[Muff::Sustain]),float(q[Muff::C3]-b[Muff::C3]),
                float(q[Muff::C2]-b[Muff::C2]),float(ref.toneVolts()-tb),
                float(q[Muff::B3]-b[Muff::B3]),float(q[Muff::C4]-b[Muff::C4]),
                float(q[Muff::C1]-b[Muff::C1]),charge[4],charge[12],charge[5],charge[6],charge[2],charge[3],charge[0]};
            original.push(y);
            for(unsigned m=0;m<count;++m) {
                const auto actual=stage(models[m],x,s,Mode(m),k);
                models[m].down_.push(actual[0]);
                if(m==0&&phase==0&&n>=48) {
                    const float truth[]{s.c4,s.sw,s.c3,s.c2,s.tone,s.b3,s.sw};
                    for(unsigned i=0;i<7;++i) {
                        const auto d=actual[i+1]-truth[i];
                        nativeSquare[i]+=double(d)*d;nativeEnergy[i]+=double(truth[i])*truth[i];
                    }
                }
            }
            if(phase || n<48)continue;
            double reference=0;
            for(unsigned i=0;i<193;++i)reference+=fir[i]*original.read()[i];
            energy+=reference*reference;
            if(raw)std::cout<<n-48<<','<<reference;
            for(unsigned m=0;m<count;++m) {
                const auto z=models[m].decimate();
                const double e=z-reference;
                squared[m]+=e*e;
                signedLevel[m]+=double(z)*z;
                peak[m]=std::max(peak[m],std::abs(e));
                if(raw)std::cout<<','<<z;
            }
            ++binFrames;
            if(raw)std::cout<<'\n';
        }
    }
    lab::require(!ref.failures(),"Specimen failure");
    if(raw)return;
    for(unsigned m=0;m<count;++m)
        std::cout<<label<<",jack,"<<names[m]<<','<<binFrames<<','<<std::sqrt(energy/binFrames)<<','
          <<std::sqrt(squared[m]/binFrames)<<','<<10*std::log10(std::max(1e-30,squared[m])/energy)<<','
          <<peak[m]<<','<<10*std::log10(std::max(1e-30,signedLevel[m])/energy)<<'\n';
    const char* stages[]{"Q4_collector","Sustain_wiper","Q3_collector","Q2_collector","loaded_Tone","predicted_Q3_base","uncorrected_wiper"};
    for(unsigned j=0;j<7;++j)
        std::cout<<label<<','<<stages[j]<<",B,"<<binFrames<<','<<std::sqrt(nativeEnergy[j]/binFrames)<<','
          <<std::sqrt(nativeSquare[j]/binFrames)<<','<<10*std::log10(std::max(1e-30,nativeSquare[j])/nativeEnergy[j])<<",,\n";
}
}

int main(int argc,char** argv) {
    lab::require(argc>=3,"diagnose TAKE11 di|raw|probes");
    const auto w=lab::read(argv[1]);
    const std::string_view mode=argv[2];
    std::cout<<std::setprecision(10);
    if(mode=="raw") {
        std::cout<<"frame,original";
        for(auto name:names)std::cout<<','<<name;
        std::cout<<'\n';
    } else std::cout<<"stimulus,stage,intervention,frames,reference_rms,error_rms,error_relative_dB,peak_error,level_delta_dB\n";
    if(mode=="probes") {
        for(float tune:{.78f,.86f,.94f})for(double a:{.006,.037,.17})for(unsigned f:{503u,2111u,6673u}) {
            const auto label=std::to_string(tune)+"_"+std::to_string(a)+"_"+std::to_string(f);
            capture(label.c_str(),{false,.82f,tune,.72f},16800,[&](unsigned n){
                return float(a*std::sin(tau*f*n/rate));
            });
        }
    } else for(unsigned pair:{4u,2u}) {
        if(mode=="raw"&&pair==2)break;
        capture(pair==4?"pair4":"pair2",pair==4?MuffConfig{false,.82f,.86f,.72f}:MuffConfig{false,.49f,.5f,.56f},
                228000,[&](unsigned n){return n<192000 ? w.samples[528000+n]*.4764175713f : 0.f;},mode=="raw");
    }
}
