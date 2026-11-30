#include "behavior.h"
#include "align.h"
#include "lab_wav.h"
#include "soundforge/analysis.h"

#include <algorithm>
#include <chrono>
#include <functional>
#include <iomanip>
#include <iostream>
#include <limits>
#include <string_view>

using namespace parable::dsp;
using lab::require;
namespace {
constexpr unsigned rate=48000;
constexpr double pi=3.14159265358979323846;
using Candidate=BehavioralTs808<true>;

template<class T>
lab::Wave render(Ts808Controls p,const std::vector<float>& x,double delay) {
    T m;
    require(m.prepare(rate,p),"Render preparation");
    std::vector<float> raw;
    raw.reserve(x.size()+80);
    for(float i:x)raw.push_back(m.process(i));
    for(unsigned i=0;i<80;++i)raw.push_back(m.process(0));
    require(!m.failures() && !m.outputClamps(),"Faulted render");
    return {rate,tsreclab::aligned(raw,delay,x.size())};
}
float calibration(const lab::Wave& x,float v) {
    require(x.rate==rate && x.samples.size()==960000,"Pin 20-second take03");
    return float(v/soundforge::stats(x.samples).peak);
}

void audition(const lab::Wave& di,const std::filesystem::path& out,unsigned i,bool refA) {
    constexpr unsigned count=6*rate, tail=rate/2;
    constexpr std::array<Ts808Controls,6> settings{{{.05f,.5f,.5f,false},{.5f,.5f,.5f,false},
         {.95f,.5f,.5f,false},{.5f,.15f,.5f,false},{.5f,.85f,.5f,false},{.63f,.31f,.79f,false}}};
    require(i<settings.size(),"Listening setting");
    const auto p=settings[i];
    const unsigned start=i==5 ? 11*rate : 0;
    const auto gain=calibration(di,i==5 ? .30f : .20f);
    std::vector<float> input(count+tail);
    for(unsigned n=0;n<count;++n)input[n]=gain*di.samples[start+n];
    auto a=render<Ts808>(p,input,48),b=render<Candidate>(p,input,Candidate::Latency);
    double worst=0;
    for(unsigned begin=0;begin<count;begin+=72000) {
        double r=0,c=0;
        for(unsigned n=begin;n<begin+72000;++n) {
            r+=double(a.samples[n])*a.samples[n];c+=double(b.samples[n])*b.samples[n];
        }
        if(r/72000>1e-8)worst=std::max(worst,std::abs(10*std::log10(c/r)));
    }
    if(!refA)std::swap(a,b);
    const auto sa=soundforge::stats(a.samples),sb=soundforge::stats(b.samples);
    const double target=soundforge::rmsTarget(std::array{std::cref(a.samples),std::cref(b.samples)},.035,.95);
    const double ga=soundforge::rmsGain(sa,target),gb=soundforge::rmsGain(sb,target);
    const auto name=[&](const char* side){return out/(std::to_string(i+1)+side+".wav");};
    lab::write(name("-raw-A"),a);lab::write(name("-raw-B"),b);
    for(auto& v:a.samples)v=float(v*ga);
    for(auto& v:b.samples)v=float(v*gb);
    lab::write(name("-matched-A"),a);lab::write(name("-matched-B"),b);
    std::cout<<i+1<<','<<p.drive<<','<<p.tone<<','<<p.level<<','<<start<<','<<gain<<','
             <<sa.rms<<','<<sb.rms<<','<<ga<<','<<gb<<','<<worst<<','<<(worst<=2)<<','<<(refA?"A":"B")<<'\n';
}

template<class T> void guards(const char* name) {
    constexpr float malformed[]={NAN,INFINITY,-INFINITY};
    for(float drive:{0.f,.13f,.5f,.83f,1.f})for(float tone:{0.f,.37f,1.f})for(float level:{0.f,.21f,1.f}) {
        const Ts808Controls p{drive,tone,level,false};
        T a,b;
        require(a.prepare(rate,p) && b.prepare(rate,p),"Control values");
        require(!a.prepare(rate,{drive,tone,level,true}) &&
                !a.prepare(rate,{NAN,tone,level,false}),"Rejected invalid preparation");
        for(unsigned n=0;n<2400;++n) {
            const float x=n<600 ? float(.23*std::sin(2*pi*821*n/rate)) :
                          n<1500 ? float(.83*std::sin(2*pi*10119*n/rate)) : 0;
            const auto y=a.process(x);
            require(std::isfinite(y) && std::abs(y)<=1 && (level!=0 || y==0),"Audio bounds");
            if(n%120==0)for(float v:malformed)require(a.process(v)==0,"Invalid guard");
            require(y==b.process(x),"Invalid input changed state");
        }
        require(!a.failures() && !a.outputClamps() && a.invalidInputs()==60,"Ordinary faults");
        for(unsigned n=0;n<512;++n)require(std::isfinite(a.process(n%2 ? 32.f : -32.f)),"Overload not finite");
        require(a.inputClamps()==512 && !a.failures(),"Overload counter");
        a.stop();require(a.process(.2f)==0,"Stopped audio");
        a.reset();b.reset();
        for(unsigned n=0;n<480;++n) {
            const auto y=a.process(0);
            require(y==0 && y==b.process(0),"Zero/reset");
        }
        std::cout<<name<<','<<drive<<','<<tone<<','<<level<<",1\n";
    }
}

void compareSpice() {
    const unsigned frames=1056;
    std::vector<float> x(frames);
    for(unsigned i=0;i<frames;++i)x[i]=float(.8*std::sin(2*pi*10000*i/rate));
    constexpr Ts808Controls setting{1,.5f,.5f,false};
    const auto a=render<Ts808>(setting,x,48),b=render<Candidate>(setting,x,Candidate::Latency);
    std::cout<<"seconds,input_V,reference_jack_V,candidate_jack_V\n";
    for(unsigned i=0;i<frames;++i)std::cout<<double(i)/rate<<','<<x[i]<<','<<4*a.samples[i]<<','<<4*b.samples[i]<<'\n';
}

void timing(const lab::Wave& take) {
    const auto scale=calibration(take,.2f);
    const auto time=[&](auto& m) {
        m.reset(); volatile float use=0;
        const auto start=std::chrono::steady_clock::now();
        for(unsigned n=0;n<rate;++n)use=m.process(take.samples[n]*scale);
        const auto end=std::chrono::steady_clock::now();(void)use;
        return std::chrono::duration<double,std::nano>(end-start).count()/rate;
    };
    std::cout<<"drive,virtual_ref_ns,candidate_ns,ratio,candidate_bytes\n";
    for(float drive:{.05f,.5f,.95f}) {
        const Ts808Controls settings{drive,.5f,.5f,false};
        Ts808 ref;Candidate b;
        require(ref.prepare(rate,settings) && b.prepare(rate,settings),"Timing prepare");
        std::array<double,5> aTimes{},bTimes{};
        for(unsigned i=0;i<5;++i) {
            if(i%2) {bTimes[i]=time(b);aTimes[i]=time(ref);}
            else {aTimes[i]=time(ref);bTimes[i]=time(b);}
        }
        std::sort(aTimes.begin(),aTimes.end());std::sort(bTimes.begin(),bTimes.end());
        std::cout<<drive<<','<<aTimes[2]<<','<<bTimes[2]<<','<<aTimes[2]/bTimes[2]<<','<<sizeof(b)<<'\n';
    }
}
}
int main(int argc,char** argv) {
    require(argc>=2,"evaluation guards|spice|timing DI|audition DI OUT INDEX A_REFERENCE");
    std::cout<<std::setprecision(10);
    const std::string_view mode=argv[1];
    if(mode=="guards") {std::cout<<"variant,drive,tone,level,pass\n";guards<BehavioralTs808<false>>("a");guards<Candidate>("b");}
    else if(mode=="spice")compareSpice();
    else if(mode=="timing" && argc==3)timing(lab::read(argv[2]));
    else if(mode=="audition" && argc==6)audition(lab::read(argv[2]),argv[3],unsigned(std::stoul(argv[4])),std::string_view(argv[5])=="1");
    else require(false,"Unknown mode or wrong arguments");
}
