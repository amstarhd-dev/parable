#include "parable_klon.h"
#include <chrono>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <vector>
#include <cstdint>
int main(int argc,char**argv){if(argc!=2)return 1;std::ifstream f(argv[1],std::ios::binary);f.seekg(44);std::vector<int16_t>x(48000);f.read((char*)x.data(),x.size()*2);if(f.gcount()!=96000)return 2;int peak=1;for(auto v:x)peak=std::max(peak,std::abs((int)v));parable::dsp::Klon k;if(!k.prepare(48000,{.5f,.5f,.5f,false}))return 3;for(int i=0;i<48000;i++)k.process(0);auto t=std::chrono::steady_clock::now();double sum=0,pk=0;for(auto v:x){float y=k.process(.2f*v/peak);sum+=double(y)*y;pk=std::max(pk,std::abs(double(y)));}double sec=std::chrono::duration<double>(std::chrono::steady_clock::now()-t).count();printf("frames=48000 input_peak=%d scale=0.2/peak seconds=%f realtime=%f output_rms=%g output_peak=%g solves=%u evaluations=%u max_evaluations=%u failures=%u\n",peak,sec,sec,sqrt(sum/x.size()),pk,k.solves(),k.evaluations(),k.maximumEvaluations(),k.failures());}
