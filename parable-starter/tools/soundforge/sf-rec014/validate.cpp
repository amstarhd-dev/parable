#include "behavior.h"
#include "recovered.h"
#include "rat_measure.h"
#include "soundforge/analysis.h"

#include <chrono>
#include <iomanip>
#include <string_view>

namespace {
using namespace parable::dsp;
using Samples=std::vector<float>;
using Z=std::complex<double>;
using lab::require;
constexpr unsigned rate=48000;
constexpr double tau=6.2831853071795864769;
constexpr float gains[]{.02f,.35f,.9f};
constexpr float colors[]{0.f,.5f,1.f};

#if defined(REC014_CORRECTION)
using Candidate=BehavioralRat<4>;
#else
using Candidate=BehavioralRat<2>;
#endif

double db(double x) {return 20*std::log10(std::max(x,1e-15));}
double sine(unsigned n,double f,double a) {return a*std::sin(tau*f*(n%rate)/rate);}
float inputAt(unsigned n,unsigned k,unsigned period,double amplitude) {
    return float(amplitude*std::sin(tau*k*(n%period)/period));
}
void begin(Rat& m,RatControls p) {require(m.configure(rate,p),"Original LabRAT configure");}
void begin(RecoveredRat& m,RatControls p) {require(m.configure(rate,p),"Approved reference configure");}
void begin(Candidate& m,RatControls p) {require(m.prepare(p),"Behavioral model prepare");}
float tick(Rat& m,float x) {return m.process(x);}
float tick(RecoveredRat& m,float x) {return m.processTuned(x);}
float tick(Candidate& m,float x) {return m.process(x);}
template<class M> bool healthy(const M&) {return true;}
bool healthy(const Candidate& m) {
    const auto c=m.counts();
    return !c.clamps && !c.resets && !c.invalid && !c.overload;
}
template<class M,class Signal>
Samples render(RatControls p,unsigned count,const Signal& signal) {
    M m;
    begin(m,p);
    Samples y(count);
    for(unsigned n=0;n<count;++n) {
        y[n]=tick(m,signal(n));
        require(std::isfinite(y[n])&&std::abs(y[n])<=1,"Invalid rendered sample");
    }
    require(healthy(m),"Unexpected candidate containment during valid signal");
    return y;
}
template<class Signal> auto both(RatControls p,unsigned count,const Signal& x) {
    return std::array{render<Rat>(p,count,x),render<RecoveredRat>(p,count,x),render<Candidate>(p,count,x)};
}
Z component(const Samples& x,unsigned start,unsigned stop,double f) {
    Z z=0,phase=std::polar(1.,-tau*f*(start%rate)/rate);
    const auto step=std::polar(1.,-tau*f/rate);
    for(unsigned i=start;i<stop;++i){z+=double(x[i])*phase;phase*=step;}
    return z*(2./(stop-start));
}
double rms(const Samples& x,unsigned start,unsigned stop) {
    double energy=0;
    for(unsigned i=start;i<stop;++i)energy+=double(x[i])*x[i];
    return std::sqrt(energy/(stop-start));
}
constexpr const char* identity[]={"original","approved"};

struct Nonharmonics {double residual,peak;unsigned bin;};
Nonharmonics noise(const Samples& wave,unsigned harmonic) {
    constexpr unsigned size=8192;
    std::vector<Z> spectrum(wave.end()-size,wave.end());
    ratlab::fft(spectrum);
    double total=0,peak=0;unsigned bin=0;
    for(unsigned k=1;k<=size/2;++k) if(k%harmonic) {
        const double w=k==size/2?1:2;
        total+=w*std::norm(spectrum[k]);
        const double p=w*std::abs(spectrum[k]);
        if(p>peak) {peak=p;bin=k;}
    }
    return {db(std::sqrt(total)/size),db(peak/size),bin};
}
void alias(unsigned part) {
    constexpr unsigned size=8192;
    std::cout<<"reference,distortion,filter,volume,volts,hz,ref_alias_dBFS,candidate_alias_dBFS,"
               "absolute_ceiling_dBFS,relative_ceiling_dBFS,largest_dBFS,largest_hz,ref_absolute,absolute,relative,new_absolute_miss,H1_dB,H1_deg,H1_pass\n";
    for(float f:colors)for(double a:{.025,.2,.4})for(unsigned k:{53u,127u,379u,741u,1245u,2053u,3931u}) {
        const double hz=double(k)*rate/size;
        constexpr unsigned count=9*size;
        const auto all=both({gains[part],f,.7f},count,[&](unsigned n){return inputAt(n,k,size,a);});
        const auto y=noise(all[2],k);
        const auto yc=component(all[2],count-size,count,hz);
        for(unsigned i=0;i<2;++i) {
            const auto r=noise(all[i],k);
            const auto rc=component(all[i],count-size,count,hz);
            const double cap=hz<=4400?-60:-45,relative=std::max(r.residual,-75.)+6;
            const double delta=db(std::abs(yc))-db(std::abs(rc)),angle=std::arg(yc*std::conj(rc))*180/(tau*.5);
            std::cout<<identity[i]<<','<<gains[part]<<','<<f<<",0.7,"<<a<<','<<hz<<','<<r.residual<<','<<y.residual<<','
                     <<cap<<','<<relative<<','<<y.peak<<','<<double(y.bin)*rate/size<<','<<(r.residual<=cap)<<','
                     <<(y.residual<=cap)<<','<<(y.residual<=relative)<<','<<(r.residual<=cap&&y.residual>cap)<<','
                     <<delta<<','<<angle<<','<<(db(std::abs(rc))< -70 || (std::abs(delta)<=2&&std::abs(angle)<=20))<<'\n';
        }
    }
}

void spectrum(RatControls p,double a,double f,bool two) {
    constexpr unsigned cycle=4800,count=4*cycle;
    const auto w=both(p,count,[&](unsigned n) {
        return float(two ? sine(n,f,a*.5)+sine(n,f+400,a*.5) : sine(n,f,a));
    });
    const auto measure=[](const Samples& s,double hz){return component(s,count-cycle,count,hz);};
    const auto c=measure(w[2],f);
    for(unsigned i=0;i<2;++i) {
        const auto r=measure(w[i],f);
        const auto l=db(std::abs(r)),m=db(std::abs(c));
        const auto delta=m-l,angle=std::arg(c*std::conj(r))*180/(tau*.5);
        double error=0,worst=0;
        const auto band=[&](double b) {
            if(b>=rate/2)return;
            const double rr=db(std::abs(measure(w[i],b))),cc=db(std::abs(measure(w[2],b)));
            if(((rr>=-75 && rr>=l-40)||(cc>=-75 && cc>=m-40))&&std::abs(rr-cc)>error) {
                error=std::abs(rr-cc);worst=b;
            }
        };
        if(two) for(double b:{f+400,2*f+400,f-400,f+800,3*f+800,3*f+400})band(b);
        else for(unsigned h=2;h<=9;++h)band(h*f);
        std::cout<<identity[i]<<','<<(two?"im":"tone")<<','<<p.distortion<<','<<p.filter<<','<<p.volume
                 <<','<<a<<','<<f<<','<<l<<','<<delta<<','<<angle<<','<<error<<','<<worst<<','
                 <<(l< -70 || (std::abs(delta)<=2 && std::abs(angle)<=20))<<','<<(error<=6)<<'\n';
    }
}
void tones(unsigned part) {
    std::cout<<"reference,case,distortion,filter,volume,volts,hz,H1_ref_dBFS,H1_dB,H1_deg,"
               "strong_delta_dB,strong_hz,H1_pass,strong_pass\n";
    for(float f:colors) {
        for(double a:{.01,.15,.4})for(double hz:{200.,1000.,7300.})spectrum({gains[part],f,.7f},a,hz,false);
        for(double a:{.025,.2,.4})spectrum({gains[part],f,.7f},a,700,true);
    }
    const RatControls interiors[]={{.053f,.24f,.31f},{.61f,.68f,.91f},{.84f,.37f,.54f}};
    for(double a:{.004,.047,.36})for(double f:{233.,997.,7777.})
        spectrum(interiors[part],a,f,false);
}
void transients(unsigned part) {
    constexpr unsigned count=32768;
    std::cout<<"reference,case,distortion,filter,volume,conditioned,start,end,reference_dBFS,candidate_dBFS,delta_dB,pass\n";
    for(unsigned f=0;f<4;++f) for(bool conditioned:{false,true}) {
        const RatControls interior[]={{.073f,.23f,.41f},{.61f,.66f,.81f},{.91f,.34f,.53f}};
        const auto p=f<3? RatControls{gains[part],colors[f],.7f}:interior[part];
        const auto all=both(p,count,[&](unsigned n) {
            if(n<4000)return float(conditioned?sine(n,331,.56):0);
            if(n>=5450 && n<21700) {
                const auto t=n-5450;
                return float(sine(t,397,.27)*std::exp(-double(t)/4330)+sine(t,2291,.066)*std::exp(-double(t)/687));
            }
            if(n>=22333&&n<23500)return .14f;
            if(n>=25400&&n<26111)return float(sine(n-25400,10987,.78));
            return 0.f;
        });
        for(const auto& window:std::array<std::pair<unsigned,unsigned>,7>{{{4150u,5200u},{5450u,5975u},{5975u,8060u},
                                         {22000u,23550u},{23700u,25200u},{25400u,26200u},{26500u,32500u}}}) {
            const auto a=window.first+Candidate::latency,b=window.second+Candidate::latency;
            const double result=db(rms(all[2],a,b));
            for(unsigned i=0;i<2;++i) {
                const double ref=db(rms(all[i],a,b));
                std::cout<<identity[i]<<",attack_recovery,"<<p.distortion<<','<<p.filter<<','<<p.volume
                         <<','<<conditioned<<','<<window.first<<','<<window.second<<','<<ref<<','
                         <<result<<','<<result-ref<<','<<(ref< -80||std::abs(result-ref)<=2)<<'\n';
            }
        }
    }
}
void guards() {
    std::cout<<"distortion,filter,volume,invalid,overload,clean_resets,clean_clamps,overload_clamps,pass\n";
    for(float d:{0.f,.026f,.47f,.85f,1.f})for(float f:{0.f,.33f,1.f})for(float v:{0.f,.61f,1.f}) {
        const RatControls p{d,f,v};
        Candidate a,b;
        require(a.prepare(p)&&b.prepare(p),"Guard prepare");
        require(!a.prepare({NAN,f,v})&&!a.prepare({d,-.1f,v})&&!a.prepare({d,f,1.01f}),"Invalid knobs");
        for(unsigned n=0;n<16384;++n) {
            const float x=n<8000?float(sine(n,19313,.64)):(n<12000?float(sine(n,123,.17)):0);
            if(n%1024==0)for(float invalid:{NAN,INFINITY,-INFINITY})
                require(a.process(invalid)==0,"Invalid input output");
            const float y=a.process(x);
            require(y==b.process(x)&&std::isfinite(y)&&std::abs(y)<=1&&(v!=0||y==0),"Determinism or audio bounds");
        }
        require(a.counts().invalid==48&&!a.counts().resets&&!a.counts().clamps,"Unexpected ordinary failure");
        for(unsigned n=0;n<256;++n)require(std::isfinite(a.process(n&1?11:-9)),"Overload containment");
        const auto c=a.counts();
        require(c.overload==256&&!c.resets,"Overload counts");
        a.stop();
        require(a.process(.1f)==0,"Stopped output");
        a.reset();
        b.reset();
        for(unsigned n=0;n<384;++n)require(a.process(0)==0 && b.process(0)==0,"Reset silence");
        std::cout<<d<<','<<f<<','<<v<<','<<c.invalid<<','<<c.overload<<','<<c.resets<<",0,"<<c.clamps<<",1\n";
    }
}
}

int main(int argc,char** argv) {
    require(argc==3,"validate alias|tones|transients|guards 0|1|2");
    const unsigned part=unsigned(std::stoi(argv[2]));
    require(part<3,"Partition");
    const std::string_view mode=argv[1];
    std::cout<<std::setprecision(10);
    if(mode=="alias")alias(part);
    else if(mode=="tones")tones(part);
    else if(mode=="transients")transients(part);
    else if(mode=="guards")guards();
    else require(false,"Unknown validation mode");
}
