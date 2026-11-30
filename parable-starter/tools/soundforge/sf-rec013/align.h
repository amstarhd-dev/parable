#pragma once
// Offline fractional transport alignment only. No delay estimation.
#include <array>
#include <cmath>
#include <vector>

namespace tsreclab {
inline std::vector<float> aligned(const std::vector<float>& x,double delay,unsigned count) {
    constexpr int radius=20;
    constexpr double pi=3.14159265358979323846;
    const int whole=int(delay);
    const double frac=delay-whole;
    std::array<double,2*radius+1> weights{};
    double sum=0;
    if(frac!=0)for(int k=-radius;k<=radius;++k) {
        const double p=k-frac;
        const double w=.42+.5*std::cos(pi*k/radius)+.08*std::cos(2*pi*k/radius);
        weights[k+radius]=w*std::sin(pi*p)/(pi*p);
        sum+=weights[k+radius];
    }
    std::vector<float> y(count);
    for(unsigned n=0;n<count;++n) {
        const int base=int(n)+whole;
        if(frac==0) {if(base<int(x.size()))y[n]=x[base];continue;}
        double result=0;
        for(int k=-radius;k<=radius;++k)if(base+k>=0 && base+k<int(x.size()))
            result+=x[base+k]*weights[k+radius];
        y[n]=float(result/sum);
    }
    return y;
}
}
