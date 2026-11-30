#include "behavior.h"
#include "lab_wav.h"
#include "soundforge/analysis.h"

#include <array>
#include <complex>
#include <iomanip>
#include <iostream>
#include <string_view>

namespace {
using namespace parable::dsp;
using lab::require;
using Approved = BehavioralMuff<true, true, true>;
using Antialiased = BehavioralMuff<true, true, true, 2>;
using Split = BehavioralMuff<true, true, true, 3>;
using Signal = std::vector<float>;
using Renders = std::array<Signal, 4>;
using Complex = std::complex<double>;
constexpr unsigned rate = 48000;
constexpr double tau = 6.28318530717958648;
constexpr const char* roles[]{"SF009", "REC016", "AA1_96", "split"};
constexpr MuffConfig settings[]{{false,.82f,.86f,.72f},{false,.49f,.5f,.56f},
    {false,.77f,.81f,.65f},{false,.88f,.91f,.68f},{false,.08f,.23f,.57f},{false,.92f,.12f,.65f}};

double db(double value) { return 20 * std::log10(std::max(1e-15, value)); }
void prepare(Muff& model, MuffConfig config) { require(model.prepare(rate, config), "SF009 prepare"); }
template<class M> void prepare(M& model, MuffConfig config) { require(model.prepare(config), "Behavioral prepare"); }
template<class M> constexpr unsigned delay() { return M::delay; }
template<> constexpr unsigned delay<Muff>() { return 48; }

template<class M>
Signal render(MuffConfig config, const Signal& input) {
    M model;
    prepare(model, config);
    constexpr auto transport = delay<M>();
    Signal output(input.size());
    for (std::size_t n=0; n<input.size()+transport; ++n) {
        const float sample=model.process(n<input.size() ? input[n] : 0.f);
        require(std::isfinite(sample) && std::abs(sample)<=1, "Invalid result");
        if (n>=transport) output[n-transport]=sample;
    }
    return output;
}

Renders renders(MuffConfig config, const Signal& input) {
    return {render<Muff>(config,input), render<Approved>(config,input),
            render<Antialiased>(config,input), render<Split>(config,input)};
}

void receipt(const char* name, const Signal& input, const Renders& output) {
    for (unsigned reference : {0u,1u}) for (unsigned model : {2u,3u}) {
        const auto& a=output[reference];
        const auto& b=output[model];
        constexpr unsigned window=rate/2;
        double peak=0, rawDelta=0, error=0, referenceEnergy=0;
        for (unsigned start=0; start<input.size(); start+=window) {
            const auto finish=std::min(start+window,unsigned(input.size()));
            double refWindow=0, candidateWindow=0;
            for (unsigned n=start; n<finish; ++n) {
                refWindow+=double(a[n])*a[n];
                candidateWindow+=double(b[n])*b[n];
                const double delta=a[n]-b[n];
                error+=delta*delta;
                peak=std::max(peak,std::abs(delta));
            }
            if (refWindow/(finish-start)>=1e-8)
                rawDelta=std::max(rawDelta,std::abs(db(std::sqrt(candidateWindow/refWindow))));
            referenceEnergy+=refWindow;
        }
        const double residual=db(std::sqrt(error/referenceEnergy));
        const auto refStats=soundforge::stats(a), modelStats=soundforge::stats(b), dry=soundforge::stats(input);
        const bool pass=reference==0 ? rawDelta<=2 : rawDelta<=.75 && residual<=-24;
        std::cout<<name<<','<<roles[reference]<<','<<roles[model]<<','<<rawDelta<<','<<residual<<','
                 <<peak<<','<<refStats.rms<<','<<modelStats.rms<<','<<dry.rms<<','<<pass<<'\n';
    }
}

void audio(unsigned pair, unsigned left, unsigned right, const Renders& output,
           const std::filesystem::path& directory) {
    auto a=output[left], b=output[right];
    const auto statsA=soundforge::stats(a), statsB=soundforge::stats(b);
    const double target=std::min(.036,16*std::min(statsA.rms,statsB.rms));
    const double common=soundforge::rmsTarget(std::array{std::cref(a),std::cref(b)},target,.95);
    const auto name=std::to_string(pair);
    lab::write(directory/(name+"-raw-A.wav"),{rate,a});
    lab::write(directory/(name+"-raw-B.wav"),{rate,b});
    const auto gainA=soundforge::rmsGain(statsA,common), gainB=soundforge::rmsGain(statsB,common);
    for (auto& value : a) value=float(value*gainA);
    for (auto& value : b) value=float(value*gainB);
    lab::write(directory/(name+"-matched-A.wav"),{rate,a});
    lab::write(directory/(name+"-matched-B.wav"),{rate,b});
}

void guitar(const lab::Wave& take11, const lab::Wave& take03, const std::filesystem::path& out) {
    constexpr unsigned start[]{528000,528000,316800,379200,0,0};
    constexpr unsigned duration[]{192000,192000,144000,144000,192000,192000};
    constexpr const char* names[]{"pair4","pair2","fresh_take11","fresh_take03","pair1","pair3"};
    require(take11.rate==rate && take03.rate==rate, "Unexpected input rate");
    std::cout<<"case,reference,model,max_raw_window_dB,residual_dB,peak_diff_FS,"
                "reference_rms_FS,model_rms_FS,bypass_rms_FS,pass\n";
    for (unsigned k=0; k<std::size(settings); ++k) {
        const auto& source=k==3 ? take03 : take11;
        const float gain=float((k==3 ? .3 : .2)/soundforge::stats(source.samples).peak);
        Signal input(duration[k]+36000);
        require(start[k]+duration[k]<=source.samples.size(),"Short DI excerpt");
        for (unsigned n=0; n<duration[k]; ++n) input[n]=source.samples[start[k]+n]*gain;
        const auto output=renders(settings[k],input);
        receipt(names[k],input,output);
        if (k==0) { audio(1,2,1,output,out); audio(2,1,3,output,out); }
        if (k==2) { audio(3,1,2,output,out); audio(4,3,1,output,out); }
        if (k==3) { audio(5,2,1,output,out); audio(6,1,3,output,out); }
    }
}

Complex bin(const Signal& output, unsigned frequency) {
    constexpr unsigned start=24000, end=72000;
    const auto step=std::polar(1.,-tau*frequency/rate);
    auto phase=std::polar(1.,-tau*frequency*start/rate);
    Complex sum=0;
    for (unsigned n=start; n<end; ++n) {
        sum+=double(output[n])*phase;
        phase*=step;
    }
    return 2.*sum/double(end-start);
}

void coherent() {
    std::cout<<"setting,input_V,stimulus_Hz,product_Hz,reference,model,ref_dBFS,delta_dB,"
                "phase_delta_deg,meaningful,pass\n";
    for (unsigned k : {2u,3u}) for (auto amplitude : {.0027,.036,.18})
      for (unsigned frequency : {431u,1637u,6103u,613u}) {
        Signal input(72048);
        for (unsigned n=0; n<input.size(); ++n) {
            auto sample=std::sin(tau*frequency*n/rate);
            if (frequency==613) sample=(sample+std::sin(tau*1493*n/rate))*.5;
            input[n]=float(sample*amplitude);
        }
        const auto output=renders(settings[k],input);
        std::array<double,4> fundamental{};
        for (unsigned j=0; j<output.size(); ++j) fundamental[j]=db(std::abs(bin(output[j],frequency)));
        const auto measure=[&](unsigned product) {
            if (product>=rate/2) return;
            for (unsigned ref : {0u,1u}) for (unsigned candidate : {2u,3u}) {
                const auto a=bin(output[ref],product), b=bin(output[candidate],product);
                const double refLevel=db(std::abs(a)), modelLevel=db(std::abs(b));
                const double delta=modelLevel-refLevel, phase=std::arg(b*std::conj(a))*360/tau;
                const bool h1=product==frequency;
                const bool strong=h1 ? refLevel>=-70 :
                    ((refLevel>=-75 && refLevel>=fundamental[ref]-40) ||
                     (modelLevel>=-75 && modelLevel>=fundamental[candidate]-40));
                const bool pass=!strong || (h1 ?
                    std::abs(delta)<=(ref ? 1.25 : 2.) && std::abs(phase)<=(ref ? 15. : 20.) :
                    std::abs(delta)<=(ref ? 4. : 6.));
                std::cout<<k<<','<<amplitude<<','<<frequency<<','<<product<<','<<roles[ref]<<','
                         <<roles[candidate]<<','<<refLevel<<','<<delta<<','<<phase<<','<<strong<<','<<pass<<'\n';
            }
        };
        measure(frequency);
        if (frequency==613)
            for (unsigned product : {267u,880u,1493u,1760u,2106u,2373u,2719u,3599u}) measure(product);
        else for (unsigned order=2; order<=9; ++order) measure(order*frequency);
      }
}
}

int main(int argc,char** argv) {
    require(argc==2 || argc==5,"compare tones | compare guitar take11 take03 output");
    std::cout<<std::setprecision(10);
    if (std::string_view(argv[1])=="tones" && argc==2) coherent();
    else if (std::string_view(argv[1])=="guitar" && argc==5)
        guitar(lab::read(argv[2]),lab::read(argv[3]),argv[4]);
    else require(false,"Unknown compare command");
}
