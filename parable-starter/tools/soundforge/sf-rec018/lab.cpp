#include "capricorn_loc.h"
#define CapricornLoc FrozenCapricornLoc
#include "frozen/capricorn_loc.h"
#undef CapricornLoc

namespace {
template<typename Model>
void render(float amount, bool leaky, const float* x, float* y, unsigned count) {
    Model model(amount,leaky);
    for (unsigned i=0; i<count; ++i) y[i]=model.process(x[i]);
}

double bend(double x) {
    const double scale=x<0 ? .69 : 1.;
    const double v=std::min(std::abs(x)/scale,3.);
    return std::copysign(scale*v*(27+v*v)/(27+9*v*v),x);
}
}

extern "C" void loc_render(unsigned frozen, float amount, unsigned leaky,
                           const float* x, float* y, unsigned count) {
    if (frozen) render<FrozenCapricornLoc>(amount,leaky,x,y,count);
    else render<CapricornLoc>(amount,leaky,x,y,count);
}

extern "C" void loc_trace(float amount, unsigned leaky, const float* x, float* trace, unsigned count) {
    CapricornLoc model(amount,leaky);
    for (unsigned i=0; i<count; ++i) {
        const auto y=model.process(x[i]);
        const unsigned up=(model.upPos_+8)%9;
        float filtered=0;
        for (unsigned tap=1; tap<17; tap+=2)
            filtered+=model.h_[std::min(tap,16-tap)]*model.up_[(up+9-tap/2)%9];
        const float r=model.register_;
        const float drive=2*filtered*(2+46*r*r);
        const float pre=model.bend(.78f*drive)/.78f;
        const float gain=.22f/std::max(.22f,model.charge_);
        const float clipIn=pre*gain*(2+10*r);
        auto* row=trace+9*i;
        row[0]=y;
        row[1]=r;
        row[2]=2*filtered;
        row[3]=drive;
        row[4]=model.charge_;
        row[5]=pre;
        row[6]=gain;
        row[7]=clipIn;
        row[8]=model.down_[(model.downPos_+16)%17];
    }
}

// Independent Float64 detector diagnostic. x already includes input coupling
// and the frozen interpolation passband, but omits the interpolation images.
extern "C" void loc_high(float amount, unsigned leaky, unsigned rate,
                         const double* x, double* y, unsigned count, unsigned warm_periods) {
    const auto rc=[rate](double coefficient) {
        return -std::expm1(std::log1p(-coefficient)*(96000./rate));
    };
    const double attack=rc(.084), release=rc(leaky ? .00346 : .0000374);
    const double drive=2+46*double(amount)*amount, post=2+10*amount;
    double stored=0;
    for (unsigned pass=0; pass<=warm_periods; ++pass)
        for (unsigned i=0; i<count; ++i) {
            const double driven=drive*x[i], rectified=std::abs(driven);
            stored+=(rectified>stored ? attack : release)*(rectified-stored);
            if (pass==warm_periods)
                y[i]=.84*bend(bend(driven*.78)/.78*(.22/std::max(.22,stored))*post);
        }
}

// Stopped fixture recreates the live controls without reaching into a callback.
extern "C" void loc_motion(unsigned leaky, const float* x, float* trace, unsigned count) {
    CapricornLoc model(0.f,leaky);
    for (unsigned i=0; i<count; ++i) {
        if (i==4800) model.setRegister(1.f);
        if (i==9600) model.setRegister(.42f);
        trace[3*i]=model.process(x[i]);
        trace[3*i+1]=model.register_;
        trace[3*i+2]=model.charge_;
    }
}
