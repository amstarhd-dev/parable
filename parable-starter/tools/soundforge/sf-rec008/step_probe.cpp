#include "klon_graybox.h"
#include <algorithm>
#include <cmath>
#include <iostream>
namespace soundforge {
struct KlonFirTest {
    static void inspect() {
        KlonGraybox effect;
        KlonStructure net;
        KlonFir fir;
        effect.prepare(.5f,1,1,2);
        net.prepare(.5f,1,1);
        unsigned oDiff[6]{}, nDiff[16]{}, jDiff=0, total=0;
        for(int n=0;n<2500;++n) {
            const float x=float(2*std::cos(6.2831853071795864769*(7300*n%48000)/48000.));
            effect.processFir(x,net,fir);
            auto q=effect.s_;
            q[KlonGraybox::Guitar]=x;
            q[KlonGraybox::Diode]=q[KlonGraybox::Rail]=0;
            const auto dot=[&](auto& row) {
                float sum=0;
                for(int j=0;j<KlonGraybox::Inputs;++j) sum+=q[j]*row[j];
                return sum;
            };
            auto o=net.open(q), h=net.openCircuit(q);
            std::array<float,6> a{o.buffer,o.pre,o.upper,o.wiper,o.drive,o.post},
                                b{h.buffer,h.pre,h.upper,h.wiper,h.drive,h.post};
            for(unsigned i=0;i<a.size();++i) oDiff[i]+=a[i]!=b[i];
            const float e=dot(effect.modes_[0].response[KlonGraybox::Clip]);
            float clip=effect.lookup(effect.modes_[0],e);
            q[KlonGraybox::Diode]=(e-clip)/-effect.modes_[0].response[KlonGraybox::Clip][KlonGraybox::Diode];
            const float drive=dot(effect.modes_[0].response[KlonGraybox::Drive]);
            q[KlonGraybox::Diode]=0;
            const bool onRail=std::abs(drive)>3;
            const float rail=onRail?std::copysign(3.f,drive):0;
            if(onRail) {
                q[KlonGraybox::Rail]=rail;
                clip=effect.lookup(effect.modes_[1],dot(effect.modes_[1].response[KlonGraybox::Clip]));
            }
            const auto v=net.solve(q,o,clip,rail,onRail);
            KlonStructure::State s;
            net.advance(q,v,s);
            auto t=q;
            float j;
            if(!net.stepCircuit(t,o,clip,rail,onRail,j)) continue;
            for (unsigned i=0;i<16;++i) nDiff[i]+=s[i]!=t[i];
            jDiff+=j!=v.jack;
            ++total;
        }
        for(unsigned i=0;i<6;++i) std::cout << "open " << i << ' ' << oDiff[i]<<'\n';
        for(unsigned i=0;i<16;++i) std::cout << "step " << i << ' ' << nDiff[i]<<'\n';
        std::cout<<"jack "<<jDiff<<" valid "<<total<<'\n';
    }
};
}
int main(){soundforge::KlonFirTest::inspect();}
