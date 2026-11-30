"""Convert the PR108 bench into a same-image A/B, preserving transport."""
from stage import one


def configure(s):
    s=one(s,'constexpr unsigned sampleRate =', 'constexpr unsigned cases = 36;\nconstexpr unsigned sampleRate =')
    s=one(s,'enum Engine { candidate=1, profiling=2, bypass=3 };',
          'enum Engine { baseline=1, candidate=2, baselineProfile=3, candidateProfile=4 };')
    s=one(s,'Engine engine = candidate;', 'Engine engine = baseline;\nunsigned completedCases, railDiff, slewDiff;')
    s=one(s,'uint32_t blocks=0, pairs=0, empty32=0, other=0;',
          'uint32_t blocks=0, pairs=0, empty32=0, other=0, total=0, invalid=0;')
    s=one(s,'Mode == profiling &&', '(Mode == baselineProfile || Mode == candidateProfile) &&')
    start=s.index('            float raw;')
    end=s.index('            const float y =',start)
    s=s[:start]+'''            float raw;
            if constexpr (Mode == candidate) raw=effect.processTuned(x);
            else if constexpr (Mode == candidateProfile)
                raw=sampled ? effect.processTunedProfile(x,timing) : effect.processTuned(x);
            else if constexpr (Mode == baselineProfile)
                raw=sampled ? effect.processProfile(x,timing) : effect.process(x);
            else raw=effect.process(x);
'''+s[end:]
    s=one(s,'        attribution.other +=', '''        attribution.total += elapsed;
        attribution.invalid += used>elapsed;
        attribution.other +=''' )
    s=one(s,'Engine mode=candidate','Engine mode=baseline')
    s=one(s,'''        case profiling: hw.StartAudio(audio<profiling>); break;
        case bypass: hw.StartAudio(audio<bypass>); break;''','''        case baseline: hw.StartAudio(audio<baseline>); break;
        case baselineProfile: hw.StartAudio(audio<baselineProfile>); break;
        case candidateProfile: hw.StartAudio(audio<candidateProfile>); break;''')
    s=one(s,'empty32_mean=%lu other_mean=%lu\\n', 'empty32_mean=%lu other_mean=%lu sampled_total_mean=%lu invalid=%lu\\n')
    s=one(s,'(unsigned long)(a.other/a.blocks));',
          '(unsigned long)(a.other/a.blocks),(unsigned long)(a.total/a.blocks),(unsigned long)a.invalid);')
    s=one(s,'    parable::dsp::Rat reference;', '    parable::dsp::RecoveredRat reference;')
    s=one(s,'        if (!reference.configure(sampleRate,{gains[g],.5f,.7f})) { ++nullMismatches; return; }',
          '        reference=presets[g];')
    s=one(s,'b=presets[g].process(x);','b=presets[g].processTuned(x);')
    s=one(s,'            if (peak>1e-5 || ratio>1e-4 || c.resets || c.clamps || c.containment) ++nullMismatches;',
          '''            const auto& a=reference.counters();
            railDiff+=a.rails!=c.rails;
            slewDiff+=a.slew!=c.slew;
            if (peak>1e-5 || ratio>1e-4 || a.resets!=c.resets ||
                a.clamps!=c.clamps || a.containment!=c.containment) ++nullMismatches;''')
    s=one(s,'null_ratio_ppm=%lu paired=%lu\\n','null_ratio_ppm=%lu paired=%lu rail_diff=%lu slew_diff=%lu\\n')
    s=one(s,'(unsigned long)paired);','(unsigned long)paired,(unsigned long)railDiff,(unsigned long)slewDiff);')
    s=one(s,'!std::strcmp(line+5,nonce) && !nullMismatches','!std::strcmp(line+5,nonce)')
    s=one(s,'        caseNumber=0;', '        caseNumber=completedCases=0;')
    s=one(s,"(line[7]=='3' || (line[7]=='1' && !nullMismatches))",
          "(line[7]=='1' || (line[7]=='2' && !nullMismatches))")
    s=one(s,'''                    if (engine == profiling) profileReport(caseNumber);
                    if (!fatal && ++caseNumber < 18)''',
          '''                    ++completedCases;
                    if (engine == baselineProfile || engine == candidateProfile) profileReport(caseNumber);
                    ++caseNumber;
                    if (nullMismatches && (caseNumber==9 || caseNumber==27)) caseNumber+=9;
                    if (!fatal && caseNumber<cases)''')
    s=one(s,'(unsigned long)(fatal ? caseNumber+1 : caseNumber)','(unsigned long)completedCases')
    return s
