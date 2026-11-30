"""Apply the frozen original and prospective approved-reference gates."""
import argparse
import hashlib
from pathlib import Path
from stage import one

def make(src,out):
    b=src.read_bytes()
    if hashlib.sha256(b).hexdigest()!='498d878f0cb07033982baed062db586660c1022b5cc69bc7545d72c3fc3da6c6':raise ValueError('Wrong frozen screen')
    s=b.decode()
    s=one(s,'using Candidate=BehavioralMuff<true>;','''#ifndef REC017_MODE
#define REC017_MODE 2
#endif
using Candidate=BehavioralMuff<true,true,true,REC017_MODE>;
#if defined(REC017_APPROVED)
struct Reference {
    BehavioralMuff<true,true,true> model;
    bool prepare(unsigned,MuffConfig p){return model.prepare(p);}
    float process(float x){return model.process(x);}
    unsigned failures()const{return model.counts().resets;}
    unsigned outputClamps()const{return model.counts().clamps;}
};
constexpr unsigned referenceDelay=52;
constexpr double h1dB=1.25, h1deg=15, strongLimit=4, rmsLimit=1.25;
#else
using Reference=Muff;
constexpr unsigned referenceDelay=48;
constexpr double h1dB=2, h1deg=20, strongLimit=6, rmsLimit=2;
#endif''')
    s=one(s,'void prepare(Muff& m,MuffConfig p)', 'void prepare(Reference& m,MuffConfig p)')
    s=one(s,'    Muff r;', '    Reference r;')
    s=one(s,'for(unsigned n=0;n<count;++n) {\n        const float x=signal(n);','constexpr auto d=Candidate::delay;\n    constexpr unsigned pad=d>referenceDelay?d-referenceDelay:referenceDelay-d;\n    constexpr unsigned referenceSkip=d<referenceDelay?pad:0, candidateSkip=d>referenceDelay?pad:0;\n    for(unsigned n=0;n<count+pad;++n) {\n        const float x=signal(n);')
    s=one(s,'out[0][n]=a;out[1][n]=b;', '''if(n>=referenceSkip && n-referenceSkip<count)out[0][n-referenceSkip]=a;
        if(n>=candidateSkip && n-candidateSkip<count)out[1][n-candidateSkip]=b;''')
    for a,b in [('std::abs(amp)<=2','std::abs(amp)<=h1dB'),('std::abs(delta)<=2','std::abs(delta)<=h1dB'),
                ('std::abs(angle)<=20','std::abs(angle)<=h1deg'),('strong<=6','strong<=strongLimit'),('std::abs(c-r)<=2','std::abs(c-r)<=rmsLimit')]:
        s=s.replace(a,b)
    out.write_text(s)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('src','out'):p.add_argument(k,type=Path)
    a=p.parse_args();make(a.src,a.out)
