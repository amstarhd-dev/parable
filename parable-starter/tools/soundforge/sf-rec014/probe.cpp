// Offline-only access to the frozen model's diagnostic nodes. No stamps change.
#include <array>
#include <cmath>
#include <complex>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string_view>
#include <vector>
#include "parable_rat.h"

namespace {
using namespace parable::dsp;
using Complex=std::complex<double>;
constexpr double pi=3.14159265358979323846;
constexpr unsigned stages=9, trainingRate=384000;
using Row=std::array<double,stages>;
constexpr const char* labels[]={"input_V","conditioned_V","demand_V","opamp_V",
    "clip_V","filter_V","jack_V","source_A","diode_A"};
constexpr std::array<float,7> knobs{0.f,.125f,.25f,.5f,.75f,.875f,1.f};

void need(bool ok,const char* why) {if(!ok)throw std::runtime_error(why);}
struct Oracle {
    Rat model;
    double fs;
    explicit Oracle(unsigned rate):fs(rate) {}
    void setup(RatControls p,RatCircuit c) {
        need(rat_detail::preparePreamp(model.input_,model.gain_,fs,p,c),"Frozen preamp prepare");
        model.clipper_.prepare(fs,p,c);
        model.rail_=c.supplyVolts/2-c.railMarginVolts;
        model.slewStep_=c.opampSlewVoltsPerUs*1e6/fs;
        model.mode_=RatRate::Reference1x;
        model.reset();
    }
    Row tick(float x) {
        const auto& q=model.clipper_;
        const double h=q.zCoupling;
        model.process(x);
        const auto v=model.lastNodes();
        const double src=q.sourceG*(model.previousOpamp_-v.clip-h);
        const double diode=src-q.filterG*(v.clip-v.tone);
        return {x,model.input_.y[0],v.linearOpamp,v.opamp,v.clip,v.tone,v.jackVolts,src,diode};
    }
};
struct Lab {
    explicit Lab(unsigned fs):oracle(fs),rate(fs) {}
    Oracle oracle;
    unsigned rate;
    using Bins=std::array<std::array<Complex,stages>,9>;
    void harmonic(std::string_view mode,std::string_view fault,RatControls p,RatCircuit c,
                  double amplitude,double f0,double f1,unsigned bins) {
        oracle.setup(p,c);
        // The last record contains whole cycles on the common bin lattice.
        const double spacing=f1>0 ? 1. : f0;
        const auto measured=std::max(512u,unsigned(std::round(rate*std::ceil(.03125*spacing)/spacing)));
        const auto k=unsigned(std::round(f0*measured/rate));
        const auto j=unsigned(std::round(f1*measured/rate));
        const double f=double(k)*rate/measured;
        const double g=double(j)*rate/measured;
        const unsigned warm=unsigned((.19*rate)/measured+1)*measured;
        Bins result{};
        Row means{},peaks{};
        std::array<unsigned,9> outputBins{};
        for(unsigned h=0;h<bins;++h)
            outputBins[h]=f1>0 ? (std::array<unsigned,7>{k,j,j-k,2*k+j,2*j-k,2*j+k,j-2*k})[h] : (h+1)*k;
        std::array<Complex,9> step{};
        for(unsigned h=0;h<bins;++h)step[h]=std::polar(1.,-2*pi*outputBins[h]/measured);
        std::array<Complex,9> ph{};
        ph.fill(1);
        unsigned rail=0,slew=0;
        double prev=0;
        for(unsigned n=0;n<warm+measured;++n) {
            const unsigned i=n%measured;
            const double x=amplitude*(std::sin(2*pi*k*i/measured)+(j ? std::sin(2*pi*j*i/measured) : 0));
            const auto r=oracle.tick(float(x));
            if(n>=warm) {
                for(unsigned s=0;s<stages;++s) {
                    need(std::isfinite(r[s]),"Nonfinite oracle");
                    means[s]+=r[s];peaks[s]=std::max(peaks[s],std::abs(r[s]));
                    for(unsigned h=0;h<bins;++h)if(outputBins[h]<measured/2)
                        result[h][s]+=r[s]*ph[h];
                }
                for(unsigned h=0;h<bins;++h)ph[h]*=step[h];
                rail+=std::abs(r[3])>=3.99999;
                slew+=std::abs(r[3]-prev)>=.99999*.3e6/rate;
            }
            prev=r[3];
        }
        for(unsigned h=0;h<bins;++h)if(outputBins[h]<measured/2) {
            std::cout<<mode<<','<<fault<<','<<rate<<','<<p.distortion<<','<<p.filter<<','<<p.volume
                     <<','<<amplitude<<','<<f0<<','<<f<<','<<g<<','<<double(outputBins[h])*rate/measured
                     <<','<<measured<<','<<rail<<','<<slew;
            for(unsigned s=0;s<stages;++s) {
                const auto z=2.*result[h][s]/double(measured);
                std::cout<<','<<z.real()<<','<<z.imag()<<','<<means[s]/measured<<','<<peaks[s];
            }
            std::cout<<'\n';
        }
    }
    void spectral(std::string_view mode) {
        std::cout<<"group,fault,rate_hz,distortion,filter,volume,input_component_peak_V,requested_hz,f0_hz,f1_hz,bin_hz,samples,rail_samples,slew_samples";
        for(const char* s:labels)std::cout<<','<<s<<"_re,"<<s<<"_im,"<<s<<"_mean,"<<s<<"_peak";
        std::cout<<'\n';
        const auto tone=[&](RatControls p,double a,double f,unsigned harmonics) {
            harmonic(mode,"healthy",p,{},a,f,0,harmonics);
        };
        if(mode=="linear" || mode=="sweep") {
            std::vector<double> frequencies{7.27,11.3,61.7,153.7,1539.4,1591.5,17777};
            for(unsigned n=0;n<31;++n)frequencies.push_back(30*std::pow(600.,double(n)/30));
            for(double f:frequencies) {
                if(mode=="linear") {
                    for(auto d:knobs)tone({d,.42f,.7f},.00037,f,1);
                    for(auto q:knobs)tone({.45f,q,.7f},.00048,f,1);
                    for(float v:{.125f,.375f,.7f,1.f})tone({.45f,.42f,v},.00048,f,1);
                } else for(float d:{.10f,.45f,.95f})for(double a:{.009,.085,.58})
                    tone({d,.42f,.7f},a,f,6);
            }
        } else if(mode=="amplitude") {
            for(float d:{.10f,.45f,.95f})for(double f:{173.,967.,2713.,13931.})
                for(double a:{.0013,.006,.017,.039,.085,.18,.58,1.2,3.5,6.})
                    tone({d,.42f,.7f},a,f,9);
            for(float q:knobs)tone({.62f,q,.7f},.21,2161,6);
            for(float d:{.10f,.45f,.95f})for(double a:{.014,.14,.41})
                harmonic("intermod","healthy",{d,.42f,.7f},{},a,563,1583,7);
        } else if(mode=="convergence") {
            for(float d:{.10f,.95f})for(double f:{61.7,967.,13931.})for(double a:{.009,.58})
                tone({d,.42f,.7f},a,f,3);
        } else if(mode=="fault") {
            for(std::string_view name:{"healthy","diode_open","ruetz","compensation"}) {
                RatCircuit c;
                if(name=="diode_open")c.positiveDiodeConnected=false;
                if(name=="ruetz")c.trebleLegConnected=false;
                if(name=="compensation")c.feedbackCompFarads=1e-7;
                for(double f:{173.,967.,2713.})
                    harmonic(mode,name,{.68f,.42f,.7f},c,.32,f,0,9);
            }
        } else need(false,"Unknown spectral mode");
    }
    void interventions() {
        constexpr const char* interventions[]={"slew_unlimited","clear_coupling","clear_filter","clear_gate","clear_out"};
        std::cout<<"distortion,filter,operation,begin_s,end_s,reference_RMS_V,test_RMS_V,residual_RMS_V,level_delta_dB\n";
        const unsigned pivot=unsigned(.191*rate);
        const unsigned end=unsigned(.218*rate);
        for(float d:{.14f,.46f,.93f})for(float q:{.17f,.77f}) {
            const auto render=[&](int test) {
                oracle.setup({d,q,.7f},{});
                std::vector<double> output(end-pivot);
                if(test==0)oracle.model.slewStep_=8;
                for(unsigned i=0;i<end;++i) {
                    const double t=double(i)/rate;
                    if(i==pivot) {
                        auto& stage=oracle.model.clipper_;
                        if(test==1)stage.zCoupling=0;
                        if(test==2)stage.zTone=0;
                        if(test==3)stage.zGate=0;
                        if(test==4)stage.zOut=0;
                    }
                    const float input=i<pivot?float(.63*std::sin(2*pi*251*t)):
                        float(.053*std::sin(2*pi*1733*(t-.191))+.61*std::sin(2*pi*13931*(t-.191)));
                    const auto v=oracle.tick(input);
                    if(i>=pivot)output[i-pivot]=v[6];
                }
                return output;
            };
            const auto a=render(-1);
            for(unsigned j=0;j<5;++j) {
                const auto b=render(int(j));
                for(const auto& w:std::array<std::array<double,2>,3>{{{0,.0005},{.0005,.005},{.005,.025}}}) {
                    double x=0,y=0,e=0;
                    const unsigned start=unsigned(w[0]*rate),stop=unsigned(w[1]*rate);
                    for(unsigned n=start;n<stop;++n) {
                        x+=a[n]*a[n];y+=b[n]*b[n];e+=(a[n]-b[n])*(a[n]-b[n]);
                    }
                    std::cout<<d<<','<<q<<','<<interventions[j]<<','<<w[0]<<','<<w[1]
                             <<','<<std::sqrt(x/(stop-start))<<','<<std::sqrt(y/(stop-start))
                             <<','<<std::sqrt(e/(stop-start))<<','<<10*std::log10(std::max(y,1e-30)/std::max(x,1e-30))<<'\n';
                }
            }
        }
    }
    void time(std::string_view mode) {
        std::cout<<"kind,rate_hz,distortion,filter,conditioned,seconds,rail,slew,";
        for(unsigned j=0;j<stages;++j)std::cout<<(j?",":"")<<labels[j];
        std::cout<<'\n';
        const unsigned stride=mode=="port" ? rate/48000 : rate/12000;
        for(float d:{.14f,.46f,.93f})for(float q:{.17f,.77f})
          for(bool conditioning:{false,true}) {
            if(mode=="port" && conditioning)continue;
            oracle.setup({d,q,.7f},{});
            double prev=0;
            const double end=mode=="port" ? .28 : .53;
            const double start=mode=="port" ? .20 : 0;
            for(unsigned i=0;i<unsigned(rate*end);++i) {
                const double t=double(i)/rate;
                double x=0;
                if(mode=="port")
                    x=(t<.23 ? .06 : .68)*std::sin(2*pi*173*t);
                else {
                    if(conditioning && t<.13)x+=.61*std::sin(2*pi*251*t);
                    if(t>=.153 && t<.252)x+=.034*std::sin(2*pi*1733*(t-.153));
                    if(t>=.30 && t<.321)x+=.19;
                    if(t>=.36 && t<.38)x+=1.2*std::sin(2*pi*13931*(t-.36));
                }
                const auto r=oracle.tick(float(x));
                if(i%stride==0 && t>=start) {
                    std::cout<<mode<<','<<rate<<','<<d<<','<<q<<','<<conditioning<<','<<t<<','
                             <<(std::abs(r[3])>=3.99999)<<','<<(std::abs(r[3]-prev)>=.99999*.3e6/rate);
                    for(auto v:r)std::cout<<','<<v;
                    std::cout<<'\n';
                }
                prev=r[3];
            }
        }
    }
};
}

int main(int argc,char** argv) {
    need(argc==2||argc==3,"probe [mode] [rate]");
    const std::string_view mode=argv[1];
    const unsigned rate=argc==3 ? std::stoul(argv[2]) : trainingRate;
    need(rate>=192000 && rate<=768000 && rate%48000==0,"Diagnostic rate");
    std::cout<<std::setprecision(11);
    Lab lab(rate);
    if(mode=="port" || mode=="memory")lab.time(mode);
    else if(mode=="intervention")lab.interventions();
    else lab.spectral(mode);
}
