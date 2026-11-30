"""Derive the Seed3 TS808 callbacks from the pinned REC004 audio transport."""
import argparse
import hashlib
from pathlib import Path

TRANSPORT = '2e71bde65a23b129c4ae7e6d334812558ae1461b7db7ebe5650a05fb60a5bf48'


def one(s, old, new):
    if s.count(old) != 1:
        raise ValueError('Pinned transport changed: ' + old[:90])
    return s.replace(old, new, 1)


def derive(source):
    if hashlib.sha256(source).hexdigest() != TRANSPORT:
        raise ValueError('Wrong PR98 transport')
    s = source.decode()
    s = one(s, '#include "klon_graybox.h"', '#include "port.h"\n#include "fixture.h"')
    s = one(s, 'constexpr unsigned sampleRate = 48000, frames = 48, blocksPerCase = 3000;',
            '''constexpr unsigned sampleRate = 48000, frames = 48, blocksPerCase = 3000;
constexpr uint32_t softStop = 380000;
using tsbench::fixtureFrames;
#include "expected.inc"''')
    s = one(s, 'constexpr float gains[]{0, .5f, .95f};', 'using tsbench::drives;')
    s = one(s, 'soundforge::KlonGraybox presets[3];', 'parable::dsp::TsPort<10> presets[3];')
    s = one(s, 'bool boardOk, counterOk, prepared, audioRunning, synthetic, fatal;',
            '''bool boardOk, counterOk, prepared, audioRunning, synthetic, fatal, wet;
unsigned targetSamples, targetFaults;
double targetPeak, targetError, targetEnergy;''')
    s = one(s, 'uint32_t blocks, maxCycles, overruns, nonfinite, frameErrors;',
            'uint32_t blocks, maxCycles, overruns, nonfinite, frameErrors, aborted, kernelPairs, plainPeak, plainBlocks;')
    s = one(s, 'uint64_t sumCycles;', 'uint64_t sumCycles, sampledKernel, sampledCallback, plainCycles;')
    s = one(s, 'void audio(', '[[gnu::optimize("O3")]] void audio(')
    s = one(s, '    if (size != frames)', '''    const bool profile = synthetic && stats.blocks % 32 == 0;
    uint32_t kernel = 0;
    if (size != frames)''')
    s = one(s, '            const float x = synthetic ? stimulus[stimulusIndex] : in[0][j] * adcVolts;',
            '''            if (DWT->CYCCNT - start >= softStop) { ++stats.aborted; break; }
            const float raw = synthetic ? stimulus[stimulusIndex] : in[0][j] * adcVolts;
            const float x = std::clamp(raw, -2.f, 2.f);''')
    s = one(s, '            if (!std::isfinite(x)) { ++stats.nonfinite; break; }',
            '            if (!std::isfinite(raw)) { ++stats.nonfinite; break; }')
    s = one(s, '            const float y = effect.process(x) * monitorScale;',
            '''            uint32_t before = 0;
            if (profile) {
                before = DWT->CYCCNT;
                asm volatile("" ::: "memory");
            }
            float output = wet ? effect.process(x) : x / adcVolts;
            if (profile) {
                asm volatile("" : "+t"(output) :: "memory");
                kernel += DWT->CYCCNT - before;
                ++stats.kernelPairs;
            }
            const float y = output * monitorScale;''')
    s = one(s, '    if (stats.nonfinite || stats.frameErrors || numerical) zero(out, size);',
            '    if (stats.aborted || stats.nonfinite || stats.frameErrors || numerical) zero(out, size);')
    s = one(s, '    stats.sumCycles += elapsed;',
            '''    stats.sumCycles += elapsed;
    if (profile) { stats.sampledKernel += kernel; stats.sampledCallback += elapsed; }
    else { stats.plainPeak=std::max(stats.plainPeak,elapsed);stats.plainCycles+=elapsed;++stats.plainBlocks; }''')
    s = one(s, '    if (stats.overruns || stats.nonfinite || stats.frameErrors || numerical ||',
            '    if (stats.aborted || stats.overruns || stats.nonfinite || stats.frameErrors || numerical ||')
    s = one(s, 'presets[selectedGain].numericalResets() != 0;',
            'wet && (presets[selectedGain].failures() || presets[selectedGain].outputClamps());')
    s = one(s, 'void start(bool test, unsigned index) {', 'void start(bool test, unsigned index, bool effect=true) {')
    s = one(s, '    synthetic = test;', '    synthetic = test; wet = test || effect;')
    s = one(s, '"containment=%lu rails=%lu in_peak_uV=%lu in_rms_uV=%lu out_peak_ppm=%lu out_rms_ppm=%lu\\n",',
            '''"containment=%lu rails=%lu in_peak_uV=%lu in_rms_uV=%lu out_peak_ppm=%lu out_rms_ppm=%lu "
         "aborted=%lu engine=%lu plain_blocks=%lu plain_peak=%lu plain_mean=%lu\\n",''')
    s = one(s, '(unsigned long)(std::sqrt(m.outputSquares/denom)*1e6f));',
            '''(unsigned long)(std::sqrt(m.outputSquares/denom)*1e6f),
         (unsigned long)m.aborted, (unsigned long)(wet?2:1), (unsigned long)m.plainBlocks,
         (unsigned long)m.plainPeak, (unsigned long)(m.plainBlocks ? m.plainCycles/m.plainBlocks : 0));
    if (test) {
        const auto groups = (m.blocks - 1) / 32 + 1;
        send("TS808_PROFILE nonce=%s index=%lu sampled=%lu pairs=%lu sampled_total_mean=%lu kernel_mean=%lu foreground=0 mode_counts=%lu max_trials=%lu slew_ticks=%lu\\n",
             nonce, (unsigned long)index, (unsigned long)groups, (unsigned long)m.kernelPairs,
             (unsigned long)(m.sampledCallback/groups), (unsigned long)(m.sampledKernel/groups),
             (unsigned long)presets[selectedGain].regionTrials(),
             (unsigned long)presets[selectedGain].maximumTrials(),
             (unsigned long)presets[selectedGain].slewSamples());
    }''')
    s = one(s, '"prep_cycles=%lu stack_bytes=%lu\\n",',
            '"prep_cycles=%lu stack_bytes=%lu target_samples=%lu target_faults=%lu target_peak_ppb=%lu target_ratio_ppm=%lu\\n",')
    s = one(s, '(unsigned long)preparationCycles, (unsigned long)preparationStack);',
            '''(unsigned long)preparationCycles, (unsigned long)preparationStack,
             (unsigned long)targetSamples, (unsigned long)targetFaults,
             (unsigned long)std::ceil(targetPeak*1e9),
             (unsigned long)std::ceil(1e6*std::sqrt(targetError/std::max(targetEnergy,1e-20))));''')
    s = one(s, '    if (!nonce[0] || fatal || !prepared || (audioRunning && synthetic)) return;',
            '''    if (!nonce[0]) return;
    if (!std::strncmp(line, "STOP ", 5) && !std::strcmp(line + 5, nonce)) {
        stop();
        send("TS808_STOP nonce=%s\\n", nonce);
        return;
    }
    if (fatal || !prepared || (audioRunning && synthetic)) return;''')
    s = one(s, '''               line[6] == ' ' && !std::strcmp(line + 7, nonce)) {
        start(false, unsigned(line[5] - '0'));
        send("KLON_LIVE nonce=%s gain_index=%c\\n", nonce, line[5]);''',
            '''               line[6] == ' ' && (line[7] == '1' || line[7] == '2') &&
               line[8] == ' ' && !std::strcmp(line + 9, nonce)) {
        start(false, unsigned(line[5] - '0'), line[7] == '2');
        send("TS808_LIVE nonce=%s gain_index=%c engine=%c\\n", nonce, line[5], line[7]);''')
    s = one(s, 'presets[selectedGain].numericalResets();', 'wet ? presets[selectedGain].failures() : 0;')
    s = one(s, 'presets[selectedGain].outputClamps();', 'wet ? presets[selectedGain].outputClamps() : 0;')
    s = one(s, 'presets[selectedGain].containment();',
            'wet ? presets[selectedGain].inputClamps() + presets[selectedGain].invalidInputs() : 0;')
    s = one(s, 'presets[selectedGain].railEngagements();', 'wet ? presets[selectedGain].railSamples() : 0;')
    s = one(s, 'if (done) fatal = m.overruns || m.nonfinite || m.frameErrors || r;',
            'if (done) fatal = m.aborted || m.overruns || m.nonfinite || m.frameErrors || r || c;')
    s = one(s, '            prepared = presets[i].prepare(gains[i], .5f, .5f, 2) && prepared;',
            '''            prepared = presets[i].prepare(sampleRate,{drives[i],.5f,.5f,false}) && prepared;
        if (prepared) for (unsigned i=0;i<3;++i) {
            auto& m=presets[i];
            std::uint32_t seed=0x50415241;
            for (unsigned n=0;n<fixtureFrames;++n) {
                const double y=m.process(tsbench::nextFixture(seed,n)), r=expected[i][n];
                const double error=y-r;
                if (!std::isfinite(y)) ++targetFaults;
                targetPeak=std::max(targetPeak,std::abs(error));
                targetError+=error*error;
                targetEnergy+=r*r;
                ++targetSamples;
            }
            targetFaults+=m.failures()+m.outputClamps();
            m.reset();
        }
        prepared = prepared && targetSamples==3*fixtureFrames && !targetFaults &&
                   targetPeak<=1e-5 && targetEnergy>0 && targetError<=1e-8*targetEnergy;''')
    return s.replace('KLON_', 'TS808_')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('transport', type=Path)
    p.add_argument('out', type=Path)
    a = p.parse_args()
    a.out.write_text(derive(a.transport.read_bytes()))
