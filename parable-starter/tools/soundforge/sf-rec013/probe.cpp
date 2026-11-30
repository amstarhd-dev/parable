#include "parable_ts808.h"
#include "lab_wav.h"

#include <array>
#include <cmath>
#include <complex>
#include <iomanip>
#include <iostream>
#include <string_view>

using namespace parable::dsp;
using lab::require;
namespace {
constexpr unsigned rate=768000;
constexpr double pi=3.14159265358979323846;
using Complex=std::complex<double>;
constexpr std::array<double,25> frequencies{31,43,61,89,131,191,277,397,563,797,1129,1597,2267,3191,4507,6359,8933,11003,13733,53,103,233,661,1499,10037};
using Nodes=std::array<double,9>;
const char* channels="plus,minus,clip,tone,jack,gap,c3,i_loaded,i_diodes";

Nodes readings(const Ts808& m) {
    const auto& n=m.nodes();
    return {n[Ts808::Plus],n[Ts808::Minus],n[Ts808::Clip],n[Ts808::ToneOut],n[Ts808::Jack],
            n[Ts808::Clip]-n[Ts808::Minus],m.capacitorVolts(2),
            (n[Ts808::Minus]-m.capacitorVolts(2))/4700.+(n[Ts808::Minus]-n[Ts808::Plus])/5e6,
            m.diodeAmps(1)-m.diodeAmps(0)};
}

void spectral(std::string_view group,Ts808Controls c,double hz,double a,bool two=false) {
    Ts808 m;
    require(m.prepare(rate,c,Ts808Rate::Reference1x),"Virtual circuit prepare");
    const auto dc=readings(m);
    const double start=.075;
    // Train at an integer count of periods with a separate Hann-weighted
    // projection at each frequency. Orthogonality of IM bins follows from 1 s.
    const unsigned active=two ? rate/2 : unsigned(std::ceil(std::max(.035,6/hz)*rate));
    constexpr unsigned terms=6;
    const std::array<double,terms> f=two ? std::array<double,terms>{hz,1273,347,810,1736,2083}
                                         : std::array<double,terms>{hz,2*hz,3*hz,5*hz,7*hz,9*hz};
    std::array<std::array<Complex,10>,terms> acc{};
    double weightSum=0;
    unsigned rails=0,slew=0;
    for(unsigned i=0;i<unsigned(start*rate)+active;++i) {
        const double t=double(i)/rate;
        const float x=float(a*(two ? .5*(std::sin(2*pi*hz*t)+std::sin(2*pi*1273*t)) : std::sin(2*pi*hz*t)));
        m.process(x);
        if(i<unsigned(start*rate))continue;
        const auto n=readings(m);
        const auto j=i-unsigned(start*rate);
        const double w=.5-.5*std::cos(2*pi*j/active);
        weightSum+=w;
        const unsigned end=group=="linear" ? 1 : terms;
        for(unsigned k=0;k<end;++k) {
            const Complex rot=std::polar(w,-2*pi*f[k]*t);
            acc[k][0]+=rot*double(x);
            for(unsigned q=0;q<dc.size();++q)acc[k][q+1]+=rot*(n[q]-dc[q]);
        }
        rails=m.railSamples();slew=m.slewSamples();
    }
    const unsigned end=group=="linear" ? 1 : terms;
    for(unsigned k=0;k<end;++k) {
        std::cout<<group<<','<<c.drive<<','<<c.tone<<','<<c.level<<','<<int(c.openD2)<<','<<a<<','<<hz<<','<<f[k]<<','<<rails<<','<<slew<<','<<m.failures();
        for(auto q:acc[k])std::cout<<','<<q.real()*2/weightSum<<','<<q.imag()*2/weightSum;
        std::cout<<'\n';
    }
}

void staticPort() {
    std::cout<<"drive,open_D2,volts,hz,seconds,"<<channels<<",diode1_A,diode2_A\n";
    for(float d:{.15f,.45f,.75f})for(bool fault:{false,true})for(double a:{.006,.065,.27,.65}) {
        Ts808 m;
        require(m.prepare(rate,{d,.5f,.57f,fault},Ts808Rate::Reference1x),"Port probe");
        const unsigned warm=rate/14;
        for(unsigned n=0;n<warm+5600;++n) {
            const double t=double(n)/rate;
            m.process(float(a*std::sin(2*pi*137*t)));
            if(n>=warm && (n-warm)%35==0) {
                std::cout<<d<<','<<int(fault)<<','<<a<<",137,"<<t;
                for(double v:readings(m))std::cout<<','<<v;
                std::cout<<','<<m.diodeAmps(0)<<','<<m.diodeAmps(1)<<'\n';
            }
        }
        require(m.failures()==0,"Virtual port failed");
    }
}

void memory() {
    std::cout<<"drive,conditioned,seconds,input,"<<channels<<"\n";
    for(float d:{.15f,.45f,.75f})for(bool prior:{false,true}) {
        Ts808 m;
        require(m.prepare(rate,{d,.56f,.57f,false},Ts808Rate::Reference1x),"Memory probe");
        for(unsigned n=0;n<rate/5;++n) {
            const double t=double(n)/rate;
            const auto gate=[](double t,double start,double end){return t>=start && t<end;};
            const float x=float((prior && gate(t,.015,.060) ? .55*std::sin(2*pi*331*(t-.015)) : 0.)+
                 (gate(t,.073,.104) ? .018*std::sin(2*pi*1651*(t-.073)) : 0.)+
                 (gate(t,.130,.141) ? .02 : 0.));
            m.process(x);
            if(n%96==0) {
                std::cout<<d<<','<<int(prior)<<','<<t<<','<<x;
                for(double v:readings(m))std::cout<<','<<v;
                std::cout<<'\n';
            }
        }
        require(!m.failures(),"Reference memory probe failed");
    }
}
}

int main(int argc,char** argv) {
    require(argc==2,"probe linear|amplitude|sweep|port|memory");
    std::cout<<std::setprecision(10);
    const std::string_view mode=argv[1];
    if(mode=="port") {staticPort();return 0;}
    if(mode=="memory") {memory();return 0;}
    std::cout<<"group,drive,tone_control,level,open_D2,volts,stimulus_hz,bin_hz,rails,slew,faults";
    for(const char* c:{"in","plus","minus","clip","tone","jack","gap","c3","i_loaded","i_diodes"})
        std::cout<<','<<c<<"_re,"<<c<<"_im";
    std::cout<<'\n';
    if(mode=="linear") {
        for(double hz:frequencies) {
            for(float t:{0.f,.125f,.25f,.375f,.5f,.625f,.75f,.875f,1.f})
                spectral(mode,{.35f,t,.57f,false},hz,.00003);
            for(float l:{.0625f,.125f,.25f,.375f,.5f,.625f,.75f,.875f,1.f})
                spectral(mode,{.35f,.56f,l,false},hz,.00003);
        }
    } else if(mode=="sweep") {
        for(float d:{.15f,.45f,.75f})
            for(double a:{.006,.065,.27})
                for(unsigned i=0;i<19;++i)
                    spectral(mode,{d,.56f,.57f,false},frequencies[i],a);
    } else if(mode=="amplitude") {
        for(float d:{.15f,.45f,.75f}) {
            for(double a:{.001,.006,.018,.065,.15,.27,.45,.65})for(double hz:{137.,719.,2713.})
                spectral(mode,{d,.56f,.57f,false},hz,a);
            spectral(mode,{d,.56f,.57f,false},463,.12,true);
        }
        spectral(mode,{.45f,.56f,.57f,true},719,.15);
    } else require(false,"Unknown mode");
}
