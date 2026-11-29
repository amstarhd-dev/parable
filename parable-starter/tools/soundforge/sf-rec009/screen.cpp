#include "recovered.h"
#include "rat_measure.h"
#include "soundforge/analysis.h"

#include <iomanip>
#include <limits>
#include <string_view>

namespace {
using namespace parable::dsp;
using Complex = std::complex<double>;
constexpr int rate=48000;
constexpr double tau=6.2831853071795864769;
struct Settings {
    const char* label;
    RatControls controls;
    float hz=0, amplitude=0;
    float sampleRate=rate;
};
double dB(double ratio) { return 20*std::log10(std::max(ratio,1e-15)); }
float tone(unsigned n,double hz,double amplitude) {
    return float(amplitude*std::cos(tau*hz*(n % rate)/rate));
}
std::array<float,5> nodes(RatNodes n) { return {n.linearOpamp,n.opamp,n.clip,n.tone,n.jackVolts}; }
bool failed = false;

template<class Input>
void compare(const Settings& s, unsigned frames, Input input) {
    Rat ref;
    RecoveredRat cand, profile;
    lab::require(ref.configure(s.sampleRate,s.controls) && cand.configure(s.sampleRate,s.controls),
                 "Configure");
    profile=cand;
    RecoveryTiming timing;
    std::array<double,5> nodePeaks{}, nodeErrors{};
    double energy=0,error=0,peak=0,refPeak=0;
    Complex drive=0, fundamental=0, fundamentalCand=0, third=0, fifth=0;
    Complex second=0, imMinus=0, imPlus=0, aliasDelta=0;
    const double alias = std::abs(s.sampleRate*std::nearbyint(3*s.hz/s.sampleRate)-3*s.hz);
    unsigned invalid=0, refClamped=0, phaseRailDiff=0, phaseSlewDiff=0;
    float prevA=0,prevB=0;
    for(unsigned n=0;n<frames;++n) {
        const float x=input(n), y=ref.process(x), z=cand.process(x), q=profile.processProfile(x,timing);
        lab::require(std::isfinite(y) && std::isfinite(z) && y>=-1 && y<=1 && z>=-1 && z<=1,
                     "Nonfinite or out-of-range");
        lab::require(z==q,"Profiling changed arithmetic");
        invalid += !std::isfinite(x) || std::abs(x)>4;
        refClamped += std::abs(y)==1;
        const double delta=double(y)-z;
        energy+=double(y)*y; error+=delta*delta;
        peak=std::max(peak,std::abs(delta)); refPeak=std::max(refPeak,std::abs(double(y)));
        const auto a=nodes(ref.lastNodes()), b=nodes(cand.lastNodes());
        phaseRailDiff += (std::abs(a[0])>4)!=(std::abs(b[0])>4);
        if (n) phaseSlewDiff += (std::abs(a[1]-prevA)>0.001f)!=(std::abs(b[1]-prevB)>0.001f);
        prevA=a[1]; prevB=b[1];
        for(unsigned j=0;j<a.size();++j) {
            lab::require(std::isfinite(a[j]) && std::isfinite(b[j]),"Internal node nonfinite");
            nodePeaks[j]=std::max(nodePeaks[j],std::abs(double(a[j])));
            nodeErrors[j]=std::max(nodeErrors[j],std::abs(double(a[j])-b[j]));
        }
        if(s.hz && n>=frames-4800) {
            const double t=tau*(n%rate)/rate;
            const auto ph=std::polar(1.,-s.hz*t);
            fundamental+=double(y)*ph; fundamentalCand+=double(z)*ph;
            drive+=double(x)*ph;
            if (2*s.hz<rate/2) second+=double(y)*std::polar(1.,-2*s.hz*t);
            if (3*s.hz<rate/2) third+=double(y)*std::polar(1.,-3*s.hz*t);
            if (5*s.hz<rate/2) fifth+=double(y)*std::polar(1.,-5*s.hz*t);
            aliasDelta+=delta*std::polar(1.,-alias*t);
            if (std::string_view(s.label)=="two_tone") {
                imMinus+=double(y)*std::polar(1.,-300*t);
                imPlus+=double(y)*std::polar(1.,-1500*t);
            }
        }
    }
    const auto c=cand.counters();
    const double rms=std::sqrt(energy/frames);
    const double ratio=energy ? dB(std::sqrt(error/energy)) : -300;
    const double scale=std::abs(fundamental);
    const double spectralError=scale>1e-7 ?
        dB(std::max(std::abs(fundamental-fundamentalCand),std::abs(aliasDelta))/scale) : -300;
    bool pass=peak<=1e-5 && (rms<1e-7 || ratio<=-80) && spectralError<=-80 &&
              c.containment==invalid && c.resets==0 && c.clamps==refClamped;
    for (unsigned j=0;j<5;++j) pass &= nodeErrors[j]<=1e-5;
    ref.reset(); cand.reset();
    for (unsigned n=0;n<64;++n) pass &= std::abs(ref.process(input(n))-cand.process(input(n)))<=1e-5f;
    failed |= !pass;
    const auto norm=[&](Complex x){return scale ? dB(std::abs(x)/scale) : -300.;};
    std::cout<<s.label<<','<<s.controls.distortion<<','<<s.controls.filter<<','<<s.controls.volume
             <<','<<s.sampleRate<<','<<s.hz<<','<<s.amplitude<<','<<frames<<','<<pass
             <<','<<rms<<','<<refPeak<<','<<peak<<','<<ratio<<','<<spectralError
             <<','<<(std::abs(drive)?dB(scale/std::abs(drive)):-300.)
             <<','<<(std::abs(drive)?std::arg(fundamental/drive)*180/ratlab::pi:0.)
             <<','<<norm(second)<<','<<norm(third)<<','<<norm(fifth)<<','<<norm(imMinus)<<','<<norm(imPlus)
             <<','<<c.resets<<','<<c.clamps<<','<<c.containment<<','<<c.rails<<','<<c.slew
             <<','<<phaseRailDiff<<','<<phaseSlewDiff;
    for(auto x:nodePeaks) std::cout<<','<<x;
    for(auto x:nodeErrors) std::cout<<','<<x;
    std::cout<<'\n';
}

void aliasProbe(float g,int bin) {
    Rat r;
    RecoveredRat c;
    lab::require(r.configure(rate,{g,.5f,.7f}) && c.configure(rate,{g,.5f,.7f}),"Alias prepare");
    constexpr unsigned size=ratlab::fftSize;
    std::vector<Complex> ref(size), cand(size);
    for (unsigned i=0;i<5*size;++i) {
        const float x=float(.4*std::sin(tau*bin*(i%size)/size));
        const float a=r.process(x),b=c.process(x);
        if(i>=4*size) { ref[i-4*size]=a; cand[i-4*size]=b; }
    }
    ratlab::fft(ref); ratlab::fft(cand);
    double residual=0, outBandRef=0, outBandCand=0;
    for(unsigned i=1;i<size/2;++i) {
        if (i%bin!=0) {outBandRef+=std::norm(ref[i]);outBandCand+=std::norm(cand[i]);}
        residual=std::max(residual,std::abs(ref[i]-cand[i]));
    }
    const double delta=dB(residual/std::abs(ref[bin]));
    failed |= delta > -80;
    std::cerr<<g<<','<<double(bin)*rate/size<<','<<dB(std::sqrt(outBandRef)/std::abs(ref[bin]))
             <<','<<dB(std::sqrt(outBandCand)/std::abs(cand[bin]))<<','<<delta<<'\n';
}
}

int main(int argc,char** argv) {
    lab::require(argc==2,"Supply pinned take03");
    const auto di=lab::read(argv[1]);
    lab::require(di.rate==rate && di.samples.size()==960000,"Wrong take03");
    const double scale=.2/soundforge::stats(di.samples).peak;
    std::cout<<std::setprecision(10)
        <<"case,distortion,filter,volume,rate,hz,volts,frames,pass,reference_rms,reference_peak,peak_error,relative_rms_db,"
          "spectral_delta_dbc,H1_ratio_db,H1_phase_deg,H2_dbc,H3_dbc,H5_dbc,IM300_dbc,IM1500_dbc,"
          "resets,clamps,contained,rail_ticks,slew_ticks,final_phase_rail_diff,final_phase_step_activity_diff,"
          "linear_peak_V,opamp_peak_V,clip_peak_V,tone_peak_V,jack_peak_V,"
          "linear_error_V,opamp_error_V,clip_error_V,tone_error_V,jack_error_V\n";
    std::cerr<<"distortion,hz,reference_nonharmonic_dbc,candidate_nonharmonic_dbc,max_complex_delta_dbc\n";
    for(float g:{.02f,.35f,.9f}) {
        for(float f:{0.f,.5f,1.f}) for(float a:{.01f,.15f,.4f}) for(int hz:{200,1000,7300})
            compare({"grid",{g,f,.7f},float(hz),a},12000,[=](unsigned n){return tone(n,hz,a);});
        compare({"take03",{g,.5f,.7f},0,.2f},unsigned(di.samples.size()),
                [&](unsigned n){return float(di.samples[n]*scale);});
        compare({"two_tone",{g,.5f,.7f},700,.15f},14400,
                [](unsigned n){return tone(n,700,.075)+tone(n,1100,.075);});
        compare({"attack",{g,.5f,.7f}},19200,[](unsigned n){
            if(n<4800 || n>10000) return 0.f;
            return tone(n,385,.4*std::exp(-double(n-4800)/950));
        });
        compare({"long_quiet",{g,.5f,.7f}},480000,[](unsigned n) {
            return n<9600 ? tone(n,200,.2) : n<240000 ? 0.f : tone(n,385,1e-11);
        });
        for(int bin:{1245,3931}) aliasProbe(g,bin);
    }
    for(float g:{0.f,.19f,.63f,1.f}) for(float f:{.17f,.81f})
        for(float l:{0.f,.33f,1.f})
            compare({"hostile",{g,f,l}},14400,[](unsigned n) {
                if(n==555) return std::numeric_limits<float>::infinity();
                if(n==1111) return std::numeric_limits<float>::quiet_NaN();
                if(n>=12000) return n%2?-11.f:11.f;
                return tone(n,19300,1.9);
            });
    for(float fs:{32000.f,44100.f,96000.f})
        compare({"rates",{.9f,.12f,.7f},0,.4f,fs},28800,[](unsigned n){return tone(n,700,.4);});
    return failed ? 1 : 0;
}
