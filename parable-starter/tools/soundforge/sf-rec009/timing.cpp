#include "recovered.h"
#include "lab_wav.h"
#include "soundforge/analysis.h"

#include <algorithm>
#include <array>
#include <chrono>
#include <iomanip>
#include <iostream>

template<class Model>
double run(Model& model,const std::vector<float>& stimulus) {
    model.reset();
    volatile float sink = 0;
    const auto start = std::chrono::steady_clock::now();
    for (const auto x : stimulus) sink = sink + model.process(x);
    return std::chrono::duration<double,std::nano>(std::chrono::steady_clock::now()-start).count()
        / stimulus.size();
}

int main(int argc,char** argv) {
    using namespace parable::dsp;
    lab::require(argc==2,"Supply pinned take03");
    auto source=lab::read(argv[1]);
    lab::require(source.rate==48000 && source.samples.size()==960000,"Wrong take03 format");
    const double scale=.2/soundforge::stats(source.samples).peak;
    source.samples.resize(288000);
    for(auto& x:source.samples) x=float(scale*x);
    std::cout<<std::setprecision(9)<<"distortion,reference_ns_per_frame,candidate_ns_per_frame,ratio\n";
    for(float g:{.02f,.35f,.9f}) {
        Rat original;
        RecoveredRat candidate;
        lab::require(original.configure(48000,{g,.5f,.7f}) &&
                     candidate.configure(48000,{g,.5f,.7f}),"Prepare");
        std::array<double,7> a{},b{};
        for(unsigned i=0;i<a.size();++i) {
            if(i%2==0) {
                a[i]=run(original,source.samples);
                b[i]=run(candidate,source.samples);
            } else {
                b[i]=run(candidate,source.samples);
                a[i]=run(original,source.samples);
            }
        }
        std::sort(a.begin(),a.end()); std::sort(b.begin(),b.end());
        std::cout<<g<<','<<a[3]<<','<<b[3]<<','<<a[3]/b[3]<<'\n';
    }
}
