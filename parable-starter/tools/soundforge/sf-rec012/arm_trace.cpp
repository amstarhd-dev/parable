#include "port.h"
#include <cstdint>

#ifndef TS_PORT_FACTOR
#define TS_PORT_FACTOR 10
#endif
using Model=parable::dsp::TsPort<TS_PORT_FACTOR>;

#if defined(__arm__)
extern "C" {
alignas(Model) unsigned char bench_storage[sizeof(Model)];
float bench_input[48], bench_output[48];
std::uint32_t bench_faults;
void ts808_block() {
    auto& m=*reinterpret_cast<Model*>(bench_storage);
    for(unsigned i=0;i<48;++i)bench_output[i]=m.process(bench_input[i]);
    bench_faults=m.failures();
}
}
#else
#include <cerrno>
#include <cstdio>
#include <cstdlib>
int main(int argc,char** argv) {
    if(argc!=2)return 1;
    Model m;
    if(!m.prepare(48000,{std::strtof(argv[1],nullptr),.5f,.5f,false}))return 2;
    return std::fwrite(&m,1,sizeof(m),stdout)!=sizeof(m);
}
#endif
