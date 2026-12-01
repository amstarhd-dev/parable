#include "capricorn_loc.h"
#define CapricornLoc FrozenCapricornLoc
#include "frozen/capricorn_loc.h"
#undef CapricornLoc

#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>

namespace {
unsigned checks=0;
void check(bool ok, const char* label) {
    ++checks;
    if (!ok) {
        std::fprintf(stderr,"Failed: %s at check %u\n",label,checks);
        std::exit(1);
    }
}
void same(float a,float b,const char* label) {
    check(std::isfinite(a) && std::abs(a)<=1 && std::memcmp(&a,&b,sizeof(a))==0,label);
}
}

int main() {
    constexpr float nan=std::numeric_limits<float>::quiet_NaN();
    constexpr float inf=std::numeric_limits<float>::infinity();
    for (bool fault : {false,true}) {
        for (float r : {0.f,.17f,.23f,.42f,.63f,.68f,.81f,.93f,1.f,-1.f,2.f,-inf,inf}) {
            CapricornLoc active(r,fault), isolated(r,fault);
            FrozenCapricornLoc original(r,fault);
            for (unsigned n=0; n<32160; ++n) {
                if (n%800==0) {
                    const float next=float(n%7600)/7600;
                    active.setRegister(next); original.setRegister(next); isolated.setRegister(next);
                }
                if (n%4000==0) {
                    const bool leaking=fault!=(n%8000==0);
                    active.setLeaky(leaking); original.setLeaky(leaking); isolated.setLeaky(leaking);
                }
                const float x=float(.54*std::sin(n*.17)+.49*std::sin(n*.031));
                const float hostile=n%179==0 ? nan : n%181==0 ? inf : n%191==0 ? -inf : n%113==0 ? 4*x : x;
                const float y=active.process(hostile);
                same(y,original.process(hostile),"Frozen parity through live controls");
                same(y,isolated.process(std::isfinite(hostile) ? hostile : 0.f),"Sample containment and isolation");
                if (n%213==0) {
                    active.setRegister(nan);
                    active.setRegister(inf);
                    active.setRegister(-inf);
                }
            }
            active=CapricornLoc(r,fault);
            same(active.process(.4f),CapricornLoc(r,fault).process(.4f),"Stopped reset");
        }
        CapricornLoc fromNan(nan,fault), defaultModel(1.f,fault);
        for (unsigned n=0; n<1024; ++n)
            same(fromNan.process(float(n%31)/31),defaultModel.process(float(n%31)/31),"NaN startup recovery");
        for (float r : {0.f,.42f,1.f}) {
            CapricornLoc silent(r,fault), dc(r,fault);
            for (unsigned n=0; n<256; ++n) check(silent.process(0)==0,"Exact silence");
            float y=0;
            for (unsigned n=0; n<100000; ++n) y=dc.process(.85f);
            check(std::isfinite(y) && std::abs(y)<1e-5,"DC rejection");
        }
    }
    std::printf("%u checks passed\n",checks);
}
