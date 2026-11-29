#include "historical_rat.h"
#include "parable_rat.h"
#include "lab_wav.h"
#include "soundforge/analysis.h"

#include <iomanip>
#include <iostream>

int main(int argc,char** argv) {
    lab::require(argc==2,"Supply pinned take03");
    const auto w=lab::read(argv[1]);
    lab::require(w.rate==48000 && w.samples.size()==960000,"Wrong take03");
    const double scale=.2/soundforge::stats(w.samples).peak;
    std::cout<<std::setprecision(10)<<"distortion,filter,amplitude_test,peak_error,rms_db,pass\n";
    for(float g:{.02f,.35f,.9f}) for(float f:{.5f,1.f}) for(float level:{.2f,1.f,2.f}) {
        parable::dsp::Rat a;
        parable::precision_probe::Rat b;
        lab::require(a.configure(48000,{g,f,.7f}) && b.configure(48000,{g,f,.7f}),"Prepare");
        double peak=0, error=0, energy=0;
        const unsigned count=level==1 ? w.samples.size() : 96000;
        for(unsigned n=0;n<count;++n) {
            const float x=level<=1 ? float(w.samples[n]*scale*level) :
                float(2*std::cos(6.2831853071795864769*(n%480)*7300/48000));
            const double y=a.process(x), z=b.process(x);
            lab::require(std::isfinite(y)&&std::isfinite(z),"Nonfinite");
            const double e=std::abs(y-z);
            peak=std::max(peak,e);error+=e*e;energy+=y*y;
        }
        const double ratio=20*std::log10(std::max(std::sqrt(error/energy),1e-15));
        std::cout<<g<<','<<f<<','<<level<<','<<peak<<','<<ratio<<','<<(peak<=1e-5&&ratio<=-80)<<'\n';
    }
}
