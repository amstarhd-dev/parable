// Isolated rate ceiling, using the original loaded Tone as an ideal source.
// The upstream Q2/C3 charge is deliberately outside this test.
#include "q1_study.cpp"
#include "rat_measure.h"

#include <complex>
#include <iomanip>
#include <iostream>

using namespace parable::dsp;
namespace {
constexpr unsigned size=8192,rate=48000;
using Complex=std::complex<double>;
double db(double v){return 20*std::log10(std::max(1e-15,v));}

struct Readout {
    double gain, phase;
};
Readout sample(std::vector<Complex> original,std::vector<Complex> experiment,unsigned bin) {
    ratlab::fft(original);ratlab::fft(experiment);
    double a=0,b=0;
    for(unsigned k=1;k<=size/2;++k)if(k%bin) {
        const double w=k==size/2?1:2;
        a+=w*std::norm(original[k]);b+=w*std::norm(experiment[k]);
    }
    const auto ratio=experiment[bin]/original[bin];
    std::cout<<db(std::sqrt(a)/size)<<','<<db(std::sqrt(b)/size)<<',';
    return {db(std::abs(ratio)),
        std::arg(ratio*std::polar(1.,8*ratlab::pi*bin/size))*180/ratlab::pi};
}
}

int main() {
    std::cout<<"input_V,hz,alias_192_dBFS,alias_96_dBFS,H1_delta_dB,H1_delta_deg\n"<<std::setprecision(10);
    for(const auto peak:{.012,.071,.29})for(unsigned bin:{211u,1245u,2339u}) {
        const MuffConfig p{false,.82f,.86f,.72f};
        Muff original;
        BehavioralMuff<true> four;
        BehavioralMuff<true,false,true> two;
        lab::require(original.prepare(192000,p,MuffRate::Reference1x)&&four.prepare(p)&&two.prepare(p),"Prepare");
        const auto bias=original.biasNodes();
        const double tone0=(1-p.tone)*bias[Muff::ToneLow]+p.tone*bias[Muff::ToneHigh];
        BehavioralMuff<true>::template Ring<17> input;
        BehavioralMuff<true>::template Ring<8> middle;
        BehavioralMuff<true>::template Ring<193> a,b;
        std::vector<Complex> x(size),y(size);
        constexpr unsigned warm=size*3;
        for(unsigned n=0;n<warm+size;++n) {
            for(unsigned k=0;k<4;++k) {
                const auto s=float(peak*std::sin(2*ratlab::pi*bin*((4*n+k)%(4*size))/(4*size)));
                original.process(s);
                const float drive=float(original.toneVolts()-tone0);
                input.push(drive);
                a.push(four.recovery_.advanceSample(drive));
                if(k%2==0) {
                    middle.push(two.recovery_.advanceSample(halfDown(input.read())));
                    b.push(middle.read()[4]);
                } else b.push(halfUpOdd(middle.read()));
                if(k==0&&n>=warm) {
                    float aa=0,bb=0;
                    for(unsigned i=0;i<193;++i){aa+=four.fir_[i]*a.read()[i];bb+=four.fir_[i]*b.read()[i];}
                    x[n-warm]=aa;y[n-warm]=bb;
                }
            }
        }
        lab::require(!original.failures(),"Frozen rate-probe fault");
        std::cout<<peak<<','<<double(bin)*rate/size<<',';
        const auto measured=sample(x,y,bin);
        std::cout<<measured.gain<<','<<measured.phase<<'\n';
    }
}
