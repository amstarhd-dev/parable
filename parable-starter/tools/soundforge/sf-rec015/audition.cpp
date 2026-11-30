#include "behavior.h"
#include "lab_wav.h"
#include "soundforge/analysis.h"

#include <chrono>
#include <iomanip>
#include <iostream>
#include <string_view>

namespace {
using namespace parable::dsp;
using Model=BehavioralMuff<true>;
using lab::require;
constexpr unsigned rate=48000, delay=48;
void prepare(Muff& m,MuffConfig p) {require(m.prepare(rate,p),"Original healthy prepare");}
void prepare(Model& m,MuffConfig p) {require(m.prepare(p),"Behavioral healthy prepare");}

float calibration(const lab::Wave& wave,float peak) {
    const auto s=soundforge::stats(wave.samples);
    require(s.peak>0&&wave.rate==rate&&wave.samples.size()>=rate*20,"Invalid source");
    return float(peak/s.peak);
}

template<class M>
lab::Wave render(MuffConfig p,const lab::Wave& input,unsigned start,unsigned length,float gain) {
    constexpr unsigned tail=rate*3/4;
    const unsigned count=length+tail;
    M m;
    prepare(m,p);
    lab::Wave w{rate,std::vector<float>(count)};
    for(unsigned n=0;n<count+delay;++n) {
        const auto y=m.process(n<length?input.samples[start+n]*gain:0.f);
        require(std::isfinite(y)&&std::abs(y)<1,"Audition output");
        if(n>=delay)w.samples[n-delay]=y;
    }
    return w;
}

struct Errors { double window=0, peak=0, relative=0, tail=0; };
Errors audit(const lab::Wave& ref,const lab::Wave& child,unsigned dryFrames) {
    double energy=0,mismatch=0,dryTail=0,wetTail=0;
    Errors e{};
    constexpr unsigned window=rate/2;
    unsigned count=unsigned(ref.samples.size());
    for(unsigned i=0;i<count;i+=window) {
        double a=0,b=0;
        const unsigned end=std::min(i+window,count);
        for(unsigned n=i;n<end;++n) {
            const double x=ref.samples[n],y=child.samples[n],d=x-y;
            e.peak=std::max(e.peak,std::abs(d));
            mismatch+=d*d;
            a+=x*x;b+=y*y;
            if(n>=dryFrames) {dryTail+=x*x;wetTail+=y*y;}
        }
        if(a/(end-i)>=1e-8)e.window=std::max(e.window,std::abs(10*std::log10(std::max(b,1e-30)/a)));
        energy+=a;
    }
    e.relative=10*std::log10(std::max(mismatch,1e-30)/energy);
    e.tail=10*std::log10(std::max(wetTail,1e-30)/std::max(dryTail,1e-30));
    return e;
}

void rc(const lab::Wave& source,bool secondSource,const std::filesystem::path& dir,unsigned i,bool refA) {
    constexpr MuffConfig settings[]={{false,.08f,.23f,.57f},{false,.49f,.5f,.56f},{false,.92f,.12f,.65f},
        {false,.82f,.86f,.72f},{false,.38f,.57f,.41f},{false,.79f,.38f,.67f}};
    constexpr unsigned frames=4*rate;
    require(i<6&&secondSource==(i>=4),"Audition index/source");
    const unsigned offset=(i%2?11:0)*rate;
    const float gain=calibration(source,i>=4?.3f:.2f);
    auto ref=render<Muff>(settings[i],source,offset,frames,gain);
    auto candidate=render<Model>(settings[i],source,offset,frames,gain);
    const auto e=audit(ref,candidate,frames);
    const double refRms=soundforge::stats(ref.samples).rms,candidateRms=soundforge::stats(candidate.samples).rms;
    double bypass=0;
    for(unsigned k=0;k<frames;++k){
        const double y=source.samples[offset+k]*gain;
        bypass+=y*y;
    }
    if(!refA)std::swap(ref,candidate);
    const auto a=soundforge::stats(ref.samples),b=soundforge::stats(candidate.samples);
    const double requested=std::min(.036,16*std::min(a.rms,b.rms));
    const double target=soundforge::rmsTarget(std::array{std::cref(ref.samples),std::cref(candidate.samples)},requested,.95);
    const double am=soundforge::rmsGain(a,target),bm=soundforge::rmsGain(b,target);
    const auto p=[&](const char* kind){return dir/(std::to_string(i+1)+kind+".wav");};
    lab::write(p("-raw-A"),ref);lab::write(p("-raw-B"),candidate);
    for(auto& x:ref.samples)x=float(x*am);
    for(auto& x:candidate.samples)x=float(x*bm);
    lab::write(p("-matched-A"),ref);lab::write(p("-matched-B"),candidate);
    const auto s=settings[i];
    std::cout<<i+1<<','<<(secondSource?"take03":"take11")<<','<<s.sustain<<','<<s.tone<<','<<s.volume
             <<','<<offset<<','<<gain<<','<<std::sqrt(bypass/(frames+rate*3/4))<<','<<refRms<<','<<candidateRms<<','
             <<am<<','<<bm<<','<<e.window<<','<<(e.window<=2)<<','<<e.peak<<','<<e.relative<<','<<e.tail<<','
             <<(refA?"A":"B")<<'\n';
}

template<class M>
double timed(M& m,const lab::Wave& source,float gain) {
    m.reset();
    volatile float sink=0;
    const auto t=std::chrono::steady_clock::now();
    for(unsigned n=0;n<rate;++n)sink=m.process(source.samples[n]*gain);
    (void)sink;
    return std::chrono::duration<double,std::nano>(std::chrono::steady_clock::now()-t).count()/rate;
}

void timing(const lab::Wave& source) {
    const float gain=calibration(source,.2f);
    std::cout<<"sustain,original_ns,behavioral_ns,behavioral_bytes\n";
    for(float d:{.05f,.5f,.95f}) {
        Muff a;
        Model b;
        const MuffConfig p{false,d,.5f,.61f};
        prepare(a,p);prepare(b,p);
        std::array<double,5> orig{},model{};
        for(unsigned n=0;n<5;++n) {
            if(n%2){model[n]=timed(b,source,gain);orig[n]=timed(a,source,gain);}
            else {orig[n]=timed(a,source,gain);model[n]=timed(b,source,gain);}
        }
        std::sort(orig.begin(),orig.end());std::sort(model.begin(),model.end());
        std::cout<<d<<','<<orig[2]<<','<<model[2]<<','<<sizeof(Model)<<'\n';
    }
}
}

int main(int argc,char** argv) {
    require(argc==3||argc==7,"audition timing DI | render DI OUT INDEX REF_ON_A is_take03");
    std::cout<<std::setprecision(10);
    const std::string_view mode=argv[1];
    if(mode=="timing"&&argc==3)timing(lab::read(argv[2]));
    else if(mode=="render"&&argc==7)rc(lab::read(argv[2]),std::string_view(argv[6])=="1",argv[3],
                                     unsigned(std::stoul(argv[4])),std::string_view(argv[5])=="1");
    else require(false,"Unknown audition mode");
}
