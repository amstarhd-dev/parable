"""Stage the proven PR98 transport and replace only the effect/schedule."""
import hashlib


def one(s, old, new):
    if s.count(old) != 1:
        raise ValueError('Baseline anchor changed: ' + old)
    return s.replace(old, new)


def generate(path):
    blob = path.read_bytes()
    if hashlib.sha256(blob).hexdigest() != '2e71bde65a23b129c4ae7e6d334812558ae1461b7db7ebe5650a05fb60a5bf48':
        raise ValueError('Wrong PR98 audio/CDC source')
    s = blob.decode().replace('KLON_', 'RAT_').replace('#include "klon_graybox.h"', '#include "recovered.h"')
    s = one(s, 'constexpr float gains[]{0, .5f, .95f};', 'constexpr float gains[]{.02f, .35f, .9f};')
    s = one(s, 'soundforge::KlonGraybox presets[3];', '''parable::dsp::RecoveredRat presets[3];
using parable::dsp::RecoveryTiming;
enum Engine { candidate=1, profiling=2, bypass=3 };
Engine engine = candidate;
unsigned nullSamples, nullMismatches, nullPeakPPB, nullRatioPPM, paired;
struct Attribution {
    uint32_t sum[RecoveryTiming::count]{}, peak[RecoveryTiming::count]{};
    uint32_t blocks=0, pairs=0, empty32=0, other=0;
};
Attribution attribution;''')
    s = one(s, 'void audio(', 'template<Engine Mode> void audio(')
    s = one(s, '    if (size != frames) {', '''    const bool sampled = Mode == profiling && stats.blocks % 32 == 0;
    RecoveryTiming timing;
    uint32_t empty = 0;
    if (sampled) for (unsigned i=0; i<32; ++i) {
        const auto before = DWT->CYCCNT;
        empty += DWT->CYCCNT-before;
    }
    if (size != frames) {''')
    s = one(s, '            const float y = effect.process(x) * monitorScale;', '''            float raw;
            if constexpr (Mode == bypass) raw = x/4.f;
            else if constexpr (Mode == profiling)
                raw = sampled ? effect.processProfile(x,timing) : effect.process(x);
            else raw = effect.process(x);
            const float y = raw * monitorScale;''')
    s = one(s, 'presets[selectedGain].numericalResets()', 'presets[selectedGain].counters().resets')         if s.count('presets[selectedGain].numericalResets()') == 1 else s.replace(
            'presets[selectedGain].numericalResets()', 'presets[selectedGain].counters().resets')
    s = s.replace('presets[selectedGain].outputClamps()', 'presets[selectedGain].counters().clamps')
    s = s.replace('presets[selectedGain].containment()', 'presets[selectedGain].counters().containment')
    s = s.replace('presets[selectedGain].railEngagements()', 'presets[selectedGain].counters().rails')
    s = one(s, '    ++stats.blocks;', '''    if (sampled) {
        uint32_t used=0;
        for (unsigned i=0;i<RecoveryTiming::count;++i) {
            attribution.sum[i] += timing.cycles[i];
            attribution.peak[i] = std::max(attribution.peak[i],timing.cycles[i]);
            used += timing.cycles[i];
        }
        ++attribution.blocks;
        attribution.pairs += timing.pairs;
        attribution.empty32 += empty;
        attribution.other += elapsed >= used ? elapsed-used : 0;
    }
    ++stats.blocks;''')
    s = one(s, 'void start(bool test, unsigned index)', 'void start(bool test, unsigned index, Engine mode=candidate)')
    s = one(s, '    selectedGain = test ? index / 3 : index;',
            '''    selectedGain = test ? (index % 9) / 3 : index;
    engine = test ? Engine(1+index/9) : mode;
    attribution = {};''')
    s = one(s, '    hw.StartAudio(audio);', '''    switch (engine) {
        case candidate: hw.StartAudio(audio<candidate>); break;
        case profiling: hw.StartAudio(audio<profiling>); break;
        case bypass: hw.StartAudio(audio<bypass>); break;
    }''')
    s = one(s, 'gain_index=%lu blocks=', 'gain_index=%lu engine=%lu blocks=')
    s = one(s, 'resets=%lu clamps=%lu "', 'resets=%lu clamps=%lu slew=%lu "')
    s = one(s, '(unsigned long)gain,', '(unsigned long)gain, (unsigned long)engine,')
    s = one(s, '(unsigned long)resets, (unsigned long)clips,',
            '(unsigned long)resets, (unsigned long)clips, (unsigned long)presets[gain].counters().slew,')
    s = one(s, 'void command(const char* line)', REPORTS + '\nvoid command(const char* line)')
    s = one(s, '"prep_cycles=%lu stack_bytes=%lu\\n",',
            '"prep_cycles=%lu stack_bytes=%lu null_samples=%lu null_mismatches=%lu null_peak_ppb=%lu null_ratio_ppm=%lu paired=%lu\\n",')
    s = one(s, '(unsigned long)fatal, (unsigned long)preparationCycles, (unsigned long)preparationStack);',
            '''(unsigned long)fatal, (unsigned long)preparationCycles, (unsigned long)preparationStack,
             (unsigned long)nullSamples, (unsigned long)nullMismatches, (unsigned long)nullPeakPPB,
             (unsigned long)nullRatioPPM, (unsigned long)paired);''')
    a = s.index('    if (!std::strncmp(line, "DIAG ')
    b = s.index('\n}\n', a)
    s = s[:a] + '''    if (!std::strncmp(line, "DIAG ", 5) && !std::strcmp(line+5,nonce) && !nullMismatches) {
        caseNumber=0;
        start(true,caseNumber);
    } else if (!std::strncmp(line,"LIVE ",5) && std::strlen(line)==41 &&
               line[5]>='0' && line[5]<='2' && line[6]==' ' && line[8]==' ' &&
               !std::strcmp(line+9,nonce) &&
               (line[7]=='3' || (line[7]=='1' && !nullMismatches))) {
        start(false,unsigned(line[5]-'0'),Engine(line[7]-'0'));
        send("RAT_LIVE nonce=%s gain_index=%c engine=%c\\n",nonce,line[5],line[7]);
    }''' + s[b:]
    s = one(s, '                    if (!fatal && ++caseNumber < 9)', '''                    if (engine == profiling) profileReport(caseNumber);
                    if (!fatal && ++caseNumber < 18)''')
    s = one(s, '            prepared = presets[i].prepare(gains[i], .5f, .5f, 2) && prepared;',
            '            prepared = presets[i].configure(sampleRate,{gains[i],.5f,.7f}) && prepared;\n'
            '#if defined(RAT_RECOVERY_PAIR)\n'
            '        paired = prepared && presets[0].symmetric() && presets[1].symmetric() && presets[2].symmetric();\n'
            '#endif\n'
            '        if (prepared) verifyNull();')
    return s


REPORTS = r'''
void profileReport(unsigned index) {
    const auto& a=attribution;
    if (!a.blocks) return;
    send("RAT_PROFILE nonce=%s index=%lu sampled=%lu pairs=%lu "
         "up_mean=%lu preamp_mean=%lu clip_mean=%lu down_mean=%lu "
         "up_peak=%lu preamp_peak=%lu clip_peak=%lu down_peak=%lu "
         "empty32_mean=%lu other_mean=%lu\n",nonce,(unsigned long)index,
         (unsigned long)a.blocks,(unsigned long)a.pairs,
         (unsigned long)(a.sum[0]/a.blocks),(unsigned long)(a.sum[1]/a.blocks),
         (unsigned long)(a.sum[2]/a.blocks),(unsigned long)(a.sum[3]/a.blocks),
         (unsigned long)a.peak[0],(unsigned long)a.peak[1],(unsigned long)a.peak[2],
         (unsigned long)a.peak[3],(unsigned long)(a.empty32/a.blocks),
         (unsigned long)(a.other/a.blocks));
}

void verifyNull() {
    // Foreground preparation. The archived reference never runs in a callback.
    parable::dsp::Rat reference;
    for (unsigned g=0;g<3;++g) {
        if (!reference.configure(sampleRate,{gains[g],.5f,.7f})) { ++nullMismatches; return; }
        for (float level : syntheticPeaks) {
            reference.reset();
            presets[g].reset();
            double peak=0, errorEnergy=0, refEnergy=0;
            constexpr unsigned count=2048;
            for (unsigned n=0;n<count;++n) {
                const float t=6.28318530718f*(n%480)/sampleRate;
                const float x=level*(.65f*std::sin(700*t)+.35f*std::sin(7300*t));
                const double a=reference.process(x), b=presets[g].process(x);
                const double e=std::abs(a-b);
                if (!std::isfinite(e)) { ++nullMismatches; continue; }
                peak=std::max(peak,e);
                errorEnergy+=e*e;
                refEnergy+=a*a;
                ++nullSamples;
            }
            const double ratio=refEnergy>=count*1e-14 ? std::sqrt(errorEnergy/refEnergy) : 0;
            nullPeakPPB=std::max(nullPeakPPB,unsigned(std::min(peak*1e9,4e9)));
            nullRatioPPM=std::max(nullRatioPPM,unsigned(std::min(ratio*1e6,4e9)));
            const auto& c=presets[g].counters();
            if (peak>1e-5 || ratio>1e-4 || c.resets || c.clamps || c.containment) ++nullMismatches;
        }
        presets[g].reset();
    }
}
'''
