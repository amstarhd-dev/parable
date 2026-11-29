"""Stage the PR100 physical comparison shell with ordered and structured kernels."""
from pathlib import Path
import sys
from stage import stage


def bench(candidate, prior004, prior005, dest):
    sys.path.insert(0, str(prior005))
    import firmware
    from variant import one
    firmware.firmware(prior004, candidate, dest)
    stage(candidate, prior005, dest)
    path = dest / 'live.cpp'
    s = path.read_text()
    s = one(s, 'enum Engine { bypass, baseline, fast, profile };',
            'enum Engine { baseline=1, fast=2, profile=3, structuredProfile=4 };\n'
            'soundforge::KlonStructure networks[3];\n'
            'unsigned completedCases, nullPeakPPB, nullRatioPPM, railCountDifferences;')
    s = one(s, 'Mode == profile && stats.blocks % 32 == 0',
            '(Mode == profile || Mode == structuredProfile) && stats.blocks % 32 == 0')
    s = one(s, '''            if constexpr (Mode == bypass) raw = x / 8;
            else if constexpr (Mode == fast) raw = effect.processFast(x);
            else if constexpr (Mode == profile)
                raw = sampled ? effect.processProfile(x, scope) : effect.process(x);
            else raw = effect.process(x);''', '''            const auto& net = networks[selectedGain];
            if constexpr (Mode == fast) raw = effect.processStructured(x, net);
            else if constexpr (Mode == structuredProfile)
                raw = sampled ? effect.processStructuredProfile(x, net, scope)
                              : effect.processStructured(x, net);
            else if constexpr (Mode == profile)
                raw = sampled ? effect.processOrderedProfile(x, scope) : effect.processFast(x);
            else raw = effect.processFast(x);''')
    s = one(s, 'Engine(index / 9)', 'Engine(1 + index / 9)')
    s = one(s, 'case bypass: hw.StartAudio(audio<bypass>); break;',
            'case structuredProfile: hw.StartAudio(audio<structuredProfile>); break;')
    a, b = s.index('void verifyNull()'), s.index('void command(')
    s = s[:a] + NULL + s[b:]
    s = one(s, '"null_samples=%lu null_mismatches=%lu\\n",',
            '"null_samples=%lu null_mismatches=%lu null_peak_ppb=%lu null_ratio_ppm=%lu rail_diff=%lu\\n",')
    s = one(s, '(unsigned long)nullSamples, (unsigned long)nullMismatches);',
            '(unsigned long)nullSamples, (unsigned long)nullMismatches, (unsigned long)nullPeakPPB, '
            '(unsigned long)nullRatioPPM, (unsigned long)railCountDifferences);')
    s = one(s, '        caseNumber = 0;', '        caseNumber = completedCases = 0;')
    s = one(s, 'if (engine == profile) profileReport(caseNumber);',
            '++completedCases;\n                    '
            'if (engine == profile || engine == structuredProfile) profileReport(caseNumber);')
    s = one(s, 'if (caseNumber == 18 && nullMismatches) caseNumber = 27;',
            'if (nullMismatches && (caseNumber == 9 || caseNumber == 27)) caseNumber += 9;')
    s = one(s, '(unsigned long)((fatal ? caseNumber+1 : caseNumber) - (nullMismatches && caseNumber >= 27 ? 9 : 0)),',
            '(unsigned long)completedCases,')
    s = one(s, 'prepared = presets[i].prepare(gains[i], .5f, .5f, 2) && prepared;',
            'prepared = presets[i].prepare(gains[i], .5f, .5f, 2) &&\n'
            '                       networks[i].prepare(gains[i], .5f, .5f) && prepared;')
    path.write_text(s)


NULL = '''void verifyNull() {
    soundforge::KlonGraybox comparison;
    for (unsigned g = 0; g < 3; ++g) {
        for (unsigned level = 0; level < 3; ++level) {
            presets[g].reset();
            comparison = presets[g];
            double baseEnergy = 0, errorEnergy = 0, peak = 0;
            constexpr unsigned count = 2048;
            for (unsigned n = 0; n < count; ++n) {
                const float t = 6.28318530718f*(n % 480)/sampleRate;
                const float x = syntheticPeaks[level]*(.65f*std::sin(700*t)+.35f*std::sin(7300*t));
                const double a = presets[g].processFast(x);
                const double b = comparison.processStructured(x, networks[g]);
                const double error = a-b;
                if (!std::isfinite(error)) { ++nullMismatches; continue; }
                baseEnergy += a*a;
                errorEnergy += error*error;
                peak = std::max(peak, std::abs(error));
                ++nullSamples;
            }
            const double ratio = baseEnergy >= count*1e-14 ? std::sqrt(errorEnergy/baseEnergy) : 0;
            nullPeakPPB = std::max(nullPeakPPB, unsigned(std::min(peak*1e9, 4e9)));
            nullRatioPPM = std::max(nullRatioPPM, unsigned(std::min(ratio*1e6, 4e9)));
            if (peak > 1e-5 || ratio > 1e-4 ||
                presets[g].containment() != comparison.containment() ||
                presets[g].outputClamps() != comparison.outputClamps() ||
                presets[g].numericalResets() != comparison.numericalResets()) ++nullMismatches;
            if (presets[g].railEngagements() != comparison.railEngagements()) ++railCountDifferences;
        }
        presets[g].reset();
    }
}

'''


if __name__ == '__main__':
    bench(*(Path(x).resolve() for x in sys.argv[1:]))
