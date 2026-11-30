#include "fixture.h"
#include "port.h"
#include <new>

using Model=parable::dsp::TsPort<10>;
extern "C" {
alignas(Model) unsigned char startup_model[sizeof(Model)];
float startup_output[tsbench::fixtureFrames];
unsigned startup_faults;
void ts808_prepare_fixture(unsigned gain) {
    auto& m=*new(startup_model) Model();
    startup_faults=0;
    if(!m.prepare(48000,{tsbench::drives[gain],.5f,.5f,false})) {
        startup_faults=1;
        return;
    }
    std::uint32_t state=0x50415241;
    for(unsigned i=0;i<tsbench::fixtureFrames;++i)
        startup_output[i]=m.process(tsbench::nextFixture(state,i));
    startup_faults=m.failures()+m.outputClamps();
}
}
