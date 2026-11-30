"""Adapt the pinned REC015 gate without moving any threshold."""
import argparse
import hashlib
from pathlib import Path

def transform(old):
    if hashlib.sha256(old).hexdigest()!='498d878f0cb07033982baed062db586660c1022b5cc69bc7545d72c3fc3da6c6':raise ValueError('Unexpected validator')
    s=old.decode()
    a='using Candidate=BehavioralMuff<true>;'
    s=s.replace(a,'''#if defined(REC016_VOICE_ONLY)
using Candidate=BehavioralMuff<true,true,false>;
#elif defined(REC016_COST_ONLY)
using Candidate=BehavioralMuff<true,false,true>;
#else
using Candidate=BehavioralMuff<true,true,true>;
#endif''')
    s=s.replace('for(unsigned n=0;n<count;++n) {\n        const float x=signal(n);',
      '''constexpr unsigned advance=Candidate::delay-48;
    for(unsigned n=0;n<count+advance;++n) {
        const float x=signal(n);''')
    s=s.replace('out[0][n]=a;out[1][n]=b;', '''if(n<count)out[0][n]=a;
        if(n>=advance)out[1][n-advance]=b;''')
    return s

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('out',type=Path)
    a=p.parse_args()
    a.out.write_text(transform(a.source.read_bytes()))
