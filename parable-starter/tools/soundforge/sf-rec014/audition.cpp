#include "behavior.h"
#include "recovered.h"
#include "lab_wav.h"
#include "soundforge/analysis.h"

#include <chrono>
#include <iomanip>
#include <iostream>
#include <string_view>

namespace {
using namespace parable::dsp;
using Model=BehavioralRat<4>;
constexpr unsigned rate=48000, transport=48;

void setup(Rat& m,RatControls p) {lab::require(m.configure(rate,p),"Original prepare");}
void setup(RecoveredRat& m,RatControls p) {lab::require(m.configure(rate,p),"Approved prepare");}
void setup(Model& m,RatControls p) {lab::require(m.prepare(p),"Behavioral prepare");}
float tick(Rat& m,float x) {return m.process(x);}
float tick(RecoveredRat& m,float x) {return m.processTuned(x);}
float tick(Model& m,float x) {return m.process(x);}

float calibration(const lab::Wave& wave,float p) {
    const auto spec=soundforge::stats(wave.samples);
    lab::require(spec.peak>0 && wave.rate==rate && wave.samples.size()>=rate*20,"Invalid take03");
    return float(p/spec.peak);
}

template<class M>
lab::Wave process(RatControls controls,const lab::Wave& source,unsigned offset,unsigned frames,float gain) {
    M m;
    setup(m,controls);
    const unsigned length=frames+rate/2;
    lab::Wave out{rate,std::vector<float>(length)};
    for(unsigned i=0;i<length+transport;++i) {
        const float y=tick(m,i<frames?gain*source.samples[offset+i]:0.f);
        lab::require(std::isfinite(y)&&std::abs(y)<1,"Invalid normal audition signal");
        if(i>=transport)out.samples[i-transport]=y;
    }
    return out;
}

double compare(const lab::Wave& reference,const lab::Wave& model) {
    double worst=0;
    constexpr unsigned window=rate;
    for(unsigned i=0;i+window<=reference.samples.size();i+=window) {
        double a=0,b=0;
        for(unsigned n=i;n<i+window;++n) {
            a+=double(reference.samples[n])*reference.samples[n];
            b+=double(model.samples[n])*model.samples[n];
        }
        if(a/window>=1e-8)worst=std::max(worst,std::abs(10*std::log10(std::max(b,1e-30)/a)));
    }
    return worst;
}

void audition(const lab::Wave& source,const std::filesystem::path& out,unsigned index,bool refOnA) {
    constexpr RatControls p[]={{.055f,.17f,.72f},{.37f,.47f,.71f},{.87f,.18f,.69f},
        {.61f,.84f,.81f},{.95f,.75f,.77f},{.63f,.28f,.62f}};
    lab::require(index<6,"Listening index");
    const unsigned offset=index>=4?11*rate:0;
    constexpr unsigned frames=5*rate;
    const float gain=calibration(source,index>=4?.3f:.2f);
    auto original=process<Rat>(p[index],source,offset,frames,gain);
    auto approved=process<RecoveredRat>(p[index],source,offset,frames,gain);
    auto b=process<Model>(p[index],source,offset,frames,gain);
    const double go=compare(original,b),ga=compare(approved,b);
    const bool useOriginal=index==0 || index==5;
    auto a=useOriginal?std::move(original):std::move(approved);
    if(!refOnA)std::swap(a,b);
    const auto ra=soundforge::stats(a.samples),rb=soundforge::stats(b.samples);
    const double target=soundforge::rmsTarget(std::array{std::cref(a.samples),std::cref(b.samples)},.036,.95);
    const double ma=soundforge::rmsGain(ra,target),mb=soundforge::rmsGain(rb,target);
    const auto name=[&](const char* suffix){return out/(std::to_string(index+1)+suffix+".wav");};
    lab::write(name("-raw-A"),a);
    lab::write(name("-raw-B"),b);
    for(auto& s:a.samples)s=float(s*ma);
    for(auto& s:b.samples)s=float(s*mb);
    lab::write(name("-matched-A"),a);
    lab::write(name("-matched-B"),b);
    std::cout<<index+1<<','<<p[index].distortion<<','<<p[index].filter<<','<<p[index].volume
             <<','<<offset<<','<<gain<<','<<ra.rms<<','<<rb.rms<<','<<ma<<','<<mb<<','<<go<<','<<ga
             <<','<<(go<=2&&ga<=2)<<','<<(useOriginal?"original":"approved")<<','<<(refOnA?"A":"B")<<'\n';
}

template<class T> double time(T& m,const lab::Wave& wav,float k) {
    m.reset();
    volatile float sink=0;
    const auto start=std::chrono::steady_clock::now();
    for(unsigned n=0;n<rate;++n)sink=tick(m,wav.samples[n]*k);
    (void)sink;
    return std::chrono::duration<double,std::nano>(std::chrono::steady_clock::now()-start).count()/rate;
}

void timing(const lab::Wave& source) {
    const float k=calibration(source,.2f);
    std::cout<<"distortion,original_ns,approved_ns,behavior_ns,behavior_bytes\n";
    for(float d:{.05f,.5f,.95f}) {
        const RatControls p{d,.5f,.7f};
        Rat a;
        RecoveredRat tuned;
        Model b;
        setup(a,p);setup(tuned,p);setup(b,p);
        std::array<double,5> orig{},ref{},model{};
        for(unsigned n=0;n<5;++n) {
            if(n%2) {model[n]=time(b,source,k);ref[n]=time(tuned,source,k);orig[n]=time(a,source,k);}
            else {orig[n]=time(a,source,k);ref[n]=time(tuned,source,k);model[n]=time(b,source,k);}
        }
        std::sort(orig.begin(),orig.end());std::sort(ref.begin(),ref.end());std::sort(model.begin(),model.end());
        std::cout<<d<<','<<orig[2]<<','<<ref[2]<<','<<model[2]<<','<<sizeof(Model)<<'\n';
    }
}
}
int main(int argc,char** argv) {
    lab::require(argc==3||argc==6,"audition render DI OUT INDEX REF_ON_A | timing DI");
    const std::string_view mode=argv[1];
    std::cout<<std::setprecision(10);
    if(mode=="render"&&argc==6)audition(lab::read(argv[2]),argv[3],unsigned(std::stoul(argv[4])),std::string_view(argv[5])=="1");
    else if(mode=="timing"&&argc==3)timing(lab::read(argv[2]));
    else lab::require(false,"Unknown audition mode");
}
