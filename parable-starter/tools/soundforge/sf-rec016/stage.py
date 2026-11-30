"""Generate two independent changes from the byte-pinned REC015 sources."""
import argparse
import hashlib
from pathlib import Path

BASE={'behavior.cpp':'e022cbced28030a458be79fb6142ed6cafb86d951fc227ed670f24c725b7b5c8',
      'behavior.h':'6bf398aea56c648578d588c2df60be31ac8556152b73b73048e7757f0dc5d988',
      'generated/identified.h':'4042de88785354d1ea945b96b0869672e83a35cdde3e7d0a07b4d605042a7050'}
HERE=Path(__file__).resolve().parent

def one(s,a,b):
    if s.count(a)!=1:raise ValueError('Changed source anchor: '+a[:100])
    return s.replace(a,b)

def stage(frozen,out):
    for name,digest in BASE.items():
        data=(frozen/name).read_bytes()
        if hashlib.sha256(data).hexdigest()!=digest:raise ValueError('Bad pinned '+name)
        dst=out/name
        dst.parent.mkdir(exist_ok=True,parents=True)
        dst.write_bytes(data)
    h=out/'behavior.h'
    s=h.read_text().replace('template<bool Correction>', 'template<bool Correction, bool Voice=false, bool Economy=false>')
    s=one(s,'    static constexpr unsigned delay=48;','    static constexpr unsigned delay=Economy ? 52 : 48;')
    s=one(s,'#include <array>','#include <array>\n#include <type_traits>')
    s=one(s,'    Ring<taps> down_;\n    std::array<float,taps> fir_{};', '''    Ring<Economy?17:taps> down_;
    std::array<float,Economy?97:taps> fir_{};
    struct Bridge {
        Ring<8> midInput;
        Ring<97> midOutput;
    };
    struct NoBridge {};
    std::conditional_t<Economy,Bridge,NoBridge> bridge_;''')
    s=one(s,'extern template class BehavioralMuff<true>;','''extern template class BehavioralMuff<true>;
extern template class BehavioralMuff<true,true,false>;
extern template class BehavioralMuff<true,false,true>;
extern template class BehavioralMuff<true,true,true>;''')
    h.write_text(s)
    cpp=out/'behavior.cpp'
    s=cpp.read_text().replace('template<bool Correction>','template<bool Correction,bool Voice,bool Economy>')
    s=s.replace('BehavioralMuff<Correction>','BehavioralMuff<Correction,Voice,Economy>')
    s=one(s,'constexpr double pi=3.14159265358979323846264;',
          'constexpr double pi=3.14159265358979323846264;\n'+(HERE/'transport.inc').read_text())
    s=s.replace('q2[1]','(Voice ? 100e-9 : q2[1])')
    s=one(s,'''    for(unsigned i=0;i<=(taps-1)/2;++i) {
        const double n=double(i)-96,phi=2*pi*i/(taps-1);
        const double h=(n==0?.2:std::sin(.2*pi*n)/(pi*n))*(.42-.5*std::cos(phi)+.08*std::cos(2*phi));
        fir_[i]=fir_[taps-1-i]=float(h);
        sum+=(i==96?1:2)*h;
    }''','''    const unsigned size=unsigned(fir_.size());
    const unsigned center=(size-1)/2;
    const double cutoff=Economy ? .4 : .2;
    for(unsigned i=0;i<=center;++i) {
        const double n=double(i)-center,phi=2*pi*i/(size-1);
        const double h=(n==0?cutoff:std::sin(cutoff*pi*n)/(pi*n))*(.42-.5*std::cos(phi)+.08*std::cos(2*phi));
        fir_[i]=fir_[size-1-i]=float(h);
        sum+=(i==center?1:2)*h;
    }''')
    s=one(s,'    up_={};down_={};','    up_={};down_={};\n    if constexpr(Economy)bridge_={};')
    s=one(s,'    float wiper=0;','    float wiper=0;\n    float clipped=0;')
    s=one(s,'        wiper=input_.commit(input,cap+residual,input_.loaded(q4,current),current);',
          '''        wiper=input_.commit(input,cap+residual,input_.loaded(q4,current),current);
        if constexpr(Economy) {
            // Both evaluations read the same C5/C13 histories. Update only the
            // drive term, then commit the actual Q3 sample once.
            auto actual=q3;
            for(unsigned n=0;n<actual.size();++n)actual[n]+=first_.source[n]*(wiper-preliminary);
            const float diode=first_.branchCurrent(actual);
            clipped=first_.commit(wiper,second_.z[0],first_.loaded(actual,diode),diode);
        }''')
    s=one(s,'    const float clipped=first_.advanceSample(wiper,second_.z[0]);',
          '    if constexpr(!Economy||!Correction)clipped=first_.advanceSample(wiper,second_.z[0]);')
    s=one(s,'''    const auto* s=down_.read();
    const auto symmetric''','''    if constexpr(Economy) {
        const auto* s=bridge_.midOutput.read();
        float a=0,b=0,c=0,d=0;
        for(unsigned i=0;i<45;i+=5) {
            a+=(s[i]+s[96-i])*fir_[i];
            b+=(s[i+1]+s[95-i])*fir_[i+1];
            c+=(s[i+2]+s[94-i])*fir_[i+2];
            d+=(s[i+4]+s[92-i])*fir_[i+4];
        }
        return ((a+(s[45]+s[51])*fir_[45])+b)+
            ((c+(s[46]+s[50])*fir_[46])+(d+(s[47]+s[49])*fir_[47]))+s[48]*fir_[48];
    } else {
    const auto* s=down_.read();
    const auto symmetric''')
    s=one(s,'''    return ((a+symmetric(95))+b)+(c+d)+s[96]*fir_[96];
}''','''    return ((a+symmetric(95))+b)+(c+d)+s[96]*fir_[96];
    }
}''')
    s=one(s,'''    float p0=0,p1=0,p2=0,p3=0;''','''    float y=0,v1=0,v2=0,v3=0;
    if constexpr(Economy) {
        float even=0,odd=0;
        const auto evenPair=[&](unsigned i){return (s[i]+s[48-i])*fir_[2*i];};
        const auto oddPair=[&](unsigned i){return (s[i]+s[47-i])*fir_[2*i+1];};
        // In exact arithmetic the omitted Blackman-sinc taps are zero.
        for(unsigned i=0;i<20;i+=5) {
            even+=evenPair(i)+evenPair(i+1)+evenPair(i+2)+evenPair(i+3);
            odd+=oddPair(i)+oddPair(i+2)+oddPair(i+3)+oddPair(i+4);
        }
        even+=evenPair(20)+evenPair(21)+evenPair(22)+evenPair(23)+s[24]*fir_[48];
        odd+=oddPair(20)+oddPair(22)+oddPair(23);
        bridge_.midInput.push(2*even);
        const auto* mid=bridge_.midInput.read();
        down_.push(stage(mid[4]));
        bridge_.midOutput.push(halfDown(down_.read()));
        y=decimate();
        v1=stage(halfUpOdd(mid));down_.push(v1);
        bridge_.midInput.push(2*odd);
        mid=bridge_.midInput.read();
        v2=stage(mid[4]);down_.push(v2);
        bridge_.midOutput.push(halfDown(down_.read()));
        v3=stage(halfUpOdd(mid));down_.push(v3);
    } else {
    float p0=0,p1=0,p2=0,p3=0;''')
    s=one(s,'''    const float y=decimate();
    const float v1=stage(4*p1),v2=stage(4*p2),v3=stage(4*p3);''','''    y=decimate();
    v1=stage(4*p1);v2=stage(4*p2);v3=stage(4*p3);
    }''')
    s=one(s,'    down_.push(v1);down_.push(v2);down_.push(v3);',
          '    if constexpr(!Economy){down_.push(v1);down_.push(v2);down_.push(v3);}')
    s=one(s,'template class BehavioralMuff<true>;', '''template class BehavioralMuff<true>;
template class BehavioralMuff<true,true,false>;
template class BehavioralMuff<true,false,true>;
template class BehavioralMuff<true,true,true>;''')
    cpp.write_text(s)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('frozen','out'):p.add_argument(name,type=Path)
    a=p.parse_args()
    stage(a.frozen,a.out)
