"""Reuse the frozen REC009 corpus with a selectable exact oracle."""
import argparse
from pathlib import Path
from stage import one


def generate(path):
    s=path.read_text()
    s=one(s,'bool failed = false;', '''bool failed = false;
#if defined(RAT_REC010_APPROVED)
using Reference = RecoveredRat;
#else
using Reference = Rat;
#endif''')
    s=one(s,'    Rat ref;','    Reference ref;')
    s=one(s,'    Rat r;','    Reference r;')
    s=s.replace('cand.process(', 'cand.processTuned(').replace('profile.processProfile(', 'profile.processTunedProfile(')
    s=one(s,'b=c.process(x);','b=c.processTuned(x);')
    s=one(s,'    float prevA=0,prevB=0;', '''    float prevA=0,prevB=0;
    unsigned railDiff=0,slewDiff=0,safetyDiff=0;
#if defined(RAT_REC010_APPROVED)
    unsigned lastRailA=0,lastRailB=0,lastSlewA=0,lastSlewB=0;
#endif''')
    s=one(s,'        invalid +=', '''#if defined(RAT_REC010_APPROVED)
        const auto ca=ref.counters(), cb=cand.counters();
        railDiff+=(ca.rails-lastRailA)!=(cb.rails-lastRailB);
        slewDiff+=(ca.slew-lastSlewA)!=(cb.slew-lastSlewB);
        lastRailA=ca.rails; lastRailB=cb.rails; lastSlewA=ca.slew; lastSlewB=cb.slew;
        safetyDiff+=ca.resets!=cb.resets || ca.clamps!=cb.clamps || ca.containment!=cb.containment;
#endif
        invalid +=''')
    s=one(s,'              c.containment==invalid', '              safetyDiff==0 && c.containment==invalid')
    s=one(s,"    for(auto x:nodeErrors) std::cout<<','<<x;",
          "    for(auto x:nodeErrors) std::cout<<','<<x;\n    std::cout<<','<<railDiff<<','<<slewDiff<<','<<safetyDiff;")
    s=one(s,'tone_error_V,jack_error_V\\n','tone_error_V,jack_error_V,rail_diff_frames,slew_diff_frames,safety_diff_frames\\n')
    return s


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('screen',type=Path)
    p.add_argument('out',type=Path)
    a=p.parse_args()
    a.out.write_text(generate(a.screen))
