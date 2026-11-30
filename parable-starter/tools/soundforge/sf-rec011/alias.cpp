#include "rate.h"
#include "recovered.h"
#include "rat_measure.h"

#include <iomanip>
#include <string_view>

namespace {
using namespace parable::dsp;
using Complex=std::complex<double>;
constexpr unsigned size=8192, rate=48000;
constexpr double tau=6.2831853071795864769;

double db(double v) {return 20*std::log10(std::max(v,1e-15));}
void prep(Rat& m,RatControls p) {lab::require(m.configure(rate,p),"Original prepare");}
void prep(RecoveredRat& m,RatControls p) {lab::require(m.configure(rate,p),"PR110 prepare");}
template<unsigned F,bool L> void prep(RateRat<F,L>& m,RatControls p) {lab::require(m.configure(p),"Rate prepare");}
float sample(Rat& r,float v,RateProbe) {return r.process(v);}
float sample(RecoveredRat& r,float v,RateProbe) {return r.processTuned(v);}
template<unsigned F,bool L> float sample(RateRat<F,L>& r,float v,RateProbe p) {return r.process(v,p);}

template<class Model>
std::vector<Complex> measure(RatControls p,unsigned bin,double a,RateProbe probe=RateProbe::jack) {
    Model model;
    prep(model,p);
    std::vector<Complex> data(size);
    constexpr unsigned warmup=8*size;
    for(unsigned n=0;n<warmup+size;++n) {
        const auto x=float(a*std::sin(tau*bin*(n%size)/size));
        const float y=sample(model,x,probe);
        lab::require(std::isfinite(y),"Nonfinite FFT signal");
        if(n>=warmup) data[n-warmup]=y;
    }
    ratlab::fft(data);
    return data;
}

struct Spectrum { double rms, maxPeak; unsigned maxBin; };
Spectrum nonharmonics(const std::vector<Complex>& a,unsigned tone) {
    double sum=0,peak=0;
    unsigned bin=0;
    for(unsigned i=1;i<size/2;++i) {
        if(i%tone==0) continue;
        sum+=std::norm(a[i]);
        if(std::abs(a[i])>peak) {peak=std::abs(a[i]);bin=i;}
    }
    double nyquist=0;
    if ((size/2)%tone!=0) {
        nyquist=std::norm(a[size/2]);
        if(std::abs(a[size/2])>2*peak) {peak=std::abs(a[size/2])/2;bin=size/2;}
    }
    return {std::sqrt(2*sum+nyquist)/size,peak*2/size,bin};
}

double rmsDifference(const std::vector<Complex>& a,const std::vector<Complex>& b) {
    double sum=std::norm(a[0]-b[0])+std::norm(a[size/2]-b[size/2]);
    for(unsigned i=1;i<size/2;++i) sum+=2*std::norm(a[i]-b[i]);
    return db(std::sqrt(sum)/size);
}

void grid() {
    std::cout<<"distortion,filter,volts,hz,reference_alias_dBFS,original_alias_dBFS,candidate_alias_dBFS,alias_limit_dBFS,"
               "candidate_peak_nonharmonic_hz,candidate_peak_nonharmonic_dBFS,"
               "delta_H1_dB,phase_delta_deg,alias_pass,H1_pass\n";
    for(float g:{.02f,.35f,.9f}) for(float f:{0.f,.5f,1.f})
        for(double a:{.025,.2,.4}) for(unsigned n:{53u,127u,379u,741u,1245u,2053u,3931u}) {
            const RatControls p{g,f,.7f};
            const auto x=measure<RecoveredRat>(p,n,a), y=measure<Candidate>(p,n,a);
            const auto ref=nonharmonics(x,n), cand=nonharmonics(y,n);
            const auto original=nonharmonics(measure<Rat>(p,n,a),n);
            const double fr=double(n)*rate/size;
            const double refDb=db(ref.rms), candDb=db(cand.rms);
            const double limit=std::min(fr<=4400 ? -60. : -45.,std::max(refDb,-75.)+6);
            const double h1=db(2*std::abs(x[n])/size), delta=db(2*std::abs(y[n])/size)-h1;
            const double phase=std::arg(y[n]*std::conj(x[n])*std::polar(1.,tau*n*(Candidate::latency-48)/size))*180/ratlab::pi;
            std::cout<<g<<','<<f<<','<<a<<','<<fr<<','<<refDb<<','<<db(original.rms)<<','<<candDb<<','<<limit<<','
                     <<double(cand.maxBin)*rate/size<<','<<db(cand.maxPeak)<<','
                     <<delta<<','<<phase<<','<<(candDb<=limit)<<','
                     <<(h1 < -70 || (std::abs(delta)<=2 && std::abs(phase)<=20))<<'\n';
        }
}

void highRate() {
    std::cout<<"distortion,volts,hz,candidate_alias_dBFS,alias_PR110_dBFS,alias_16x_dBFS,"
               "alias_32x_dBFS,alias_64x_dBFS,rms_16_to_32_dBFS,rms_32_to_64_dBFS,"
               "rms_4_to_64_dBFS,candidate_to_64_dBFS\n";
    for(float g:{.35f,.9f}) for(unsigned n:{127u,741u,1245u,2053u}) {
        const RatControls p{g,.5f,.7f};
        auto a=measure<Candidate>(p,n,.4);
        for(unsigned k=0;k<a.size();++k)
            a[k]*=std::polar(1.,tau*k*(Candidate::latency-48)/size);
        const auto b=measure<RecoveredRat>(p,n,.4);
        const auto q=measure<RateRat<16>>(p,n,.4), r=measure<RateRat<32>>(p,n,.4),
                   s=measure<RateRat<64>>(p,n,.4);
        const auto alias=[&](const auto& x){return db(nonharmonics(x,n).rms);};
        std::cout<<g<<",0.4,"<<double(n)*rate/size<<','<<alias(a)<<','<<alias(b)<<','
                 <<alias(q)<<','<<alias(r)<<','<<alias(s)<<','<<rmsDifference(q,r)<<','
                 <<rmsDifference(r,s)<<','<<rmsDifference(b,s)<<','<<rmsDifference(a,s)<<'\n';
    }
}

void nodes() {
    std::cout<<"distortion,volts,hz,probe,candidate_alias_dBFS,alias_4x_dBFS,candidate_worst_bin_hz,alias_4x_worst_bin_hz\n";
    for(float g:{.02f,.35f,.9f}) for(double a:{.025,.4}) for(unsigned n:{127u,741u,1245u,2053u}) {
        for(auto probe:{RateProbe::rail,RateProbe::diode,RateProbe::jack}) {
            const RatControls p{g,.5f,.7f};
            const auto x=nonharmonics(measure<Candidate>(p,n,a,probe),n);
            const auto y=nonharmonics(measure<RateRat<4>>(p,n,a,probe),n);
            const char* label=probe==RateProbe::rail ? "opamp" : probe==RateProbe::diode ? "clip" : "jack";
            std::cout<<g<<','<<a<<','<<double(n)*rate/size<<','<<label<<','
                     <<db(x.rms)<<','<<db(y.rms)<<','<<double(x.maxBin)*rate/size<<','
                     <<double(y.maxBin)*rate/size<<'\n';
        }
    }
}
}

int main(int argc,char** argv) {
    lab::require(argc==2,"alias grid|high|nodes");
    std::cout<<std::setprecision(10);
    const std::string_view mode=argv[1];
    if(mode=="grid") grid();
    else if(mode=="high") highRate();
    else if(mode=="nodes") nodes();
    else lab::require(false,"Unknown mode");
}
