#include "klon_graybox.h"
#include "analysis.h"
#include "lab_wav.h"
#include <cmath>
#include <cstring>
#include <iomanip>
#include <iostream>
#include <limits>

namespace {
using soundforge::KlonGraybox;
using soundforge::KlonStructure;
constexpr int rate = 48000;
constexpr double tau = 6.2831853071795864769;
double cosine(int hz, int n) { return std::cos(tau * (hz * (n % rate) % rate) / rate); }
struct Totals {
    unsigned long samples = 0, railFrames = 0, railA = 0, railB = 0, safetyMisses = 0;
    unsigned conditions = 0, failed = 0, worstFrame = 0;
    double maxAbs = 0, maxRatio = 0;
    float worstGain = 0, worstTreble = 0, worstLevel = 0;
};

template<class Input>
void compare(float gain, float treble, float level, int frames, Input x, Totals& t) {
    KlonGraybox base, orderedTrace, compact, profile;
    KlonStructure network;
    lab::require(base.prepare(gain,treble,level,2) && network.prepare(gain,treble,level), "Prepare");
    orderedTrace = compact = profile = base;
    soundforge::KlonProfile sections, orderedSections;
    double refEnergy=0, errorEnergy=0, peak=0;
    unsigned previousA=0, previousB=0;
    for (int n=0; n<frames; ++n) {
        const float input=float(x(n)), a=base.processFast(input), b=compact.processStructured(input,network);
        const float tracedBase=orderedTrace.processOrderedProfile(input,orderedSections);
        lab::require(std::memcmp(&a,&tracedBase,sizeof(a)) == 0, "Instrumented ordered output differs");
        const float traced=profile.processStructuredProfile(input,network,sections);
        lab::require(std::memcmp(&b,&traced,sizeof(b)) == 0, "Instrumented output differs");
        const auto railsA=base.railEngagements(), railsB=compact.railEngagements();
        t.railFrames += railsA-previousA != railsB-previousB;
        previousA=railsA; previousB=railsB;
        const double abs=std::abs(double(a)-b);
        if (abs>t.maxAbs) {
            t.maxAbs=abs; t.worstFrame=n;
            t.worstGain=gain; t.worstTreble=treble; t.worstLevel=level;
        }
        lab::require(std::isfinite(a) && std::isfinite(b), "Nonfinite output");
        peak=std::max(peak,abs); refEnergy+=double(a)*a; errorEnergy+=abs*abs;
    }
    t.samples+=frames; t.railA+=previousA; t.railB+=previousB; ++t.conditions;
    const bool safety=base.containment()!=compact.containment() ||
                      base.outputClamps()!=compact.outputClamps() ||
                      base.numericalResets()!=compact.numericalResets();
    const double ratio=refEnergy>=double(frames)*1e-14 ? std::sqrt(errorEnergy/refEnergy) : 0;
    t.maxRatio=std::max(t.maxRatio,ratio);
    t.safetyMisses+=safety;
    t.failed+=safety || peak>1e-5 || ratio>1e-4;
    if (safety || peak>1e-5 || ratio>1e-4)
        std::cerr << "FAIL " << gain << '/' << treble << '/' << level << ", frames " << frames
                  << ", input first " << x(0) << ", baseline RMS " << std::sqrt(refEnergy/frames)
                  << ", peak " << peak << ", relative RMS " << 20*std::log10(ratio) << '\n';
    // Reset and repeat the same compiled path, including the initialization boundary.
    base.reset(); compact.reset();
    lab::require(std::abs(base.processFast(float(x(0)))-compact.processStructured(float(x(0)),network))<=1e-5,
                 "Reset mismatch");
}

void print(const char* name,const Totals& t) {
    std::cout << name << ',' << t.conditions << ',' << t.samples << ',' << t.failed << ','
              << t.maxAbs << ',' << (t.maxRatio ? 20*std::log10(t.maxRatio) : -300) << ','
              << t.railFrames << ',' << t.railA << ',' << t.railB << ',' << t.safetyMisses << ','
              << t.worstGain << ',' << t.worstTreble << ',' << t.worstLevel << ',' << t.worstFrame << '\n';
}
}

int main(int argc,char** argv) {
    lab::require(argc==2,"Supply pinned Guitar-TECHS take03 WAV");
    const auto input=lab::read(argv[1]);
    lab::require(input.rate==rate && input.samples.size()==960000,"Wrong DI format");
    const double scale=.2/soundforge::stats(input.samples).peak;
    double condC=0,condO=0,cErr=0,rErr=0,minDen=1;
    int combinations=0;
    for(float g : {0.f,.02f,.23f,.5f,.78f,.95f,1.f})
        for(float t : {0.f,.14f,.5f,.79f,1.f})
            for(float l : {0.f,.31f,.5f,.88f,1.f}) {
                KlonGraybox a; KlonStructure b;
                lab::require(a.prepare(g,t,l,2) && b.prepare(g,t,l),"Basis prepare");
                const auto err=a.auditStructure(b);
                cErr=std::max(cErr,err[0]); rErr=std::max(rErr,err[1]);
                condC=std::max(condC,b.condCore); condO=std::max(condO,b.condOutput);
                minDen=std::min(minDen,b.minDenominator);
                ++combinations;
            }
    std::cerr<<std::setprecision(10)<<"Linear audit "<<combinations<<" combos, max basis "<<cErr
             <<", max relative Rport "<<rErr<<", condition inf core/output "<<condC<<"/"<<condO
             <<", minimum checked denominator "<<minDen<<'\n';
    if (cErr > 2e-4 || rErr > 1e-6) return 2;
    Totals tones, im, attacks, bench, guitar, stress, boundary, tails, intermediate;
    for(float g : {0.f,.5f,.95f}) {
        for(int f : {85,385,1235,4185,8575})
            for(double a : {.013,.11,.31})
                { unsigned failures=tones.failed; compare(g,.5,.5,19200,[=](int n) {return a*cosine(f,n);},tones); if(failures!=tones.failed) std::cerr<<"Tone "<<f<<" Hz "<<a<<" V\n"; }
        for(double a : {.005,.025,.2,.4})
            compare(g,.5,.5,19200,[=](int n) {return a*cosine(1000,n);},tones);
        for(float a : {.025f,.2f,.4f})
            compare(g,.5,.5,144000,[=](int n) {
                const float t=6.28318530718f*(n%480)/rate;
                return a*(.65f*std::sin(700*t)+.35f*std::sin(7300*t));
            },bench);
        compare(g,.5,.5,int(input.samples.size()),[&](int n) {return input.samples[n]*scale;},guitar);
        compare(g,.5,.5,960000,[](int n) {
            if (n<rate) return .4*cosine(385,n);
            if (n<rate*10) return 0.;
            return 1e-11*cosine(385,n);
        },tails);
    }
    for(double a : {.025,.2})
        compare(.5,.5,.5,19200,[=](int n) {return a*(cosine(700,n)+cosine(1100,n));},im);
    for(double hard : {0.,.4})
        compare(.5,.5,.5,14448,[=](int n) {
            if(n<4800) return 0.;
            n-=4800;
            const double t=double(n)/rate, local=t<.04?t:t-.06;
            const double a=t<.04?hard:t>=.06&&t<.10?.025:0.;
            return a*std::sin(tau*.25*std::clamp(local/.001,0.,1.))*
                   std::exp(-std::max(local,0.)/.015)*cosine(700,n);
        },attacks);
    for(float g : {0.f,.5f,1.f}) for(float t : {0.f,.5f,1.f}) for(float l : {0.f,.5f,1.f})
        compare(g,t,l,2500,[](int n) {
            if(n==2400)return std::numeric_limits<double>::infinity();
            if(n==2401)return std::numeric_limits<double>::quiet_NaN();
            if(n>=2402)return n%2?-2.2:2.2;
            return 2*cosine(7300,n);
        },stress);
    for(float g : {.23f,.78f,.965f})
        compare(g,.5,.5,480000,[](int n) {
            return (.025+.375*(.5-.5*cosine(1,n)))*cosine(385,n);
        },boundary);
    for(float g : {.12f,.27f,.61f,.93f}) for(float t : {.19f,.68f}) for(float l : {.28f,.76f})
        compare(g,t,l,24000,[](int n) {return .17*(cosine(199,n)+cosine(1201,n));},intermediate);
    std::cout << std::setprecision(10)
              << "stimulus,conditions,samples,failed,max_abs_normalized_error,worst_relative_rms_dB,"
                 "rail_count_diff_frames,base_rails,structured_rails,safety_counter_misses,"
                 "worst_gain,worst_treble,worst_level,worst_frame\n";
    print("tones",tones); print("im",im); print("attacks",attacks); print("nine_bench_cases",bench);
    print("take03",guitar); print("stress",stress); print("rail_boundary",boundary);
    print("quiet_tail",tails); print("intermediate",intermediate);
    return tones.failed || im.failed || attacks.failed || bench.failed || guitar.failed ||
           stress.failed || boundary.failed || tails.failed || intermediate.failed;
}
