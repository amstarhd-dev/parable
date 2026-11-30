#include "rate.h"
#include "recovered.h"
#include "rat_measure.h"
#include "soundforge/analysis.h"

#include <iomanip>
#include <limits>
#include <string_view>

namespace {
using namespace parable::dsp;
using Complex=std::complex<double>;
constexpr unsigned sampleRate=48000;
constexpr double tau=6.2831853071795864769;

double db(double x) {return 20*std::log10(std::max(x,1e-15));}
float sine(unsigned n,double hz,double a) {return float(a*std::sin(tau*hz*(n%sampleRate)/sampleRate));}
double rms(const std::vector<float>& a,unsigned start,unsigned end) {
    double v=0;
    for(unsigned n=start;n<end;++n) v+=double(a[n])*a[n];
    return std::sqrt(v/(end-start));
}
Complex bin(const std::vector<float>& values,unsigned n,double hz) {
    Complex sum=0;
    const auto step=std::polar(1.,-tau*hz/sampleRate);
    auto rotation=std::polar(1.,-tau*hz*((values.size()-n)%sampleRate)/sampleRate);
    for(unsigned i=unsigned(values.size())-n;i<values.size();++i) {
        sum+=double(values[i])*rotation;
        rotation*=step;
    }
    return sum*(2./n);
}
void prepare(Rat& m,RatControls p) {lab::require(m.configure(sampleRate,p),"Original configure");}
void prepare(RecoveredRat& m,RatControls p) {lab::require(m.configure(sampleRate,p),"PR110 configure");}
template<unsigned F,bool L> void prepare(RateRat<F,L>& m,RatControls p) {lab::require(m.configure(p),"Rate configure");}

struct WavePair {std::vector<float> frozen,original,two;};
template<class Input>
std::vector<float> stimulus(unsigned count,const Input& input) {
    std::vector<float> x(count);
    for (unsigned i=0;i<count;++i) x[i]=input(i);
    return x;
}

WavePair render(RatControls p,const std::vector<float>& x) {
    Rat main; RecoveredRat r; Candidate c;
    prepare(main,p);prepare(r,p);prepare(c,p);
    WavePair w;
    for(float v:x) {
        w.original.push_back(main.process(v));
        w.frozen.push_back(r.processTuned(v));
        w.two.push_back(c.process(v));
    }
    const auto m=c.counts();
    unsigned contained=0;
    for(float v:x) contained+=!std::isfinite(v)||std::abs(v)>4;
    lab::require(!m.resets && !m.clamps && m.containment==contained && m.peakOpamp<=4 &&
                 m.maxStep*(Candidate::factor*48000)<=300000.0001,"2x guardrail");
    return w;
}

void toneCase(RatControls p,double hz,double a,bool intermod) {
    constexpr unsigned window=4800;
    const auto x=stimulus(4*window,[&](unsigned n) {
        return intermod ? sine(n,hz,a*.5)+sine(n,hz+400,a*.5) : sine(n,hz,a);
    });
    auto w=render(p,x);
    // Deterministically align by known transport only. FFT tests compensate
    // by the equivalent phase rotation on the complete coherent window.
    constexpr unsigned extra=Candidate::latency-48;
    if constexpr(extra) {
        w.two.erase(w.two.begin(),w.two.begin()+extra);
        w.original.resize(w.two.size());
        w.frozen.resize(w.two.size());
        // Use the same stimulus window start for both comparisons.
    }
    for (bool original:{false,true}) {
        const auto& ref=original ? w.original : w.frozen;
        const auto ar=bin(ref,window,hz), cr=bin(w.two,window,hz);
        const auto level=db(std::abs(ar));
        const auto amplitude=db(std::abs(cr))-level;
        const double phase=std::arg(cr*std::conj(ar))*180./ratlab::pi;
        const bool meaningful=level>=-70;
        double maxStrong=0;
        double worstBin=0;
        const auto compare=[&](double f) {
            if (f>=24000) return;
            const double rb=db(std::abs(bin(ref,window,f))), cb=db(std::abs(bin(w.two,window,f)));
            if ((rb>=-75 && rb>=level-40) ||
                (cb>=-75 && cb>=db(std::abs(cr))-40)) {
                if(std::abs(cb-rb)>maxStrong) {maxStrong=std::abs(cb-rb);worstBin=f;}
            }
        };
        if(intermod) {
            for (double f : {hz+400,2*hz+400,hz-400,hz+800,3*hz+800,3*hz+400}) compare(f);
        } else for(unsigned n=2;n<=9;++n) compare(n*hz);
        std::cout<<(intermod?"im":"tone")<<','<<(original?"main":"PR110")<<','<<p.distortion
                 <<','<<p.filter<<','<<a<<','<<hz<<','<<level<<','<<amplitude<<','<<phase<<','
                 <<maxStrong<<','<<worstBin<<','<<( !meaningful || (std::abs(amplitude)<=2 && std::abs(phase)<=20))
                 <<','<<(maxStrong<=6)<<'\n';
    }
}

void transients(const std::vector<float>& take) {
    std::cout<<"case,reference,distortion,filter,start_frame,end_frame,reference_dBFS,candidate_dBFS,delta_dB,pass\n";
    for(float g:{.02f,.35f,.9f}) for(float f:{0.f,.5f,1.f}) {
        const RatControls p{g,f,.7f};
        const auto a=stimulus(33600,[](unsigned n) {
            if(n<2400 || n>=15000) return 0.f;
            const auto t=n-2400;
            return sine(t,385,.4*std::exp(-double(t)/2600.))+
                   sine(t,3150,.12*std::exp(-double(t)/750.));
        });
        for (bool isTake:{false,true}) {
            const auto& x=isTake ? take : a;
            WavePair w;
            constexpr unsigned extra=Candidate::latency-48;
            if constexpr(extra) {
                auto padded=x;
                padded.resize(padded.size()+extra,0.f);
                w=render(p,padded);
                w.two.erase(w.two.begin(),w.two.begin()+extra);
            } else w=render(p,x);
            for (bool original:{false,true}) {
                const auto& ref=original ? w.original : w.frozen;
                for(const auto& [start,end] : (isTake ? std::array{std::pair{0u,unsigned(x.size())},
                           std::pair{0u,288000u},std::pair{288000u,576000u},std::pair{576000u,864000u}} :
                           std::array{std::pair{2448u,2928u},std::pair{2928u,4848u},
                                      std::pair{4848u,14848u},std::pair{15048u,33600u}})) {
                    const double r=db(rms(ref,start,end)), b=db(rms(w.two,start,end));
                    std::cout<<(isTake?"take03":"attack")<<','<<(original?"main":"PR110")<<','<<g<<','<<f
                             <<','<<start<<','<<end<<','<<r<<','<<b<<','<<b-r<<','
                             <<(r< -80 || std::abs(b-r)<=2)<<'\n';
                }
            }
        }
    }
}

void guards() {
    std::cout<<"distortion,filter,volume,path,factor,rail_percent,slew_percent,rail_events,slew_events,longest_rail_us,longest_slew_us,peak_opamp_V,max_slew_V_per_s,resets,contained\n";
    for(float g:{0.f,.19f,.63f,1.f}) for(float f:{.17f,.81f}) for(float l:{0.f,.33f,1.f}) {
        const RatControls p{g,f,l};
        Candidate a; RateRat<4> b;
        prepare(a,p); prepare(b,p);
        const auto x=stimulus(14400,[](unsigned n) {
            if(n==555) return std::numeric_limits<float>::infinity();
            if(n==1111) return std::numeric_limits<float>::quiet_NaN();
            if(n>=12000) return n%2?-11.f:11.f;
            if(n>=10000) return 0.f;
            return sine(n,19300,1.9);
        });
        const auto measure=[&](auto& model,unsigned factor,const char* path) {
            for(float v:x) {
                const auto y=model.process(v);
                lab::require(std::isfinite(y) && std::abs(y)<=1,"Guard stream");
            }
            const auto m=model.counts();
            const auto fs=sampleRate*factor;
            lab::require(m.resets==0 && m.clamps==0 && m.containment==2402 &&
                         m.peakOpamp<=4 && m.maxStep*fs<=300000.0001,"Guard thresholds");
            std::cout<<g<<','<<f<<','<<l<<','<<path<<','<<factor<<','<<100.*m.rails/m.ticks<<','
                     <<100.*m.slew/m.ticks<<','<<m.railEvents<<','<<m.slewEvents<<','
                     <<1e6*m.longestRail/fs<<','<<1e6*m.longestSlew/fs<<','<<m.peakOpamp<<','
                     <<m.maxStep*fs<<','<<m.resets<<','<<m.containment<<'\n';
            model.reset();
            for(int n=0;n<256;++n) lab::require(model.process(0)==0,"Reset did not silence");
        };
        measure(a,Candidate::factor,"candidate");measure(b,4,"diagnostic_4x");
    }
}

void impulse() {
    RateRat<2> a;RateRat<4>b;prepare(a,{});prepare(b,{});
    const auto response=[](const auto& taps,unsigned fs,double hz) {
        Complex h=0;
        for(unsigned k=0;k<taps.size();++k)
            h+=double(taps[k])*std::polar(1.,-tau*hz*k/fs);
        return h*h;
    };
    std::cout<<"hz,cascade_2x_dB,cascade_4x_dB,delta_dB,dephased_2x_deg,dephased_4x_deg\n";
    for(double f:{0.,1000.,5000.,10000.,16000.,18000.,19200.,20000.,22000.,23900.,30000.,40000.}) {
        const auto ar=response(a.coefficients(),96000,f),br=response(b.coefficients(),192000,f);
        const auto compensator=std::polar(1.,tau*f*48/48000);
        std::cout<<f<<','<<db(std::abs(ar))<<','<<db(std::abs(br))<<','
                 <<db(std::abs(ar))-db(std::abs(br))<<','
                 <<std::arg(ar*compensator)*180/ratlab::pi<<','
                 <<std::arg(br*compensator)*180/ratlab::pi<<'\n';
    }
    RateRat<4> d;RecoveredRat ref; prepare(d,{.35f,.5f,.7f});prepare(ref,{.35f,.5f,.7f});
    double peak=0,refRms=0,e=0;
    for(unsigned n=0;n<48000;++n) {
        const auto x=sine(n,1300,.2)+sine(n,3700,.15);
        const double a=ref.processTuned(x),b=d.process(x),delta=a-b;
        peak=std::max(peak,std::abs(delta));refRms+=a*a;e+=delta*delta;
    }
    std::cerr<<"generalized_4x_check peak="<<peak<<" relative_db="<<db(std::sqrt(e/refRms))<<'\n';
    lab::require(peak<1e-5 && db(std::sqrt(e/refRms))<=-80,"Research 4x failed reference null");
}
}

int main(int argc,char** argv) {
    lab::require(argc==3,"screen tones|transients|guards|fir TAKE03");
    const std::string_view mode=argv[1];
    std::cout<<std::setprecision(10);
    if(mode=="tones") {
        std::cout<<"case,reference,distortion,filter,volts,hz,reference_H1_dBFS,delta_H1_dB,phase_delta_deg,max_strong_delta_dB,worst_bin_hz,H1_pass,strong_pass\n";
        for(float g:{.02f,.35f,.9f}) for(float f:{0.f,.5f,1.f})
            for(double a:{.01,.15,.4}) for(double hz:{200.,1000.,7300.}) toneCase({g,f,.7f},hz,a,false);
        for(float g:{.02f,.35f,.9f}) for(float f:{0.f,.5f,1.f})
            for(double a:{.025,.2,.4}) toneCase({g,f,.7f},700,a,true);
    } else if(mode=="transients") {
        const auto di=lab::read(argv[2]);
        lab::require(di.rate==48000 && di.samples.size()==960000,"Wrong DI");
        const double scale=.2/soundforge::stats(di.samples).peak;
        const auto take=stimulus(unsigned(di.samples.size()),[&](unsigned n){return float(di.samples[n]*scale);});
        transients(take);
    } else if(mode=="guards") guards();
    else if(mode=="fir") impulse();
    else lab::require(false,"Unknown screen");
}
