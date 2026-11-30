#pragma once

#include "parable_muff.h"
#include <array>

#if defined(__FAST_MATH__) || (defined(__FINITE_MATH_ONLY__) && __FINITE_MATH_ONLY__ > 0)
#error "Behavioral Muff requires IEEE finite checks"
#endif

namespace parable::dsp {

// Four local loaded stages. All table synthesis and effective loading are
// prepared while stopped. Input volts and output V/9 match the frozen Muff.
template<bool Correction>
class BehavioralMuff {
public:
    static constexpr unsigned delay=48;
    struct Counts {unsigned invalid=0, overload=0, resets=0, clamps=0;};

    bool prepare(MuffConfig) noexcept;
    void reset() noexcept;
    void stop() noexcept {running_=false;}
    float process(float) noexcept;
    Counts counts() const noexcept {return counts_;}

private:
    static constexpr unsigned mapSize=513;
    static constexpr unsigned taps=193;

    template<unsigned Length>
    struct Ring {
        std::array<float,2*Length> history{};
        unsigned at=0;
        void push(float v) noexcept {
            at=at ? at-1 : Length-1;
            history[at]=history[at+Length]=v;
        }
        const float* read() const noexcept {return history.data()+at;}
    };
    template<unsigned N>
    struct Cap {
        std::array<double,N> incidence{};
        double farads=0,series=0,input=0;
    };
    template<unsigned N,unsigned K,unsigned Q>
    struct Cell {
        std::array<std::array<float,K>,N> history{};
        std::array<float,N> source{}, terminal{}, observation{};
        std::array<float,K> advance{};
        // An upstream load reads its capacitor history from the downstream
        // owner. It owns no duplicate state.
        static constexpr bool clipped=Q==1||Q==2;
        static constexpr bool borrowed=Q!=3;
        std::array<float,K> z{};
        std::array<float,mapSize> table{};
        float diodeState=0,diodeAdvance=0,tailObservation=0;
        float saturatedFloor=0,capPortConductance=0;
        void configure(const std::array<Cap<N>,K>& caps,
            std::array<std::array<double,N>,N> resistors,
            const std::array<double,N>& observation,
            double outputScale=0) noexcept;
        std::array<float,N> open(float x,float sharedHistory) const noexcept;
        float branchCurrent(const std::array<float,N>& n) const noexcept;
        std::array<float,N> loaded(std::array<float,N> n,float current) const noexcept;
        float observe(const std::array<float,N>& n,float last) const noexcept;
        float commit(float x,float last,const std::array<float,N>& n,float current) noexcept;
        float advanceSample(float x,float sharedHistory=0) noexcept;
        void clear() noexcept {z={};diodeState=0;}
    };
    float stage(float) noexcept;
    float decimate() const noexcept;
    void clear() noexcept;
    Cell<3,4,0> input_;
    Cell<2,3,1> first_;
    Cell<4,5,2> second_;
    Cell<2,2,3> recovery_;
    Ring<49> up_;
    Ring<taps> down_;
    std::array<float,taps> fir_{};
    float assumedQ3Base_=0;
    Counts counts_{};
    bool prepared_=false,running_=false;
};

extern template class BehavioralMuff<false>;
#if defined(REC015_CORRECTION)
extern template class BehavioralMuff<true>;
#endif
}
