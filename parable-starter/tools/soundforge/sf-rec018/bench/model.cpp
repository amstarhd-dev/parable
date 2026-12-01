#include "capricorn_loc.h"
#include "model.h"
#include "fixture.h"

namespace {
CapricornLoc model;
}

extern "C" {
float loc_fixture_output[capbench::fixtureFrames];
unsigned loc_fixture_faults;

void loc_prepare(float amount, unsigned leaky) noexcept {
    model = CapricornLoc(amount,leaky!=0);
}

void loc_register(float amount) noexcept {
    model.setRegister(amount);
}

float loc_process(float input) noexcept {
    return model.process(input);
}

void loc_fixture(unsigned mode) noexcept {
    using namespace capbench;
    loc_fixture_faults = 0;
    if (mode>=fixtureModes) { loc_fixture_faults=1; return; }
    loc_prepare(calibrationRegister[mode],mode==2);
    for (unsigned n=0; n<fixtureFrames; ++n) {
        const auto y=loc_process(fixture(n));
        loc_fixture_output[n]=y;
        if (!std::isfinite(y) || std::abs(y)>1) ++loc_fixture_faults;
    }
}
}
