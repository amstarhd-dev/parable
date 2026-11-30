#include "parable_muff.h"
#include "muff_device.h"
#include "muff_stimulus.h"

#include <algorithm>
#include <complex>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string_view>
#include <vector>

namespace {
using namespace parable::dsp;
using Complex=std::complex<double>;
using Row=std::array<double,38>;
constexpr double pi=3.14159265358979323846;
constexpr double tau=2*pi;
constexpr unsigned count=38;
constexpr std::array<float,5> controls{0,.25f,.5f,.75f,1};
constexpr const char* names[]={"input_V","B4","C4","E4","B3","C3","E3","B2","C2","E2",
    "B1","C1","E1","sustain_wiper","tone_low","tone_high","D3","D2","tone_V","jack_V",
    "input_A","D3_A","D2_A","Q4_forward_A","Q4_reverse_A","Q3_forward_A","Q3_reverse_A",
    "Q2_forward_A","Q2_reverse_A","Q1_forward_A","Q1_reverse_A",
    "input_cap_V","interstage4_cap_V","interstage3_cap_V","interstage2_cap_V","Q3_block_V","Q2_block_V","tone_cap_V"};
static_assert(sizeof(names)/sizeof(names[0])==count);
void need(bool ok,const char* message){if(!ok)throw std::runtime_error(message);}

Row read(const Muff& m,double x) {
    Row data{};
    const auto& nodes=m.nodes();
    data[0]=x;
    for(unsigned j=0;j<Muff::kNodes;++j)data[j+1]=nodes[j];
    data[18]=m.toneVolts();data[19]=m.jackVolts();data[20]=m.inputAmps();
    data[21]=m.diodeAmps(0);data[22]=m.diodeAmps(1);
    for(unsigned stage=0;stage<4;++stage) {
        const unsigned q=3*stage;
        data[23+2*stage]=1e-14*std::expm1((nodes[q]-nodes[q+2])/muff_detail::vt);
        data[24+2*stage]=1e-14*std::expm1((nodes[q]-nodes[q+1])/muff_detail::vt);
    }
    const unsigned caps[]={0,3,4,12,5,6,2};
    for(unsigned q=0;q<7;++q)data[31+q]=m.capacitorVolts(caps[q]);
    return data;
}

struct Lab {
    unsigned fs;
    void spectral(std::string_view group,MuffConfig p,double a,double f,unsigned bins,double f2=0) const {
        Muff m;
        need(m.prepare(float(fs),p,MuffRate::Reference1x),"Offline prepare");
        const unsigned window=f2?fs:unsigned(std::round(fs*std::ceil(.038*f)/f));
        const unsigned k=unsigned(std::round(f*window/fs)), j=unsigned(std::round(f2*window/fs));
        const unsigned warm=unsigned(.17*fs);
        const unsigned nsettle=(warm/window+1)*window;
        std::array<unsigned,9> h{};
        if(f2)h={k,j,j-k,2*k+j,2*j-k,2*j+k,j-2*k,2*k,2*j};
        else for(unsigned i=0;i<9;++i)h[i]=(i+1)*k;
        using Spectra=std::array<Complex,count>;
        std::array<Spectra,9> components{};
        std::array<Complex,9> step{},phase{};
        phase.fill(1);
        for(unsigned i=0;i<bins;++i)step[i]=std::polar(1.,-tau*h[i]/window);
        const Row bias=read(m,0);
        Row dc{},lo=bias,hi=bias;
        for(unsigned n=0;n<nsettle+window;++n) {
            const unsigned i=n%window;
            const auto x=float(a*(std::sin(tau*k*i/window)+(j?std::sin(tau*j*i/window):0)));
            m.process(x);
            if(n<nsettle)continue;
            const auto row=read(m,x);
            for(unsigned l=0;l<count;++l) {
                const double v=row[l];
                need(std::isfinite(v),"Nonfinite specimen");
                dc[l]+=v;lo[l]=std::min(lo[l],v);hi[l]=std::max(hi[l],v);
                for(unsigned q=0;q<bins;++q)if(h[q]<window/2)components[q][l]+=(v-bias[l])*phase[q];
            }
            for(unsigned q=0;q<bins;++q)phase[q]*=step[q];
        }
        for(unsigned q=0;q<bins;++q)if(h[q]<window/2) {
            std::cout<<group<<','<<p.highR15<<','<<fs<<','<<p.sustain<<','<<p.tone<<','<<p.volume<<','
                     <<a<<','<<f<<','<<double(k)*fs/window<<','<<double(j)*fs/window<<','
                     <<double(h[q])*fs/window<<','<<window<<','<<m.failures()<<','<<m.inputClamps();
            for(unsigned i=0;i<count;++i) {
                const auto z=2.*components[q][i]/double(window);
                std::cout<<','<<z.real()<<','<<z.imag()<<','<<dc[i]/window<<','<<lo[i]<<','<<hi[i]<<','<<bias[i];
            }
            std::cout<<'\n';
        }
    }

    void tones(std::string_view mode) const {
        std::cout<<"group,high_R15,rate_hz,sustain,tone,volume,input_peak_V,requested_hz,f0_hz,f1_hz,bin_hz,samples,failures,input_clamps";
        for(const auto* name:names)
            std::cout<<','<<name<<"_re,"<<name<<"_im,"<<name<<"_mean,"<<name<<"_min,"<<name<<"_max,"<<name<<"_bias";
        std::cout<<'\n';
        if(mode=="linear"||mode=="sweep") {
            std::vector<double> grid{41.6,84.7,157.4,404.1,987.7,1979};
            for(unsigned i=0;i<31;++i)grid.push_back(30*std::pow(600.,i/30.));
            for(double f:grid) {
                if(mode=="linear") {
                    for(float k:controls)spectral("sustain",{false,k,.47f,.61f},.000031,f,1);
                    for(float k:controls)spectral("tone",{false,.57f,k,.61f},.000031,f,1);
                    for(float k:controls)spectral("volume",{false,.57f,.47f,k},.000031,f,1);
                } else for(float d:{.18f,.55f,.92f})for(double a:{.0013,.047,.41})
                    spectral(mode,{false,d,.47f,.61f},a,f,6);
            }
        } else if(mode=="amplitude") {
            for(float d:{.18f,.55f,.92f})for(double f:{173.,967.,2713.,13931.})
                for(double a:{.00011,.00053,.0023,.013,.047,.14,.41,.8,1.25})
                    spectral(mode,{false,d,.47f,.61f},a,f,9);
            for(float d:{.18f,.55f,.92f})for(double a:{.0029,.021,.21})
                spectral("intermod",{false,d,.47f,.61f},a,563,9,1583);
        } else if(mode=="convergence") {
            for(float d:{.18f,.92f})for(double f:{173.,967.,13931.})for(double a:{.0013,.41})
                spectral(mode,{false,d,.47f,.61f},a,f,3);
        } else if(mode=="fault-tone") {
            for(bool fault:{false,true})for(double f:{173.,967.,2713.})for(double a:{.0023,.26})
                spectral(mode,{fault,.75f,.5f,.5f},a,f,7);
        } else need(false,"Unknown spectral mode");
    }
    void time(std::string_view mode) const {
        std::cout<<"kind,high_R15,rate_hz,sustain,tone,volume,conditioned,seconds,failures";
        for(const auto* s:names)std::cout<<','<<s;
        std::cout<<'\n';
        const auto capture=[&](MuffConfig p,bool attack,double duration,unsigned stride,const auto& source,
                               double cut=0.) {
            Muff m;
            need(m.prepare(float(fs),p,MuffRate::Reference1x),"Time prepare");
            for(unsigned n=0;n<unsigned(duration*fs);++n) {
                const double t=double(n)/fs;
                const float x=source(t);
                m.process(x);
                if(n%stride || t<cut)continue;
                const auto parts=read(m,x);
                std::cout<<mode<<','<<p.highR15<<','<<fs<<','<<p.sustain<<','<<p.tone<<','<<p.volume<<','<<attack<<','<<t<<','<<m.failures();
                for(double d:parts)std::cout<<','<<d;
                std::cout<<'\n';
            }
        };
        if(mode=="port")for(float d:{.11f,.46f,.89f})for(float t:{.17f,.81f}) {
            capture({false,d,t,.61f},false,.245,fs/12000,[](double s) {
                const double a=s<.17?.008:s<.20?.094:.54;
                return float(a*(.80*std::sin(tau*173*s)+.20*std::sin(tau*967*s)));
            },.145);
        } else if(mode=="memory")for(float d:{.11f,.46f,.89f})for(float c:{.17f,.81f})for(bool a:{false,true}) {
            capture({false,d,c,.61f},a,.61,fs/4000,[&](double t) {
                double y=0;
                if(a&&t<.105)y+=.43*std::sin(tau*251*t);
                if(t>=.133&&t<.27)y+=.006*std::sin(tau*1733*(t-.133));
                if(t>=.31&&t<.332)y+=.15;
                if(t>=.40&&t<.45)y+=.51*std::sin(tau*13931*(t-.40));
                return float(y);
            });
        } else if(mode=="fault-time")for(bool f:{false,true})for(bool a:{false,true}) {
            capture({f,.75f,.5f,.5f},a,.65,fs/8000,[&](double t){return mufflab::history(t,a);});
        } else if(mode=="sustain")for(float d:{.11f,.46f,.89f}) {
            capture({false,d,.47f,.61f},false,2.0,fs/4000,[](double t) {
                const double age=t-.039;
                if(age<0)return 0.f;
                return float(.31*(1-std::exp(-870*age))*std::exp(-2.7*age)
                    *(std::sin(tau*137*age)+.17*std::sin(tau*411*age)));
            });
        } else need(false,"Unknown time mode");
    }
};
}

int main(int argc,char** argv) {
    need(argc==2||argc==3,"probe MODE [192000|384000]");
    const std::string_view mode=argv[1];
    const unsigned fs=argc==3?unsigned(std::stoul(argv[2])):384000;
    need(fs==192000||fs==384000,"Diagnostic integration rate");
    std::cout<<std::setprecision(10);
    Lab lab{fs};
    if(mode=="port"||mode=="memory"||mode=="fault-time"||mode=="sustain")lab.time(mode);
    else lab.tones(mode);
}
