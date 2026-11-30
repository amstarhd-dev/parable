"""Stage a separate optimized path beside the hash-verified PR108 closure."""
import argparse
from pathlib import Path
import shutil

HERE=Path(__file__).resolve().parent


def one(s,old,new):
    if s.count(old)!=1:
        raise ValueError('PR108 anchor changed: '+old)
    return s.replace(old,new)


def stage(prior,out):
    out.mkdir()
    for name in ('parable_rat.cpp','parable_rat.h','rat_circuit_math.h','recovered.h','Makefile','live.cpp'):
        shutil.copyfile(prior/name,out/name)
    header=out/'recovered.h'
    s=one(header.read_text(),'    RatNodes lastNodes()', '''    float processTuned(float) noexcept;
    float processTunedProfile(float, RecoveryTiming&) noexcept;
    RatNodes lastNodes()''')
    s=one(s,'    void clear() noexcept;', '''    void prepareTuned() noexcept;
    double tunedClip(double) noexcept;
    template<bool Profile> float runTuned(float, RecoveryTiming*) noexcept;
    template<bool Profile> double tickTuned(double, RecoveryTiming*) noexcept;
    void clear() noexcept;''')
    s=one(s,'    bool prepared_ = false, symmetric_ = false;',
          '    bool prepared_ = false, symmetric_ = false;\n'
          '    double histTone_=0,histGate_=0,portIn_=0,portLoad_=0,jackGain_=0;')
    header.write_text(s)

    source=out/'parable_rat.cpp'
    t=source.read_text()
    t=one(t,'''        const auto begin = *dwt;
        const auto value = work();
        timing->cycles[name] += *dwt - begin;''','''        const auto begin = *dwt;
        asm volatile("" ::: "memory");
        const auto value = work();
        asm volatile("" :: "m"(value) : "memory");
        const auto end = *dwt;
        timing->cycles[name] += end - begin;''')
    t=one(t,'    prepared_ = true;','    prepareTuned();\n    prepared_ = true;')
    a=t.index('template<bool Profile>\n[[gnu::noinline]] double RecoveredRat::tick(')
    b=t.rindex('\n}')
    variant=t[a:b].replace('RecoveredRat::tick(','RecoveredRat::tickTuned(')
    variant=variant.replace('RecoveredRat::run(','RecoveredRat::runTuned(')
    variant=variant.replace('RecoveredRat::process(','RecoveredRat::processTuned(')
    variant=variant.replace('RecoveredRat::processProfile(','RecoveredRat::processTunedProfile(')
    variant=variant.replace('tick<Profile>','tickTuned<Profile>').replace('run<','runTuned<')
    variant=one(variant,'        return r.gain_.process(r.input_.process(input));',
'''#if defined(RAT_REC010_ORDERED)
        const double pre=ordered<2>(r.input_,input);
        return r.gain_.order==4 ? ordered<4>(r.gain_,pre) : r.gain_.process(pre);
#else
        return r.gain_.process(r.input_.process(input));
#endif''')
    variant=one(variant,'        return coupledClip(opamp);','        return tunedClip(opamp);')
    variant=one(variant,'        return decimate(storage_.fir_.data(),down_.current(),symmetric_);',
'''#if defined(RAT_REC010_MIXED)
        return mixedDecimate(storage_.fir_.data(),down_.current(),symmetric_);
#else
        return decimate(storage_.fir_.data(),down_.current(),symmetric_);
#endif''')
    source.write_text(t+(HERE/'tuned.inc').read_text()+'\nnamespace parable::dsp {\n'+variant+'\n}\n')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('pr108_build',type=Path)
    p.add_argument('out',type=Path)
    a=p.parse_args()
    stage(a.pr108_build,a.out)
