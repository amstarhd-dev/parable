#include "behavior.h"
#include "rat_measure.h"
#include "muff_stimulus.h"

#include <fstream>
#include <iomanip>
#include <iostream>
#include <string_view>

namespace {
using namespace parable::dsp;
using lab::require;
using Z=std::complex<double>;
using Samples=std::vector<float>;
constexpr unsigned fs=48000, latency=48;
constexpr double tau=6.2831853071795864769;
constexpr float gains[]{.03f,.54f,.96f}, colors[]{0.f,.5f,1.f};

#if defined(REC015_CORRECTION)
using Candidate=BehavioralMuff<true>;
#else
using Candidate=BehavioralMuff<false>;
#endif

double db(double x) {return 20*std::log10(std::max(x,1e-15));}
double sine(unsigned n,double hz,double amplitude) {return amplitude*std::sin(tau*hz*(n%fs)/fs);}
void prepare(Muff& m,MuffConfig p) {require(m.prepare(fs,p),"Original prepare");}
void prepare(Candidate& m,MuffConfig p) {require(m.prepare(p),"Behavioral prepare");}

Z bin(const Samples& x,unsigned begin,unsigned end,double f) {
    Z y=0,phase=std::polar(1.,-tau*f*(begin%fs)/fs);
    const auto step=std::polar(1.,-tau*f/fs);
    for(unsigned n=begin;n<end;++n){y+=double(x[n])*phase;phase*=step;}
    return y*(2./(end-begin));
}

double rms(const Samples& wave,unsigned begin,unsigned end) {
    double v=0;
    for(unsigned n=begin;n<end;++n)v+=double(wave[n])*wave[n];
    return std::sqrt(v/(end-begin));
}

template<class Signal>
std::array<Samples,2> render(MuffConfig p,unsigned count,const Signal& signal) {
    Muff r;
    Candidate c;
    prepare(r,p);prepare(c,p);
    std::array<Samples,2> out{Samples(count),Samples(count)};
    for(unsigned n=0;n<count;++n) {
        const float x=signal(n);
        const float a=r.process(x),b=c.process(x);
        require(std::isfinite(a)&&std::isfinite(b)&&std::abs(a)<=1&&std::abs(b)<=1,"Finite holdout");
        out[0][n]=a;out[1][n]=b;
    }
    const auto guard=c.counts();
    require(!r.failures()&&!r.outputClamps()&&!guard.resets&&!guard.clamps,"Model fault during normal input");
    return out;
}

struct Noise { double rms,peak; unsigned bin; };
Noise noise(const Samples& wave,unsigned harmonic) {
    constexpr unsigned size=8192;
    std::vector<Z> v(wave.end()-size,wave.end());
    ratlab::fft(v);
    double s=0,peak=0; unsigned bin=0;
    for(unsigned k=1;k<=size/2;++k)if(k%harmonic) {
        const double w=k==size/2?1:2;
        s+=w*std::norm(v[k]);
        const double p=w*std::abs(v[k]);
        if(p>peak){peak=p;bin=k;}
    }
    return {db(std::sqrt(s)/size),db(peak/size),bin};
}

void alias(unsigned part) {
    constexpr unsigned size=8192, count=9*size;
    std::cout<<"sustain,tone,volume,volts,hz,ref_alias_dBFS,candidate_alias_dBFS,absolute_ceiling_dBFS,"
               "relative_ceiling_dBFS,candidate_peak_bin_dBFS,candidate_peak_hz,ref_absolute,absolute,relative,new_absolute_miss,H1_dB,H1_deg,H1_pass\n";
    for(float tone:colors)for(double a:{.025,.2,.4})for(unsigned k:{53u,127u,379u,741u,1245u,2053u,3931u}) {
        const auto out=render({false,gains[part],tone,.61f},count,[&](unsigned n) {
            return float(a*std::sin(tau*k*(n%size)/size));
        });
        const double hz=double(k)*fs/size;
        const auto r=noise(out[0],k),c=noise(out[1],k);
        const auto h1=bin(out[0],count-size,count,hz),c1=bin(out[1],count-size,count,hz);
        const double hit=db(std::abs(h1)),amp=db(std::abs(c1))-hit;
        const double angle=std::arg(c1*std::conj(h1))*360/tau;
        const double lim=hz<=4400 ? -60 : -45, rel=std::max(r.rms,-75.)+6;
        std::cout<<gains[part]<<','<<tone<<",0.61,"<<a<<','<<hz<<','<<r.rms<<','<<c.rms<<','<<lim<<','<<rel
                 <<','<<c.peak<<','<<double(c.bin)*fs/size<<','<<(r.rms<=lim)<<','<<(c.rms<=lim)<<','<<(c.rms<=rel)
                 <<','<<(r.rms<=lim && c.rms>lim)<<','<<amp<<','<<angle<<','<<(hit< -70 || (std::abs(amp)<=2&&std::abs(angle)<=20))<<'\n';
    }
}

void tone(MuffConfig p,double a,double f,bool two) {
    constexpr unsigned window=4800,count=4*window;
    const auto out=render(p,count,[&](unsigned n){
        return float(two?sine(n,f,a*.5)+sine(n,f+400,a*.5):sine(n,f,a));
    });
    const auto measurement=[&](double hz){return std::array{bin(out[0],count-window,count,hz),
                                                          bin(out[1],count-window,count,hz)};};
    const auto fundamental=measurement(f);
    const double level=db(std::abs(fundamental[0])),cl=db(std::abs(fundamental[1]));
    const double delta=cl-level,angle=std::arg(fundamental[1]*std::conj(fundamental[0]))*360/tau;
    double strong=0,largestHz=0,strongPhase=0;
    const auto harmonic=[&](double hz){
        if(hz>=fs/2)return;
        const auto b=measurement(hz);
        const double r=db(std::abs(b[0])),c=db(std::abs(b[1]));
        if((r>=-75 && r>=level-40)||(c>=-75&&c>=cl-40)) {
            if(std::abs(r-c)>strong){strong=std::abs(r-c);largestHz=hz;}
            strongPhase=std::max(strongPhase,std::abs(std::arg(b[1]*std::conj(b[0]))*360/tau));
        }
    };
    if(two)for(double h:{300.,1100.,1500.,1800.,1900.,2500.,2900.})harmonic(h);
    else for(unsigned j=2;j<=9;++j)harmonic(f*j);
    std::cout<<(two?"im":"tone")<<','<<p.sustain<<','<<p.tone<<','<<p.volume<<','<<a<<','<<f<<','<<level<<','<<delta
             <<','<<angle<<','<<strong<<','<<largestHz<<','<<strongPhase<<','
             <<(level< -70 || (std::abs(delta)<=2&&std::abs(angle)<=20))<<','<<(strong<=6)<<'\n';
}

void tones(unsigned part) {
    std::cout<<"kind,sustain,tone,volume,volts,hz,ref_H1_dBFS,H1_dB,H1_deg,"
               "strong_delta_dB,worst_strong_Hz,strong_max_deg,H1_pass,strong_pass\n";
    for(float t:colors) {
        for(double a:{.0007,.018,.34})for(double hz:{200.,1000.,7300.})
            tone({false,gains[part],t,.61f},a,hz,false);
        for(double a:{.0035,.071,.29}) tone({false,gains[part],t,.61f},a,700,true);
    }
    constexpr MuffConfig interior[]={{false,.07f,.21f,.31f},{false,.63f,.69f,.84f},{false,.87f,.34f,.52f}};
    for(double a:{.00028,.0097,.27})for(double hz:{233.,997.,7777.})tone(interior[part],a,hz,false);
}

void windows(unsigned part) {
    std::cout<<"sustain,tone,volume,conditioned,start_frame,end_frame,reference_dBFS,model_dBFS,bypass_dBFS,delta_dB,pass\n";
    constexpr unsigned frames=fs*5/4;
    for(float t:colors) for(bool conditioned:{false,true}) {
        const auto source=[&](unsigned n) {
            if(n<4800)return float(conditioned?sine(n,331,.59):0);
            if(n>=6251&&n<31000) {
                const unsigned m=n-6251;
                return float((1-std::exp(-double(m)/69))*(sine(m,397,.083)+sine(m,2291,.019))*std::exp(-double(m)/6200));
            }
            if(n>=35741&&n<36512)return .18f;
            if(n>=42500&&n<43992)return float(sine(n-42500,12377,.52));
            return 0.f;
        };
        const auto output=render({false,gains[part],t,.61f},frames,source);
        constexpr std::pair<unsigned,unsigned> intervals[]={{4800,6200},{6251,6500},{6500,7900},
            {8010,12800},{19000,30000},{31600,34200},{35741,36700},{36800,40500},
            {42500,44200},{46500,58000}};
        for(const auto& w:intervals) {
            const double r=db(rms(output[0],w.first+latency,w.second+latency));
            const double c=db(rms(output[1],w.first+latency,w.second+latency));
            double dry=0;
            for(unsigned k=w.first;k<w.second;++k)dry+=double(source(k))*source(k);
            std::cout<<gains[part]<<','<<t<<",0.61,"<<conditioned<<','<<w.first<<','<<w.second<<','<<r<<','<<c
                     <<','<<db(std::sqrt(dry/(w.second-w.first)))<<','<<c-r<<','<<(r< -80||std::abs(c-r)<=2)<<'\n';
        }
    }
}

void guards() {
    std::cout<<"sustain,tone,volume,overload,invalid,quiet_peak,normal_clamps,resets,pass\n";
    for(float d:{0.f,.065f,.48f,.86f,1.f})for(float t:{0.f,.31f,1.f})for(float v:{0.f,.59f,1.f}) {
        Candidate m,b;
        const MuffConfig p{false,d,t,v};
        require(m.prepare(p)&&b.prepare(p),"Prepare guard");
        require(!m.prepare({true,d,t,v})&&!m.prepare({false,NAN,t,v})
                &&!m.prepare({false,d,-.1f,v})&&!m.prepare({false,d,t,1.1f}),"Control rejection");
        double quiet=0;
        for(unsigned i=0;i<16384;++i) {
            const float x=i<1024?float(sine(i,119,.00001)):(i<6000?float(sine(i,19277,.62)):
                                                           i<12000?float(sine(i,277,.24)):0);
            const float y=m.process(x);
            require(std::isfinite(y)&&std::abs(y)<=1&&y==b.process(x)&&(v!=0||y==0),"Guard output");
            if(i<1024)quiet=std::max(quiet,std::abs(double(y)));
        }
        const auto ok=m.counts();
        require(!ok.resets&&!ok.clamps,"Unexpected normal containment");
        for(unsigned i=0;i<960;++i) {
            float x=i%3==0?NAN:(i%3==1?3.f:-4.f);
            require(std::isfinite(m.process(x)),"Hostile finite");
        }
        const auto c=m.counts();
        require(c.invalid==320&&c.overload==640&&!c.resets,"Hostile containment");
        m.stop();
        require(m.process(1)==0,"Stopped silence");
        m.reset();b.reset();
        for(unsigned i=0;i<512;++i)require(m.process(0)==0&&b.process(0)==0,"Reset/DC");
        std::cout<<d<<','<<t<<','<<v<<','<<c.overload<<','<<c.invalid<<','<<quiet<<','<<ok.clamps<<','<<c.resets<<",1\n";
    }
}

void spice(std::string path) {
    std::ifstream f(path);
    require(bool(f),"Missing independent fixture");
    std::string line;
    std::getline(f,line);
    std::cout<<"conditioned,frames,reference_RMS_V,candidate_RMS_V,reference_vs_spice_rms_V,candidate_vs_spice_rms_V,"
               "reference_vs_spice_peak_V,candidate_vs_spice_peak_V,candidate_vs_reference_rms_V\n";
    for(bool attack:{false,true}) {
        constexpr unsigned frames=fs*67/100;
        const auto a=render({false,.75f,.5f,.5f},frames,[&](unsigned i){return mufflab::history(double(i)/fs,attack);});
        std::ifstream in(path);
        std::getline(in,line);
        double er=0,ec=0,r=0,c=0,pr=0,pc=0,rc=0;
        unsigned count=0;
        while(std::getline(in,line)) {
            std::vector<double> x;
            std::stringstream words(line);
            std::string field;
            while(std::getline(words,field,','))x.push_back(std::stod(field));
            if(x.size()<28||x[0]!=0||bool(x[1])!=attack)continue;
            const auto n=unsigned(std::llround(x[3]*fs))+latency;
            if(n>=frames)continue;
            const double oracle=9*a[0][n],candidate=9*a[1][n],independent=x[24];
            const double u=oracle-independent,v=candidate-independent;
            er+=u*u;ec+=v*v;r+=oracle*oracle;c+=candidate*candidate;rc+=(oracle-candidate)*(oracle-candidate);
            pr=std::max(pr,std::abs(u));pc=std::max(pc,std::abs(v));++count;
        }
        require(count>100,"Missing independent points");
        std::cout<<attack<<','<<count<<','<<std::sqrt(r/count)<<','<<std::sqrt(c/count)<<','<<std::sqrt(er/count)
                 <<','<<std::sqrt(ec/count)<<','<<pr<<','<<pc<<','<<std::sqrt(rc/count)<<'\n';
    }
}
}

int main(int argc,char** argv) {
    require(argc==3,"validate alias|tones|windows|guards PART or spice TRANSIENT_CSV");
    const std::string_view mode=argv[1];
    std::cout<<std::setprecision(10);
    if(mode=="spice"){spice(argv[2]);return 0;}
    const unsigned part=unsigned(std::stoul(argv[2]));
    require(part<3,"Partition");
    if(mode=="alias")alias(part);
    else if(mode=="tones")tones(part);
    else if(mode=="windows")windows(part);
    else if(mode=="guards")guards();
    else require(false,"Unknown validation mode");
}
