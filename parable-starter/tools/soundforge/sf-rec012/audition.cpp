#include "port.h"
#include "lab_wav.h"
#include "soundforge/analysis.h"
#include <functional>
#include <iomanip>
#include <iostream>
#include <string_view>

using namespace parable::dsp;
#ifndef TS_PORT_FACTOR
#define TS_PORT_FACTOR 16
#endif
constexpr unsigned rate=48000, excerpt=6*rate, tail=rate/2;
using lab::require;

template<class Circuit>
lab::Wave render(Ts808Controls controls,const lab::Wave& in,float gain,unsigned latency) {
    Circuit model;
    require(model.prepare(rate,controls),"Audition preparation");
    lab::Wave copy;
    for(unsigned n=0;n<excerpt+tail+latency;++n) {
        const auto y=model.process(n<excerpt ? in.samples[n]*gain : 0);
        if(n>=latency)copy.samples.push_back(y);
    }
    require(!model.failures() && !model.outputClamps(),"Unusable audition render");
    return copy;
}

int main(int argc,char** argv) {
    require(argc==5,"audition DI OUT SETTING A_REFERENCE");
    const auto in=lab::read(argv[1]);
    require(in.rate==rate && in.samples.size()==20*rate,"Wrong putative take03 format");
    const unsigned setting=std::stoul(argv[3]);
    const bool refA=std::string_view(argv[4])=="1";
    const Ts808Controls settings[]={{.05f,.5f,.5f},{.5f,.5f,.5f},{.95f,.5f,.5f},{.5f,.15f,.5f},{.5f,.85f,.5f}};
    require(setting<5,"Unknown listening setting");
    const auto controls=settings[setting];
    const float gain=.2/soundforge::stats(in.samples).peak;
    using Comparison=TsPort<TS_PORT_FACTOR>;
    auto a=render<Ts808>(controls,in,gain,48);
    auto b=render<Comparison>(controls,in,gain,Comparison::Latency);
    double worstWindow=0;
    for(unsigned start=0;start<excerpt;start+=72000) {
        const auto end=start+72000;
        double aa=0,bb=0;
        for(unsigned i=start;i<end;++i) {aa+=double(a.samples[i])*a.samples[i];bb+=double(b.samples[i])*b.samples[i];}
        if(aa/72000>1e-8)worstWindow=std::max(worstWindow,std::abs(10*std::log10(bb/aa)));
    }
    require(worstWindow<=2,"Raw guitar RMS gate");
    if(!refA)std::swap(a,b);
    const auto name=[&](const char* mode,const char* side) {
        return std::filesystem::path(argv[2])/(std::to_string(setting+1)+"-"+mode+"-"+side+".wav");
    };
    const auto sta=soundforge::stats(a.samples),stb=soundforge::stats(b.samples);
    const double target=soundforge::rmsTarget(std::array{std::cref(a.samples),std::cref(b.samples)},.035,.95),ga=soundforge::rmsGain(sta,target),gb=soundforge::rmsGain(stb,target);
    lab::write(name("raw","A"),a);lab::write(name("raw","B"),b);
    for(auto& v:a.samples)v=float(v*ga);
    for(auto& v:b.samples)v=float(v*gb);
    lab::write(name("matched","A"),a);lab::write(name("matched","B"),b);
    std::cout<<std::setprecision(10)<<setting+1<<','<<controls.drive<<','<<controls.tone<<','<<controls.level<<','
             <<gain<<','<<sta.rms<<','<<stb.rms<<','<<sta.peak<<','<<stb.peak<<','<<ga<<','<<gb<<','
             <<worstWindow<<','<<(refA?"A":"B")<<'\n';
}
