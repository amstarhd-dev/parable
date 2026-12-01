#include "capricorn_loc.h"
#include "fixture.h"
#include <cmath>
#include <cstdio>

int main() {
    using namespace capbench;
    std::printf("constexpr float expected[3][%u] = {\n",fixtureFrames);
    for (unsigned i=0; i<fixtureModes; ++i) {
        CapricornLoc m(calibrationRegister[i],i==2);
        std::printf("{");
        for (unsigned n=0; n<fixtureFrames; ++n) {
            const float y=m.process(fixture(n));
            if (!std::isfinite(y) || std::abs(y)>1) return 1;
            std::printf("%a%s",double(y),n%8==7 ? "f,\n" : "f,");
        }
        std::printf("},\n");
    }
    std::printf("};\n");
}
