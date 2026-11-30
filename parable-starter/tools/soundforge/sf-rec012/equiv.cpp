#include "port.h"
#include "lab_wav.h"
#include <cmath>
#include <cstdio>
#include <iostream>
#include <limits>
#include <string_view>

int main(int argc,char** argv) {
    lab::require(argc==2,"equiv TAKE03");
    const auto take=lab::read(argv[1]);
    lab::require(take.rate==48000 && take.samples.size()==960000,"Pin the 20-second DI");
    double peak=0;
    for(float x:take.samples)peak=std::max(peak,double(std::abs(x)));
    const double gain=.2/peak;
    for(float d:{0.f,.5f,1.f})for(float t:{0.f,.5f,1.f})for(float l:{0.f,.5f,1.f}) {
        parable::dsp::TsPort<10> m;
        lab::require(m.prepare(48000,{d,t,l,false}),"Prepare held-out comparator");
        for(unsigned n=0;n<24000;++n) {
            const double hz=n<21000? 977 : 10000;
            const float x=n<12000 ? float(gain*take.samples[n]) :
                float((n<21000?.2:.8)*std::sin(6.283185307179586*n*hz/48000));
            const float y=m.process(x);
            lab::require(std::fwrite(&y,sizeof(y),1,stdout)==1,"Write output");
        }
        lab::require(m.process(NAN)==0 && m.process(INFINITY)==0,"Nonfinite containment");
        std::cerr<<d<<','<<t<<','<<l<<','<<m.failures()<<','<<m.outputClamps()<<','<<m.invalidInputs()<<','
                 <<m.railSamples()<<','<<m.slewSamples()<<'\n';
    }
}
