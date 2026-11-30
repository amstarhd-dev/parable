#pragma once
#include "parable_ts808.h"
#include <array>

namespace parable::dsp {

template<unsigned Factor>
class TsPort {
public:
#if defined(TS_PORT_CASCADE)
    static constexpr bool Cascaded=Factor==10;
#else
    static constexpr bool Cascaded=false;
#endif
    static constexpr unsigned Latency=Cascaded ? 54 : 48;
    bool prepare(float rate, Ts808Controls) noexcept;
    void reset() noexcept;
    void stop() noexcept {running_=false;}
    float process(float) noexcept;
    double inspectTick(double volts) noexcept {return tick(volts);}

    double node(Ts808::Node n) const noexcept;
    double amp(unsigned k) const noexcept {return amp_[k];}
    double capacitor(unsigned k) const noexcept {return capV_[k];}
    double gap() const noexcept {return diode_;}
    unsigned failures() const noexcept {return failures_;}
    unsigned outputClamps() const noexcept {return outputClamps_;}
    unsigned inputClamps() const noexcept {return inputClamps_;}
    unsigned invalidInputs() const noexcept {return invalid_;}
    unsigned railSamples() const noexcept {return rails_;}
    unsigned slewSamples() const noexcept {return slews_;}
    unsigned regionTrials() const noexcept {return trials_;}
    unsigned maximumTrials() const noexcept {return maxTrials_;}

private:
    static constexpr unsigned Taps=48*Factor+1, Cells=1024;
    static constexpr double Domain=512;
    struct Row {
        std::array<double,9> s{};
        std::array<double,2> u{};
        double i=0, bias=0;
        double base(const std::array<double,9>&) const noexcept;
        double evaluate(const std::array<double,9>&,const std::array<double,2>&,double) const noexcept;
    };
    struct Map {
        std::array<std::array<double,2>,2> inverse{};
        std::array<double,2> port{};
        double resistance=0, inverseR=0;
        std::array<float,Cells+1> v{};
        double voltage(double) const noexcept;
    };
    static unsigned slope(unsigned mode) noexcept;
    double offset(unsigned mode,double previous) const noexcept;
    bool accepted(unsigned mode,double error,double u) const noexcept;
    struct Excitation {double e0,e1,open,p0,p1;};
    template<bool Normal> bool region(unsigned a,unsigned b,const Excitation&) noexcept;
    bool alternate(const Excitation&) noexcept;
    double tick(double) noexcept;
    void clearCircuit() noexcept;

    std::array<Row,Ts808::kNodes> nodes_{};
    std::array<Row,2> errors_{};
    Row junction_{};
#if defined(TS_PORT_DENSE_REFERENCE)
    std::array<Row,9> capacitorStep_{};
    std::array<double,9> stateAtTick_{};
    double inputStep_=0;
#else
    std::array<std::array<double,3>,Ts808::kNodes> lu_{};
    std::array<double,Ts808::kNodes> delta_{};
    std::array<double,9> conductance_{}, scaledVoltage_{}, decay_{};
    double tone_=0,level_=0;
    void unloaded(double) noexcept;
#endif
    std::array<double,9> capBias_{}, z_{}, capV_{};
    std::array<Map,9> maps_{};
    double clock_=0, step_=0, pole_=0, railG_=0, diodeBiasCurrent_=0;
    std::array<double,3> gain_{};
    std::array<double,2> inversePole_{}, biasDrive_{};
    std::array<double,2> ampBias_{},amp_{},oldAmp_{},ampDelta_{};
    double current_=0, diode_=0;
    std::array<unsigned,2> last_{};
    bool prepared_=false,running_=false,mute_=false;
    unsigned failures_=0, outputClamps_=0,inputClamps_=0,invalid_=0,rails_=0,slews_=0,trials_=0,maxTrials_=0;
    static constexpr unsigned Outer=Cascaded ? 97 : Taps;
    static constexpr unsigned Inner=Cascaded ? 61 : 1;
    std::array<float,Outer> fir_{};
    std::array<float,Inner> innerFir_{};
    std::array<float,Cascaded ? 26 : 1> innerUp_{};
    std::array<float,2*Inner> innerDown_{};
    unsigned innerUpIndex_=0,innerDownIndex_=0;
    double innerRate(float) noexcept;
    std::array<float,98> up_{};
    std::array<float,2*Outer> down_{};
    unsigned upIndex_=0,downIndex_=0;
};

extern template class TsPort<4>;
extern template class TsPort<8>;
extern template class TsPort<10>;
extern template class TsPort<12>;
extern template class TsPort<16>;

}
