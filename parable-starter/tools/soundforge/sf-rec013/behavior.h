#pragma once
#include "parable_ts808.h"

#include <array>

#if defined(__FAST_MATH__) || (defined(__FINITE_MATH_ONLY__) && __FINITE_MATH_ONLY__ > 0)
#error "Behavioral TS808 requires IEEE finite guards"
#endif

namespace parable::dsp {

template<bool Correction=false>
class BehavioralTs808 {
public:
    static constexpr double Latency=Correction ? 48.25 : 15.25;
    bool prepare(float rate,Ts808Controls) noexcept;
    float process(float volts) noexcept;
    void reset() noexcept;
    void stop() noexcept { running_=false; }
    unsigned failures() const noexcept { return faults_; }
    unsigned outputClamps() const noexcept { return clips_; }
    unsigned inputClamps() const noexcept { return overload_; }
    unsigned invalidInputs() const noexcept { return invalid_; }
    void clear() noexcept;

private:
    static constexpr unsigned Cells=512;
    static constexpr float CellScale=1024.f/(Cells*Cells);
    struct Entry { float value=0, area=0; };
    struct Pole {
        float alpha=0, state=0;
        float low(float input) noexcept {
            const float step=(input-state)*alpha, result=state+step;
            state=result+step;
            return result;
        }
        float high(float input) noexcept { return input-low(input); }
    };
    template<unsigned Capacity> struct Ring {
        std::array<float,2*Capacity> data{};
        unsigned cursor=0;
        void push(float v) noexcept {
            cursor=cursor ? cursor-1 : Capacity-1;
            data[cursor]=data[cursor+Capacity]=v;
        }
        const float* recent() const noexcept {return data.data()+cursor;}
    };

    float step(float volts) noexcept;
    float sumEven(const Ring<16>&) const noexcept;
    Pole inputLo_,inputHi_,emphasis_,toneLo_,toneHi_,level_;
    float inGain_=0, emphasisGain_=0,toneGain_=0, toneLead_=0, jackGain_=0;
    std::array<Entry,Cells+1> map_{};
    std::array<float,Correction ? 97 : 8> fir_{};
    float center_=0, memoryConductance_=0;
    Ring<Correction ? 49 : 16> up_;
    Ring<Correction ? 97 : 16> even_;
    Ring<Correction ? 1 : 16> odd_;
    float previousCurrent_=0,previousArea_=0,previousV_=0,previousDry_=0;
    unsigned faults_=0,clips_=0,overload_=0,invalid_=0;
    bool prepared_=false,running_=false;
};

extern template class BehavioralTs808<false>;
extern template class BehavioralTs808<true>;
}
