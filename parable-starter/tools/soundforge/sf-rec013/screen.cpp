// Adapted from the REC012 held-out comparison, with separate stress and interior controls.
#include "parable_ts808.h"
#include "behavior.h"
#include "align.h"
#include "reduced.h"
#include "rat_measure.h"
#include "soundforge/analysis.h"
#include <type_traits>
#include <iomanip>
#include <limits>
#include <string_view>
#include <vector>

using namespace parable::dsp;
constexpr unsigned rate=48000, window=4096, settle=8192;
constexpr double pi=ratlab::pi;
using Samples=std::vector<float>;
using Complex=std::complex<double>;

template<class Model,int DelayQuarter>
struct Historical {
    Model impl;
    static constexpr double delay=DelayQuarter*.25;
    bool prepare(float,Ts808Controls p) {
        return p.drive==1 && p.tone==.5f && p.level==.5f && !p.openD2;
    }
    float process(float x) {return impl.process(x);}
};
using AA1=Historical<TunedTS808<1,false,1>,61>;
using AA2=Historical<TunedTS808<1,false,2>,62>;
using AA4=Historical<TunedTS808<2,true,1>,90>;

template<class T> constexpr double delay=48;
template<bool B> constexpr double delay<BehavioralTs808<B>> = BehavioralTs808<B>::Latency;
template<class T,int D> constexpr double delay<Historical<T,D>> = Historical<T,D>::delay;
// The final half-sample averaging is at 192 kHz in AA4.
template<> constexpr double delay<AA4> =22.625;

double db(double x) {return 20*std::log10(std::max(x,1e-15));}
double sine(unsigned n,double hz) {return std::sin(2*pi*hz*(n%rate)/rate);}

template<class Tone>
Samples source(unsigned count,Tone tone) {
    Samples x(count);
    for(unsigned n=0;n<count;++n) x[n]=tone(n);
    return x;
}

struct Run {Samples out; unsigned faults=0, clamps=0;};
template<class T>
Run play(Ts808Controls p,const Samples& x) {
    T model;
    if(!model.prepare(rate,p)) throw std::runtime_error("Preparation refused");
    Run r;
    r.out.reserve(x.size());
    for(float v:x) {
        const auto y=model.process(v);
        if(!std::isfinite(y)) throw std::runtime_error("Nonfinite sample");
        r.out.push_back(y);
    }
    if constexpr(!std::is_same_v<T,AA1> && !std::is_same_v<T,AA2> && !std::is_same_v<T,AA4>) {r.faults=model.failures();r.clamps=model.outputClamps();}
    return r;
}

Complex component(const Samples& x,double hz,unsigned frames,double latency) {
    const auto step=std::polar(1.,-2*pi*hz/rate);
    auto rotation=std::polar(1.,2*pi*hz*(latency-double(x.size()-frames))/rate);
    Complex sum=0;
    for(std::size_t n=x.size()-frames;n<x.size();++n) {sum+=double(x[n])*rotation;rotation*=step;}
    return sum*(2./frames);
}
double rms(const Samples& x,unsigned first,unsigned last) {
    double e=0;
    for(unsigned n=first;n<last;++n)e+=double(x[n])*x[n];
    return std::sqrt(e/(last-first));
}
template<class Candidate>
void tones(std::string_view label,Ts808Controls p,double hz,double amplitude,bool im) {
    const auto input=source(10560,[&](unsigned n) {
        return im ? amplitude*.5*(sine(n,hz)+sine(n,hz+400)) : amplitude*sine(n,hz);
    });
    const auto r=play<Ts808>(p,input),c=play<Candidate>(p,input);
    const double offset=delay<Candidate>;
    const auto a=component(r.out,hz,4800,48),b=component(c.out,hz,4800,offset);
    const auto level=db(std::abs(a)),candidateLevel=db(std::abs(b));
    const double gain=candidateLevel-level,phase=std::arg(b*std::conj(a))*180/pi;
    double largest=0,worst=0;
    const auto measure=[&](double f) {
        if(f>=rate/2)return;
        const auto ar=db(std::abs(component(r.out,f,4800,48)));
        const auto cr=db(std::abs(component(c.out,f,4800,offset)));
        if(((ar>=-75 && ar>=level-40) || (cr>=-75 && cr>=candidateLevel-40)) && std::abs(ar-cr)>largest)
            {largest=std::abs(ar-cr);worst=f;}
    };
    if(im)for(double f:{300.,1100.,1500.,1800.,1900.,2500.,2900.})measure(f);
    else for(unsigned h=2;h<=9;++h)measure(h*hz);
    const bool pass=level< -70 || (std::abs(gain)<=2 && std::abs(phase)<=20);
    std::cout<<label<<','<<(im?"im":"tone")<<','<<p.drive<<','<<p.tone<<','<<p.level<<','<<amplitude<<','<<hz<<','
             <<level<<','<<gain<<','<<phase<<','<<largest<<','<<worst<<','<<pass<<','<<(largest<=6)<<','<<r.faults<<','<<c.faults<<'\n';
}

struct Alias {double residual=0,peak=0;unsigned bin=0;};
Alias aliasEnergy(const Samples& x,unsigned fundamental) {
    std::vector<Complex> spectrum(window);
    for(unsigned n=0;n<window;++n)spectrum[n]=x[x.size()-window+n];
    ratlab::fft(spectrum);
    double total=0,peak=0;
    unsigned at=0;
    for(unsigned k=1;k<=window/2;++k) {
        if(k%fundamental==0)continue;
        const double weight=k==window/2 ? 1 : 2;
        total+=weight*std::norm(spectrum[k]);
        const double bin=weight*std::abs(spectrum[k]);
        if(bin>peak){peak=bin;at=k;}
    }
    return {db(std::sqrt(total)/window),db(peak/window),at};
}
template<class Candidate>
void alias(std::string_view label,Ts808Controls p,unsigned bin,double amplitude) {
    const double hz=double(bin)*rate/window;
    const auto input=source(settle+window,[&](unsigned n){return amplitude*sine(n,hz);});
    const auto r=play<Ts808>(p,input),c=play<Candidate>(p,input);
    const auto a=aliasEnergy(r.out,bin),b=aliasEnergy(c.out,bin);
    const double ceiling=hz<=4400 ? -60 : -45;
    const double relative=std::max(a.residual,-75.)+6;
    std::cout<<label<<','<<p.drive<<','<<p.tone<<','<<p.level<<','<<amplitude<<','<<hz<<','<<a.residual<<','<<b.residual<<','
             <<b.peak<<','<<double(b.bin)*rate/window<<','<<(a.residual<=ceiling)<<','
             <<(b.residual<=ceiling)<<','<<(b.residual<=relative)<<','<<r.faults<<','<<c.faults<<'\n';
}
template<class Candidate>
void transients(std::string_view label,Ts808Controls p) {
    const auto input=source(14200,[](unsigned n){
        if(n<800 || n>=7000)return 0.;
        const unsigned t=n-800;
        return .32*sine(t,385)*std::exp(-double(t)/3000)+.08*sine(t,2700)*std::exp(-double(t)/650);
    });
    const auto r=play<Ts808>(p,input),c=play<Candidate>(p,input);
    const auto aligned=tsreclab::aligned(c.out,delay<Candidate>,14100);
    for(auto [s,e]:{std::pair{800u,1280u},std::pair{1280u,2720u},std::pair{2720u,6800u},std::pair{7000u,14000u}}) {
        const double a=db(rms(r.out,s+48,e+48)),b=db(rms(aligned,s,e));
        std::cout<<label<<','<<p.drive<<','<<p.tone<<','<<p.level<<','<<s<<','<<e<<','<<a<<','<<b<<','<<(a< -80 || std::abs(a-b)<=2)<<','<<r.faults<<','<<c.faults<<'\n';
    }
}
template<class Candidate>
void stress(std::string_view label,bool hard,unsigned part) {
    const Ts808Controls cases[]={{.13f,.19f,.38f},{.57f,.62f,.79f},{.83f,.31f,.21f}};
    const auto p=hard ? Ts808Controls{1,.5f,.5f,false} : cases[part];
    std::cout<<"variant,mode,drive,tone,level,conditioned,H1_delta_dB,H1_delta_deg,peak_reference,peak_error,peak_limit,max_window_dB,reference_faults,candidate_faults,pass\n";
    for(bool condition:{false,true}) {
        if(hard && condition)continue;
        const auto x=source(10800,[&](unsigned n) {
            if(hard)return n>=480 && n<5280 ? .8*sine(n-480,10000) : 0.;
            return (condition && n>=480 && n<2880 ? .48*sine(n-480,389) : 0.)+
                   (n>=3220 && n<6250 ? .023*sine(n-3220,1847) : 0.)+
                   (n>=7100 && n<7520 ? .024 : 0.);
        });
        const auto r=play<Ts808>(p,x),c=play<Candidate>(p,x);
        const auto a=tsreclab::aligned(r.out,48,10600),b=tsreclab::aligned(c.out,delay<Candidate>,10600);
        const double hz=hard?10000:1847;
        const auto subset=[](const Samples& z,unsigned begin,unsigned end){return Samples(z.begin()+begin,z.begin()+end);};
        const auto ar=component(subset(a,hard?3000:3600,hard?5160:6000),hz,hard?2160:2400,0.);
        const auto b0=component(subset(b,hard?3000:3600,hard?5160:6000),hz,hard?2160:2400,0.);
        const double g=db(std::abs(b0))-db(std::abs(ar)),phase=std::arg(b0*std::conj(ar))*180/pi;
        const auto windows=hard ? std::array{std::pair{480u,600u},std::pair{600u,5150u},
                                      std::pair{5200u,5500u},std::pair{5500u,6350u}} :
                                  std::array{std::pair{2880u,3220u},std::pair{3220u,3450u},
                                      std::pair{3450u,6250u},std::pair{6250u,8500u}};
        double peak=0,error=0,maxDelta=0;
        for(unsigned n=0;n<a.size();++n) {
            peak=std::max(peak,double(std::abs(a[n])));
            error=std::max(error,double(std::abs(a[n]-b[n])));
        }
        for(auto [start,end]:windows) {
            const double level=db(rms(a,start,end));
            if(level>=-80)maxDelta=std::max(maxDelta,std::abs(db(rms(b,start,end))-level));
        }
        const double limit=std::max(.0025,.2*peak);
        const bool ok=(db(std::abs(ar))< -70 || (std::abs(g)<=2 && std::abs(phase)<=20))
                      && maxDelta<=2 && (!hard || error<=limit) && !r.faults && !c.faults;
        std::cout<<label<<','<<(hard?"hard":"recovery")<<','<<p.drive<<','<<p.tone<<','<<p.level<<','
                 <<condition<<','<<g<<','<<phase<<','<<peak<<','<<error<<','<<limit<<','<<maxDelta<<','
                 <<r.faults<<','<<c.faults<<','<<ok<<'\n';
    }
}
template<class Candidate>
void run(std::string_view label,std::string_view mode,bool history,unsigned part) {
    if(mode=="tones"){
        std::cout<<"variant,kind,drive,tone,level,volts,hz,reference_H1_dBFS,H1_delta_dB,H1_delta_deg,strong_delta_dB,strong_hz,H1_pass,strong_pass,reference_faults,candidate_faults\n";
        if(history) {
            for(double a:{.005,.05,.4}) {
                for(double hz:{200.,1000.,7300.})tones<Candidate>(label,{1,.5f,.5f,false},hz,a,false);
                tones<Candidate>(label,{1,.5f,.5f,false},700,a,true);
            }
        } else {
            for(unsigned t=0;t<3;++t)for(float d:{0.f,.5f,1.f}) {
                if(t!=part)continue;
                const Ts808Controls p{d,t*.5f,.5f,false};
                for(double a:{.005,.05,.4}) {
                    for(double hz:{200.,1000.,7300.})tones<Candidate>(label,p,hz,a,false);
                    tones<Candidate>(label,p,700,a,true);
                }
                for(float l:{0.f,1.f})tones<Candidate>(label,{d,t*.5f,l,false},1000,.05,false);
            }
        }
        if(!history) {
            const Ts808Controls p[]={{.13f,.19f,.38f},{.37f,.62f,.79f},{.63f,.31f,.21f}};
            for(double a:{.007,.12,.31}) {
                tones<Candidate>(label,p[part],430,a,false);
                tones<Candidate>(label,p[part],5100,a,false);
                tones<Candidate>(label,p[part],700,a,true);
            }
        }
    } else if(mode=="alias"){
        std::cout<<"variant,drive,tone,level,volts,hz,reference_dBFS,candidate_dBFS,largest_dBFS,largest_hz,reference_absolute_pass,absolute_pass,relative_pass,reference_faults,candidate_faults\n";
        if(history)for(double a:{.025,.15,.4})for(unsigned bin:{63,229,367,623,1027,1909})
            alias<Candidate>(label,{1,.5f,.5f,false},bin,a);
        else for(float d:{0.f,.5f,1.f})for(double a:{.025,.15,.4})for(unsigned bin:{63,229,367,623,1027,1909})
            alias<Candidate>(label,{d,part*.5f,.5f,false},bin,a);
    } else if(mode=="attack"){
        std::cout<<"variant,drive,tone,level,start,end,ref_dBFS,candidate_dBFS,pass,reference_faults,candidate_faults\n";
        if(history) transients<Candidate>(label,{1,.5f,.5f,false});
        else for(float d:{0.f,.5f,1.f}) transients<Candidate>(label,{d,part*.5f,.5f,false});
    } else if(mode=="hard" || mode=="recovery") {
        if(history)throw std::runtime_error("Historical comparison only supports fixed screen");
        stress<Candidate>(label,mode=="hard",part);
    } else throw std::runtime_error("Use tones, alias, attack, recovery or hard");
}

int main(int argc,char** argv) {
    if(argc!=4)throw std::runtime_error("Use screen a|b|aa1|aa2|aa4 MODE PART");
    const std::string_view target=argv[1],mode=argv[2];const unsigned part=std::stoul(argv[3]);
    if(part>2)throw std::runtime_error("Tone index 0–2");
    std::cout<<std::setprecision(9);
    if(target=="a")run<BehavioralTs808<false>>(target,mode,false,part);
#if defined(REC013_SECOND)
    else if(target=="b")run<BehavioralTs808<true>>(target,mode,false,part);
#endif
    else if(target=="aa1")run<AA1>(target,mode,true,part);
    else if(target=="aa2")run<AA2>(target,mode,true,part);
    else if(target=="aa4")run<AA4>(target,mode,true,part);
    else throw std::runtime_error("Unknown candidate");
}
