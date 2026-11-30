// Stage-local source exchange on training-family signals, before correction.
#include "behavior.h"

#include <cmath>
#include <iomanip>
#include <iostream>

using parable::dsp::BehavioralMuff;
using parable::dsp::Muff;
using parable::dsp::MuffConfig;
using parable::dsp::MuffRate;

int main() {
    constexpr double tau=6.2831853071795864769,fs=192000;
    std::cout<<std::setprecision(10)<<"sustain,tone,input_V,Hz,stage,reference_RMS_V,isolated_residual_RMS_V,"
                                    "isolated_output_RMS_V,cascade_residual_RMS_V\n";
    for(float g:{.11f,.55f,.89f})for(float t:{.17f,.47f,.81f})
      for(double a:{.003,.047,.41})for(unsigned hz:{173u,967u,7613u}) {
        const MuffConfig c{false,g,t,.61f};
        Muff oracle;
        BehavioralMuff<false> local,full;
        if(!oracle.prepare(fs,c,MuffRate::Reference1x)||!local.prepare(c)||!full.prepare(c))return 2;
        const auto bias=oracle.biasNodes();
        const double biasTone=(1-t)*bias[Muff::ToneLow]+t*bias[Muff::ToneHigh];
        std::array<double,4> ref{},res{},fit{};
        double result=0;
        for(unsigned n=0;n<46080;++n) {
            const auto input=float(a*std::sin(tau*hz*n/fs));
            const float z5=oracle.caps_[4].z,z13=oracle.caps_[12].z,z3=oracle.caps_[2].z;
            oracle.process(input);
            const auto b=oracle.nodes();
            const std::array<double,4> truth{b[Muff::Sustain],b[Muff::C3]-bias[Muff::C3],
                    oracle.toneVolts()-biasTone,oracle.jackVolts()};
            const std::array<double,4> predicted{
                local.input_.advanceSample(input,z5),
                local.first_.advanceSample(truth[0],z13),
                local.second_.advanceSample(truth[1],z3),
                9*local.recovery_.advanceSample(truth[2])};
            const auto y=9*full.stage(input);
            if(n>=38400) {
                for(unsigned i=0;i<4;++i) {
                    ref[i]+=truth[i]*truth[i];fit[i]+=predicted[i]*predicted[i];
                    const double d=predicted[i]-truth[i];res[i]+=d*d;
                }
                const double e=y-truth[3];
                result+=e*e;
            }
        }
        if(oracle.failures())return 3;
        constexpr const char* stages[]{"Q4_wiper","Q3","Q2_tone","Q1_jack"};
        for(unsigned i=0;i<4;++i)std::cout<<g<<','<<t<<','<<a<<','<<hz<<','<<stages[i]<<','
            <<std::sqrt(ref[i]/7680)<<','<<std::sqrt(res[i]/7680)<<','<<std::sqrt(fit[i]/7680)<<','
            <<std::sqrt(result/7680)<<'\n';
    }
}
