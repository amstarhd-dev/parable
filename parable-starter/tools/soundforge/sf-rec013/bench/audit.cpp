#include "behavior.h"
#include "fixture.h"
#include <type_traits>

using Model=parable::dsp::BehavioralTs808<true>;
static_assert(std::is_trivially_copyable_v<Model>);
#if defined(__arm__)
#include <new>
extern "C" {
alignas(Model) unsigned char startup_model[sizeof(Model)];
float startup_output[tsbench::fixtureFrames];
unsigned startup_faults;

void ts808_prepare_fixture(unsigned gain) {
    auto& m=*new(startup_model) Model();
    startup_faults=0;
    if(gain>=3 || !m.prepare(48000,{tsbench::drives[gain],.5f,.5f,false})) {
        startup_faults=1;
        return;
    }
    std::uint32_t state=0x50415241;
    for(unsigned n=0;n<tsbench::fixtureFrames;++n)
        startup_output[n]=m.process(tsbench::nextFixture(state,n));
    startup_faults=m.failures()+m.outputClamps();
}
}
#else
#include <cstdio>
#include <cstdlib>
int main(int argc,char** argv) {
    if(argc!=2)return 1;
    Model m;
    if(!m.prepare(48000,{std::strtof(argv[1],nullptr),.5f,.5f,false}))return 2;
    return std::fwrite(&m,1,sizeof(m),stdout)!=sizeof(m);
}
#endif
