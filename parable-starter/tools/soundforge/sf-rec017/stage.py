"""Stage only the rate and loaded-map experiment from the exact REC016 closure."""
import argparse
import hashlib
from pathlib import Path

PINS={'behavior.cpp':'12668f5575599b5edcf1384ee3211b621557955ce0d2f1f8f39540bbf186ea19',
      'behavior.h':'ea8d2d2293327c90a3a59f3e69c9504139d48d75dbdc8f993d4683f62bfdf67a',
      'generated/identified.h':'4042de88785354d1ea945b96b0869672e83a35cdde3e7d0a07b4d605042a7050'}
HERE=Path(__file__).resolve().parent

def one(text,old,new):
    if text.count(old)!=1:raise ValueError('Changed source anchor '+old[:90])
    return text.replace(old,new)

def stage(src,out):
    for name,sha in PINS.items():
        b=(src/name).read_bytes()
        if hashlib.sha256(b).hexdigest()!=sha:raise ValueError('Wrong frozen '+name)
        target=out/name
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(b)
    h=out/'behavior.h'
    s=h.read_text()
    s=s.replace('bool Economy=false>','bool Economy=false, unsigned RateMode=0>')
    s=one(s,'delay=Economy ? 52 : 48;', 'delay=RateMode==3 ? 50 : Economy && !RateMode ? 52 : 48;')
    s=one(s,'        float branchCurrent(const std::array<float,N>& n) const noexcept;',
       '''        float branchCurrent(const std::array<float,N>& n,bool commit=false) noexcept;
        struct AA {
            std::array<float,mapSize> area{};
            float previous=0,value=0,integral=0;
        };
        std::conditional_t<(RateMode==2&&(Q==1||Q==2)),AA,NoState> aa;''')
    s=one(s,'    template<unsigned N,unsigned K,unsigned Q>','    struct NoState {};\n    template<unsigned N,unsigned K,unsigned Q>')
    s=one(s,'        void clear() noexcept {z={};diodeState=0;}',
      '''        void clear() noexcept {
            z={};diodeState=0;
            if constexpr(RateMode==2&&clipped) {
                aa.previous=0;aa.value=0;aa.integral=0;
            }
        }''')
    s=one(s,'    float stage(float) noexcept;',
          '    float stage(float) noexcept;\n    float splitStage(float) noexcept;')
    s=one(s,'Ring<Economy?17:taps> down_;','Ring<RateMode?97:Economy?17:taps> down_;')
    s=one(s,'std::conditional_t<Economy,Bridge,NoBridge> bridge_;',
          'std::conditional_t<Economy&&!RateMode,Bridge,NoBridge> bridge_;')
    s=one(s,'extern template class BehavioralMuff<true,true,true>;',
      '''extern template class BehavioralMuff<true,true,true>;
extern template class BehavioralMuff<true,true,true,1>;
extern template class BehavioralMuff<true,true,true,2>;
extern template class BehavioralMuff<true,true,true,3>;''')
    s=one(s,'    struct NoBridge {};', '''    struct NoBridge {};
    struct Split {
        float last=0,older=0,c3=0,advance=0;
        Ring<17> tone;
    };
    std::conditional_t<RateMode==3,Split,NoState> split_;''')
    h.write_text(s)
    p=out/'behavior.cpp'
    s=p.read_text().replace('template<bool Correction,bool Voice,bool Economy>','template<bool Correction,bool Voice,bool Economy,unsigned RateMode>').replace(
                   'BehavioralMuff<Correction,Voice,Economy>','BehavioralMuff<Correction,Voice,Economy,RateMode>')
    s=one(s,'constexpr double stepRate=192000.,companion=2*stepRate,forwardBeta=300;',
          'constexpr double forwardBeta=300;')
    s=one(s,'    std::array<double,K> g{};',
          '    constexpr double companion=RateMode==3 ? ((Q==1||Q==2)?384000.:192000.) : (RateMode?192000.:384000.);\n    std::array<double,K> g{};')
    s=one(s,'    const double sustain=p.sustain,tone=p.tone,volume=p.volume;',
          '    constexpr double companion=RateMode ? 192000. : 384000.;\n    const double sustain=p.sustain,tone=p.tone,volume=p.volume;')
    s=one(s,'        capPortConductance=float(conductance);', '''        capPortConductance=float(conductance);
        if constexpr(RateMode==2) {
            aa.area[0]=0;
            for(unsigned j=1;j<mapSize;++j)
                aa.area[j]=aa.area[j-1]+(table[j-1]+table[j])*(j<=256 ? 1.f/512 : 1.f/16);
        }''')
    s=one(s,'::branchCurrent(const std::array<float,N>& n) const noexcept {','::branchCurrent(const std::array<float,N>& n,bool commit) noexcept {')
    s=one(s,'''        const float voltage=std::copysign(lookup(table,index),demand);
        return capPortConductance*(demand-voltage);''',(HERE/'aa.inc').read_text().rstrip())
    s=one(s,'    const float current=branchCurrent(n);','    const float current=branchCurrent(n,true);')
    s=one(s,'const float diode=first_.branchCurrent(actual);','const float diode=first_.branchCurrent(actual,true);')
    s=one(s,'    const auto& color=fit::tone;', '''    const auto& color=fit::tone;
    if constexpr(RateMode==3)
        split_.advance=float(2/(1+384000.*color[0]*color[1]));''')
    s=one(s,'    if constexpr(Economy)bridge_={};', '''    if constexpr(Economy&&!RateMode)bridge_={};
    if constexpr(RateMode==3) {
        const float advance=split_.advance;
        split_={};
        split_.advance=advance;
    }''')
    processor='template<bool Correction,bool Voice,bool Economy,unsigned RateMode>\nfloat BehavioralMuff<Correction,Voice,Economy,RateMode>::'
    split=processor+'splitStage(float input) noexcept {\n'
    split+='    if constexpr(RateMode==3) {\n'
    split+='\n'.join('    '+line if line else '' for line in (HERE/'split.inc').read_text().splitlines())
    split+='\n    } else {\n        return input;\n    }\n}\n\n'
    s=one(s,processor+'stage(float input) noexcept {',split+processor+'stage(float input) noexcept {\n'
          '    if constexpr(RateMode==3) return splitStage(input);')
    s=one(s,'    if constexpr(Economy) {\n        const auto* s=bridge_.midOutput.read();',
       '''    if constexpr(Economy) {
        const auto* s=RateMode ? down_.read() : midRead();''')
    # if constexpr keeps absent bridge state out of lower-rate specializations.
    s=one(s,'        const auto* s=RateMode ? down_.read() : midRead();',
       '''        const float* s=nullptr;
        if constexpr(RateMode)s=down_.read();
        else s=bridge_.midOutput.read();''')
    s=one(s,'        bridge_.midInput.push(2*even);','''        if constexpr(RateMode) {
            down_.push(stage(2*even));
            y=decimate();
            v1=stage(2*odd);
            down_.push(v1);
        } else {
        bridge_.midInput.push(2*even);''')
    s=one(s,'        v3=stage(halfUpOdd(mid));down_.push(v3);',
          '        v3=stage(halfUpOdd(mid));down_.push(v3);\n        }')
    s=one(s,'template class BehavioralMuff<true,true,true>;',
       '''template class BehavioralMuff<true,true,true>;
template class BehavioralMuff<true,true,true,1>;
template class BehavioralMuff<true,true,true,2>;
#if defined(REC017_CORRECTION)
template class BehavioralMuff<true,true,true,3>;
#endif''')
    s=s.replace('n,bool commit) noexcept','n,[[maybe_unused]] bool commit) noexcept')
    p.write_text(s)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for k in ('src','out'):parser.add_argument(k,type=Path)
    a=parser.parse_args();stage(a.src,a.out)
