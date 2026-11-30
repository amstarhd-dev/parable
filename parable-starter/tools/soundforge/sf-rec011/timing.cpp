#include "rate.h"
#include "recovered.h"
#include "lab_wav.h"
#include "soundforge/analysis.h"

#include <chrono>
#include <iomanip>
#include <iostream>

using namespace parable::dsp;
float tick(RecoveredRat& x,float v) {return x.processTuned(v);}
float tick(Candidate& x,float v) {return x.process(v);}

template<class Model>
double elapsed(Model& m,const std::vector<float>& x) {
    using Clock=std::chrono::steady_clock;
    m.reset();
    volatile float sink=0;
    const auto start=Clock::now();
    for(float v:x) sink=sink+tick(m,v);
    return std::chrono::duration<double,std::nano>(Clock::now()-start).count()/x.size();
}

int main(int argc,char** argv) {
    lab::require(argc==2,"Pin take03");
    auto x=lab::read(argv[1]);
    lab::require(x.rate==48000 && x.samples.size()==960000,"Wrong DI");
    const double scale=.2/soundforge::stats(x.samples).peak;
    x.samples.resize(288000);
    for(auto& v:x.samples) v=float(v*scale);
    std::cout<<std::setprecision(10)<<"distortion,PR110_ns_per_frame,candidate_ns_per_frame,ratio,experiment_bytes\n";
    for(float g:{.02f,.35f,.9f}) {
        const RatControls p{g,.5f,.7f};
        RecoveredRat a; Candidate b;
        lab::require(a.configure(48000,p) && b.configure(p),"Prepare");
        std::array<double,7> m{},n{};
        for(unsigned k=0;k<m.size();++k) {
            if(k%2) {n[k]=elapsed(b,x.samples);m[k]=elapsed(a,x.samples);}
            else {m[k]=elapsed(a,x.samples);n[k]=elapsed(b,x.samples);}
        }
        std::sort(m.begin(),m.end());std::sort(n.begin(),n.end());
        std::cout<<g<<','<<m[3]<<','<<n[3]<<','<<m[3]/n[3]<<','<<sizeof(b)<<'\n';
    }
}
