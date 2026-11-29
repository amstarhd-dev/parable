#include "recovered.h"
#include "lab_wav.h"
#include "soundforge/analysis.h"

#include <filesystem>
#include <iomanip>
#include <iostream>

int main(int argc,char** argv) {
    using namespace parable::dsp;
    namespace fs = std::filesystem;
    lab::require(argc==3,"Usage: audition TAKE03 NEW_OUTPUT_DIR");
    const auto source=lab::read(argv[1]);
    lab::require(source.rate==48000 && source.samples.size()==960000,"Wrong take03 format");
    const double scale=.2/soundforge::stats(source.samples).peak;
    const fs::path root(argv[2]);
    lab::require(fs::create_directory(root),"Use a new output directory");
    constexpr std::size_t frames=6*48000;
    lab::Wave dry;
    dry.samples.assign(source.samples.begin(),source.samples.begin()+frames);
    lab::write(root/"00_take03_dry_excerpt.wav",dry);
    std::cout<<std::setprecision(10)<<"distortion,filter,volume,version,tap_symmetry,model_volts_per_source_unit,"
                                     "frames,raw_rms,raw_peak,match_gain,matched_rms,matched_peak\n";
    unsigned index=0;
    for(float g:{.02f,.35f,.9f}) {
        const RatControls p{g,.5f,.7f};
        Rat ref;
        RecoveredRat candidate;
        lab::require(ref.configure(48000,p) && candidate.configure(48000,p),"Configure");
        const auto prefix=std::to_string(++index)+"_";
        std::array<std::vector<float>,2> output;
        for(unsigned n=0;n<frames;++n) {
            const float x=float(source.samples[n]*scale);
            output[0].push_back(ref.process(x));
            output[1].push_back(candidate.process(x));
        }
        const std::array measure{soundforge::stats(output[0]),soundforge::stats(output[1])};
        const double target=soundforge::rmsTarget(output,std::pow(10.,-24./20),.89);
        constexpr const char* versions[]{"A_reference","B_recovered"};
        for (unsigned k=0;k<2;++k) {
            lab::Wave wave{48000,std::move(output[k])};
            const auto name=prefix+versions[k];
            const double gain=soundforge::rmsGain(measure[k],target);
            lab::write(root/(name+"_raw.wav"),wave);
            for(auto& value:wave.samples) value=float(value*gain);
            lab::write(root/(name+"_matched.wav"),wave);
            const auto match=soundforge::stats(wave.samples);
            std::cout<<g<<','<<p.filter<<','<<p.volume<<','<<versions[k]<<','<<candidate.symmetric()
                     <<','<<scale<<','<<frames<<','<<measure[k].rms<<','<<measure[k].peak
                     <<','<<gain<<','<<match.rms<<','<<match.peak<<'\n';
        }
    }
}
