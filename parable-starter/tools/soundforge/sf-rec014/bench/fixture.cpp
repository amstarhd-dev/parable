#include "behavior.h"
#include "fixture.h"

#include <iomanip>
#include <iostream>

int main() {
    using namespace tsbench;
    std::cout<<"// Frozen host output from the behavioral LabRAT.\n"
             <<"constexpr float expected[3][fixtureFrames] = {\n"<<std::hexfloat;
    for(float d:drives) {
        parable::dsp::BehavioralRat<4> model;
        if(!model.prepare({d,.5f,.7f}))return 1;
        std::uint32_t seed=0x50415241;
        std::cout<<"{\n";
        for(unsigned n=0;n<fixtureFrames;++n)
            std::cout<<model.process(nextFixture(seed,n))<<"f,"<<(n%8==7?"\n":" ");
        const auto status=model.counts();
        if(status.resets || status.clamps)return 2;
        std::cout<<"},\n";
    }
    std::cout<<"};\n";
}
