#pragma once

#include "parable_rat.h"

#include <array>

namespace parable::dsp {

// Stopped preparation, 48 kHz base rate. Only the assigned healthy circuit.
template<unsigned Factor>
class BehavioralRat {
    static_assert(Factor==2 || Factor==4);
public:
    static constexpr unsigned factor=Factor;
    static constexpr unsigned latency=48;

    struct Counts { unsigned invalid=0, overload=0, resets=0, clamps=0; };
    bool prepare(RatControls control) noexcept;
    void reset() noexcept;
    void stop() noexcept { running_=false; }
    float process(float input) noexcept;
    Counts counts() const noexcept { return counts_; }

private:
    static constexpr unsigned taps=Factor*48+1;
    static constexpr unsigned center=(taps-1)/2;
    static constexpr unsigned points=512;

    struct Pole {
        float alpha=0, state=0;
        float low(float x) noexcept {
            const float increment=(x-state)*alpha;
            const float y=state+increment;
            state=y+increment;
            return y;
        }
        float high(float x) noexcept {return x-low(x);}
    };

    template<unsigned N>
    struct History {
        std::array<float,2*N> data{};
        unsigned index=0;
        void push(float x) noexcept {
            index=index ? index-1 : N-1;
            data[index]=data[index+N]=x;
        }
        const float* samples() const noexcept {return data.data()+index;}
    };

    void clear() noexcept;
    float drive(float x) noexcept;
    float load(float amplifier) noexcept;
    void interpolate(float x,std::array<float,Factor>& phases) noexcept;
    float decimate() noexcept;

    Pole inputLow_,inputHigh_,shelfBass_,shelfTreble_,feedbackCap_,gate_,output_;
    float inputGain_=0, invDrive_=0, ampPole_=0, ampInput_=0;
    float bassWeight_=0,trebleWeight_=0,combinedWeight_=0,feedbackTail_=0;
    float ampState_=0,limited_=0,slew_=0;
    float loading_=0,sourceWeight_=0,toneWeight_=0,gateWeight_=0,gateNorm_=0;
    float drivenTone_=0,couplingAlpha_=0,coupling_=0,toneState_=0,outGain_=0;
    std::array<float,points+1> map_{};
    std::array<float,taps> fir_{};
    History<49> up_;
    History<taps> down_;
    Counts counts_{};
    bool prepared_=false,running_=false;
};

extern template class BehavioralRat<2>;
#if defined(REC014_CORRECTION)
extern template class BehavioralRat<4>;
#endif
}
