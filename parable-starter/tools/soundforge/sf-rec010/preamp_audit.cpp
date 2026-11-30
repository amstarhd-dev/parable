#include "parable_rat.h"

#include <iomanip>
#include <iostream>

int main() {
    using namespace parable::dsp;
    std::cout << std::setprecision(17)
              << "rate,distortion,order,a0,a1,a2,a3,a4\n";
    for (float fs : {32000.f,44100.f,48000.f,96000.f})
        for (float gain : {0.f,.001f,.02f,.19f,.35f,.63f,.9f,1.f}) {
            rat_detail::Filter input,feedback;
            if (!rat_detail::preparePreamp(input,feedback,4*fs,{gain,.5f,.7f},{}))
                return 1;
            std::cout<<fs<<','<<gain<<','<<feedback.order;
            for (double z : feedback.a) std::cout<<','<<z;
            std::cout<<'\n';
        }
}
