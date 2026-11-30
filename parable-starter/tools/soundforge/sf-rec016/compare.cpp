#include "behavior.h"
#include "lab_wav.h"
#include "soundforge/analysis.h"

#include <array>
#include <complex>
#include <iomanip>
#include <iostream>
#include <string_view>

namespace {
using namespace parable::dsp;
using B=BehavioralMuff<true>;
using Voice=BehavioralMuff<true,true,false>;
using Economy=BehavioralMuff<true,false,true>;
using Combined=BehavioralMuff<true,true,true>;
using lab::require;
constexpr unsigned rate=48000;
constexpr double tau=6.28318530717958648;
constexpr const char* roles[]{"original","B","voice","cost","revised"};
using Signal=std::vector<float>;
using Renders=std::array<Signal,5>;
using Z=std::complex<double>;

double db(double a) {return 20*std::log10(std::max(1e-15,a));}
void setup(Muff& m,MuffConfig p){require(m.prepare(rate,p),"Frozen prepare");}
template<class M>void setup(M& m,MuffConfig p){require(m.prepare(p),"Research prepare");}
template<class M>unsigned delay() {return M::delay;}
template<>unsigned delay<Muff>() {return 48;}

template<class M>
Signal run(MuffConfig p,const Signal& input) {
    M m;
    setup(m,p);
    const unsigned d=delay<M>();
    Signal y(input.size());
    for(unsigned n=0;n<input.size()+d;++n) {
        const auto v=m.process(n<input.size()?input[n]:0.f);
        require(std::isfinite(v)&&std::abs(v)<=1,"Invalid result");
        if(n>=d)y[n-d]=v;
    }
    return y;
}
Renders render(MuffConfig p,const Signal& x) {
    return {run<Muff>(p,x),run<B>(p,x),run<Voice>(p,x),run<Economy>(p,x),run<Combined>(p,x)};
}
void receipt(const char* name,const Signal& x,const Renders& y) {
    constexpr unsigned w=rate/2;
    for(unsigned k=1;k<y.size();++k) {
        double r=0,e=0,peak=0,delta=0;
        for(unsigned a=0;a<x.size();a+=w) {
            const unsigned z=std::min(a+w,unsigned(x.size()));
            double rr=0,cc=0;
            for(unsigned n=a;n<z;++n) {
                rr+=double(y[0][n])*y[0][n];cc+=double(y[k][n])*y[k][n];
                const double diff=y[0][n]-y[k][n];
                peak=std::max(peak,std::abs(diff));e+=diff*diff;
            }
            if(rr/(z-a)>=1e-8)delta=std::max(delta,std::abs(db(std::sqrt(cc/rr))));
            r+=rr;
        }
        const auto rs=soundforge::stats(y[0]),cs=soundforge::stats(y[k]),dry=soundforge::stats(x);
        std::cout<<name<<','<<roles[k]<<','<<delta<<','<<db(std::sqrt(e/r))<<','<<peak<<','
                 <<rs.rms<<','<<cs.rms<<','<<dry.rms<<','<<(delta<=2)<<'\n';
    }
}
void audio(unsigned n,unsigned a,unsigned b,const Renders& w,const std::filesystem::path& out) {
    auto x=w[a],y=w[b];
    const auto first=soundforge::stats(x),second=soundforge::stats(y);
    const auto target=std::min(.036,16*std::min(first.rms,second.rms));
    const auto common=soundforge::rmsTarget(std::array{std::cref(x),std::cref(y)},target,.95);
    const auto base=std::to_string(n);
    lab::write(out/(base+"-raw-A.wav"),{rate,x});
    lab::write(out/(base+"-raw-B.wav"),{rate,y});
    const auto ga=soundforge::rmsGain(first,common),gb=soundforge::rmsGain(second,common);
    for(auto& z:x)z=float(z*ga);
    for(auto& z:y)z=float(z*gb);
    lab::write(out/(base+"-matched-A.wav"),{rate,x});
    lab::write(out/(base+"-matched-B.wav"),{rate,y});
}
constexpr MuffConfig settings[]={{false,.82f,.86f,.72f},{false,.49f,.5f,.56f},
    {false,.77f,.81f,.65f},{false,.88f,.91f,.68f}};
void guitar(const lab::Wave& eleven,const lab::Wave& three,const std::filesystem::path& out) {
    std::cout<<"case,model,max_raw_window_dB,residual_dB,peak_diff_FS,reference_rms_FS,model_rms_FS,bypass_rms_FS,raw_pass\n";
    constexpr unsigned start[]{528000,528000,316800,379200};
    constexpr unsigned duration[]{192000,192000,144000,144000};
    constexpr const char* names[]{"pair4","pair2","fresh_take11","fresh_take03"};
    for(unsigned k=0;k<4;++k) {
        const auto& w=k==3?three:eleven;
        const float g=float((k==3?.3:.2)/soundforge::stats(w.samples).peak);
        Signal x(duration[k]+36000);
        for(unsigned n=0;n<duration[k];++n)x[n]=w.samples[start[k]+n]*g;
        auto y=render(settings[k],x);
        receipt(names[k],x,y);
        if(k==0){audio(1,1,0,y,out);audio(2,0,4,y,out);audio(3,4,1,y,out);}
        if(k==2)audio(4,4,0,y,out);
        if(k==3)audio(5,0,4,y,out);
    }
}
Z toneBin(const Signal& y,unsigned f) {
    Z a=0;
    constexpr unsigned start=24000,end=72000;
    const Z step=std::polar(1.,-tau*f/rate),rot=std::polar(1.,-tau*f*start/rate);
    Z phase=rot;
    for(unsigned n=start;n<end;++n){a+=double(y[n])*phase;phase*=step;}
    return 2.*a/double(end-start);
}
void coherent() {
    std::cout<<"setting,input_V,stimulus_Hz,product_Hz,model,original_dBFS,delta_dB,phase_delta_deg,meaningful,pass\n";
    for(unsigned k:{2u,3u})for(auto a:{.0027,.036,.18})for(unsigned f:{431u,1637u,6103u,613u}) {
        Signal x(72048);
        for(unsigned n=0;n<x.size();++n) {
            auto s=std::sin(tau*f*n/rate);
            if(f==613)s=(s+std::sin(tau*1493*n/rate))*.5;
            x[n]=float(s*a);
        }
        auto y=render(settings[k],x);
        const auto fundamental=toneBin(y[0],f);
        const auto measure=[&](unsigned product) {
            if(product>=rate/2)return;
            const auto ref=toneBin(y[0],product);
            const auto level=db(std::abs(ref)),h1=db(std::abs(fundamental));
            for(unsigned j=1;j<y.size();++j) {
                const auto b=toneBin(y[j],product);
                const double bLevel=db(std::abs(b)),delta=bLevel-level,phase=std::arg(b*std::conj(ref))*360/tau;
                const double bH1=db(std::abs(toneBin(y[j],f)));
                const bool meaningful=product==f?level>=-70:
                    ((level>=-75&&level>=h1-40)||(bLevel>=-75&&bLevel>=bH1-40));
                const bool pass=!meaningful||(product==f?(std::abs(delta)<=2&&std::abs(phase)<=20):std::abs(delta)<=6);
                std::cout<<k<<','<<a<<','<<f<<','<<product<<','<<roles[j]<<','<<level<<','<<delta<<','<<phase<<','<<meaningful<<','<<pass<<'\n';
            }
        };
        measure(f);
        if(f==613)for(unsigned h:{267u,880u,1493u,1760u,2106u,2373u,2719u,3599u})measure(h);
        else for(unsigned i=2;i<=9;++i)measure(i*f);
    }
}
}

int main(int argc,char** argv) {
    require(argc==2||argc==5,"compare tones | compare guitar take11 take03 output");
    std::cout<<std::setprecision(10);
    if(std::string_view(argv[1])=="tones"&&argc==2)coherent();
    else if(std::string_view(argv[1])=="guitar"&&argc==5)guitar(lab::read(argv[2]),lab::read(argv[3]),argv[4]);
    else require(false,"Unknown compare command");
}
