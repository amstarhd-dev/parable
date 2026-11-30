#include "behavior.h"
#include "fixture.h"
#include <iomanip>
#include <iostream>

int main() {
    using namespace tsbench;
    std::cout<<"// Frozen host output from the behavioral 2x TS808.\n"
             <<"constexpr float expected[3][fixtureFrames] = {\n"<<std::hexfloat;
    for(float d:drives) {
        parable::dsp::BehavioralTs808<true> m;
        if(!m.prepare(rate,{d,.5f,.5f,false}))return 1;
        std::uint32_t seed=0x50415241;
        std::cout<<"{\n";
        for(unsigned n=0;n<fixtureFrames;++n)
            std::cout<<m.process(nextFixture(seed,n))<<"f,"<<(n%8==7?"\n":" ");
        if(m.failures() || m.outputClamps())return 2;
        std::cout<<"},\n";
    }
    std::cout<<"};\n";
}
