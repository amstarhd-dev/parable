#include "behavior.h"
#include "rat_measure.h"

#include <array>
#include <iomanip>
#include <iostream>

namespace {
using namespace parable::dsp;
using Bin=std::complex<double>;
constexpr double tau=6.2831853071795864769;
std::array<std::vector<float>,5> taps;
constexpr const char* nodes[]{"Q4_wiper","Q3_collector","Q2_loaded_Tone","Q1_output","C13_history"};

double db(double value) { return 20*std::log10(std::max(1e-15,value)); }

template<unsigned Mode>
void probe(unsigned harmonic, float tone, float amplitude) {
    for (auto& node : taps) node.clear();
    BehavioralMuff<true,true,true,Mode> model;
    lab::require(model.prepare({false,.96f,tone,.61f}),"Node experiment prepare");
    constexpr unsigned ticks=Mode ? 16384 : 32768;
    for (unsigned n=1; n<=5*ticks; ++n)
        model.stage(float(amplitude*std::sin(tau*harmonic*(n%ticks)/ticks)));
    for (unsigned i=0; i<taps.size(); ++i) {
        const auto& samples=taps[i];
        const unsigned count=unsigned(samples.size())/5;
        const double scale=2./count;
        const unsigned rate=48000*count/8192;
        std::vector<Bin> bins(samples.end()-count,samples.end());
        ratlab::fft(bins);
        double residue=0;
        for (unsigned k=1; k<=4096; ++k)
            if (k%harmonic) residue+=std::norm(bins[k]);
        const auto h=[&](unsigned k) {return db(scale*std::abs(bins[k]));};
        const double image=rate==192000 ? h(16384-harmonic) : -300.;
        std::cout<<Mode<<','<<tone<<','<<amplitude<<','<<harmonic*48000./8192<<','<<nodes[i]
                 <<','<<rate<<','<<h(harmonic)<<','<<h(3*harmonic)<<','<<db(scale*std::sqrt(residue/2))
                 <<','<<image<<'\n';
    }
}
}

namespace parable::dsp {
void rec017Tap(unsigned node, float sample) {
    taps[node].push_back(sample);
}
}

int main() {
    std::cout<<std::setprecision(10)
             <<"mode,tone,input_V,f_Hz,node,node_Hz,H1_dBV,H3_dBV,inband_nonharmonic_dBV,96k_minus_f_dBV\n";
    for (const auto& test : std::array{std::array{1245.f,.5f,.4f},std::array{2053.f,0.f,.4f}}) {
        probe<0>(unsigned(test[0]),test[1],test[2]);
        probe<1>(unsigned(test[0]),test[1],test[2]);
        probe<2>(unsigned(test[0]),test[1],test[2]);
        probe<3>(unsigned(test[0]),test[1],test[2]);
    }
}
