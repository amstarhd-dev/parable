"""Extend the pinned PR98 callback/CDC shell for a single-image comparison."""
import hashlib
from pathlib import Path

from variant import one, stage

BASE = '6d7d8aa249cc2bd317a98eb1e068f51ab3fc1c4a'
# Literal changes are anchored to the audited PR98 source.
def firmware(prior, candidate, dest):
    stage(candidate, dest)
    live = (prior / 'live.cpp').read_text()
    live = one(live, 'bool boardOk, counterOk, prepared, audioRunning, synthetic, fatal;',
               '''bool boardOk, counterOk, prepared, audioRunning, synthetic, fatal;
enum Engine { bypass, baseline, fast, profile };
constexpr unsigned caseCount = 36;
Engine engine = baseline;
uint32_t fpscr, flashAcr, cacheCcr, nullMismatches, nullSamples;
struct ProfileStats {
    unsigned blocks, peak[KlonProfile::count + 2], pairs;
    uint64_t totals[KlonProfile::count + 2];
};
ProfileStats profiling;'''.replace('KlonProfile', 'soundforge::KlonProfile'))
    live = one(live, 'char transmit[600];', 'char transmit[1024];')
    live = one(live, 'void audio(', 'template<Engine Mode> void audio(')
    live = one(live, '    if (size != frames) {', '''    soundforge::KlonProfile scope;
    const bool sampled = Mode == profile && stats.blocks % 32 == 0;
    unsigned pairCost = 0;
    if (sampled) {
        for (unsigned i = 0; i < 32; ++i) {
            const auto begin = soundforge::KlonProfile::clock();
            pairCost += soundforge::KlonProfile::clock() - begin;
        }
    }
    if (size != frames) {''')
    live = one(live, '            const float y = effect.process(x) * monitorScale;',
               '''            float raw;
            if constexpr (Mode == bypass) raw = x / 8;
            else if constexpr (Mode == fast) raw = effect.processFast(x);
            else if constexpr (Mode == profile)
                raw = sampled ? effect.processProfile(x, scope) : effect.process(x);
            else raw = effect.process(x);
            const float y = raw * monitorScale;''')
    live = one(live, '    ++stats.blocks;', '''    if (sampled) {
        unsigned used = 0;
        for (unsigned i = 0; i < soundforge::KlonProfile::count; ++i) {
            profiling.totals[i] += scope.cycles[i];
            profiling.peak[i] = std::max(profiling.peak[i], scope.cycles[i]);
            used += scope.cycles[i];
        }
        const unsigned overhead = elapsed >= used ? elapsed - used : 0;
        profiling.totals[5] += overhead;
        profiling.peak[5] = std::max(profiling.peak[5], overhead);
        profiling.totals[6] += pairCost;
        profiling.peak[6] = std::max(profiling.peak[6], pairCost);
        ++profiling.blocks;
        profiling.pairs += scope.pairs;
    }
    ++stats.blocks;''')
    live = one(live, 'void start(bool test, unsigned index)', 'void start(bool test, unsigned index, Engine liveEngine = baseline)')
    live = one(live, 'selectedGain = test ? index / 3 : index;',
               '''engine = test ? Engine(index / 9) : liveEngine;
    selectedGain = test ? (index % 9) / 3 : index;''')
    live = one(live, '    stats = {};', '    stats = {};\n    profiling = {};')
    live = one(live, '    hw.StartAudio(audio);', '''    switch (engine) {
        case bypass: hw.StartAudio(audio<bypass>); break;
        case baseline: hw.StartAudio(audio<baseline>); break;
        case fast: hw.StartAudio(audio<fast>); break;
        case profile: hw.StartAudio(audio<profile>); break;
    }''')
    live = one(live, '"deadline=%lu hits=%lu nonfinite=', '"engine=%lu deadline=%lu hits=%lu nonfinite=')
    live = one(live, '(unsigned long)(m.blocks ? m.sumCycles/m.blocks : 0), (unsigned long)deadline,',
               '(unsigned long)(m.blocks ? m.sumCycles/m.blocks : 0), (unsigned long)engine, (unsigned long)deadline,')
    live = one(live, 'void command(const char* line) {', '''void profileReport(unsigned index) {
    const auto& p = profiling;
    if (!p.blocks) return;
    send("KLON_PROFILE nonce=%s index=%lu sampled=%lu pairs=%lu "
         "up_mean=%lu down_mean=%lu map_mean=%lu diode_mean=%lu rail_mean=%lu other_mean=%lu "
         "up_peak=%lu down_peak=%lu map_peak=%lu diode_peak=%lu rail_peak=%lu other_peak=%lu "
         "empty32_mean=%lu empty32_peak=%lu\\n", nonce, (unsigned long)index,
         (unsigned long)p.blocks, (unsigned long)p.pairs,
         (unsigned long)(p.totals[0]/p.blocks), (unsigned long)(p.totals[1]/p.blocks),
         (unsigned long)(p.totals[2]/p.blocks), (unsigned long)(p.totals[3]/p.blocks),
         (unsigned long)(p.totals[4]/p.blocks), (unsigned long)(p.totals[5]/p.blocks),
         (unsigned long)p.peak[0], (unsigned long)p.peak[1], (unsigned long)p.peak[2],
         (unsigned long)p.peak[3], (unsigned long)p.peak[4], (unsigned long)p.peak[5],
         (unsigned long)(p.totals[6]/p.blocks), (unsigned long)p.peak[6]);
}

void verifyNull() {
    // Prepared diagnostics before audio starts. Reuse one copied instance.
    soundforge::KlonGraybox comparison;
    for (unsigned g = 0; g < 3; ++g) {
        comparison = presets[g];
        for (unsigned n = 0; n < 6144; ++n) {
            const float t = 6.28318530718f*(n % 480)/sampleRate;
            const float x = syntheticPeaks[(n / 2048) % 3] *
                            (.65f*std::sin(700*t) + .35f*std::sin(7300*t));
            const float a = presets[g].process(x), b = comparison.processFast(x);
            if (std::memcmp(&a, &b, sizeof(a))) ++nullMismatches;
            ++nullSamples;
        }
        if (presets[g].containment() != comparison.containment() ||
            presets[g].railEngagements() != comparison.railEngagements()) ++nullMismatches;
        presets[g].reset();
    }
}

void command(const char* line) {''')
    live = one(live, '"prep_cycles=%lu stack_bytes=%lu\\n",', '''"prep_cycles=%lu stack_bytes=%lu fpscr=%lu flash_acr=%lu cache_ccr=%lu "
             "null_samples=%lu null_mismatches=%lu\\n",''')
    live = one(live, '(unsigned long)fatal, (unsigned long)preparationCycles, (unsigned long)preparationStack);',
               '''(unsigned long)fatal, (unsigned long)preparationCycles, (unsigned long)preparationStack,
             (unsigned long)fpscr, (unsigned long)flashAcr, (unsigned long)cacheCcr,
             (unsigned long)nullSamples, (unsigned long)nullMismatches);''')
    live = one(live, '''               line[6] == ' ' && !std::strcmp(line + 7, nonce)) {
        start(false, unsigned(line[5] - '0'));
        send("KLON_LIVE nonce=%s gain_index=%c\\n", nonce, line[5]);''',
               '''               line[6] == ' ' && (line[7] == '1' || line[7] == '2') &&
               line[8] == ' ' && !std::strcmp(line + 9, nonce)) {
        const Engine which = Engine(line[7] - '0');
        if (which == fast && nullMismatches) return;
        start(false, unsigned(line[5] - '0'), which);
        send("KLON_LIVE nonce=%s gain_index=%c engine=%c\\n", nonce, line[5], line[7]);''')
    live = one(live, '                    if (!fatal && ++caseNumber < 9) start(true, caseNumber);',
               '''                    if (engine == profile) profileReport(caseNumber);
                    if (!fatal) {
                        ++caseNumber;
                        if (caseNumber == 18 && nullMismatches) caseNumber = 27;
                    }
                    if (!fatal && caseNumber < caseCount) start(true, caseNumber);''')
    live = one(live, '(unsigned long)(fatal ? caseNumber+1 : caseNumber), (unsigned long)fatal);',
               '(unsigned long)((fatal ? caseNumber+1 : caseNumber) - '
               '(nullMismatches && caseNumber >= 27 ? 9 : 0)), (unsigned long)fatal);')
    live = one(live, '    hw.usb_handle.Init(daisy::UsbHandle::FS_INTERNAL);',
               '''    if (prepared) verifyNull();
    fpscr = __get_FPSCR();
    flashAcr = FLASH->ACR;
    cacheCcr = SCB->CCR;
    hw.usb_handle.Init(daisy::UsbHandle::FS_INTERNAL);''')
    (dest / 'live.cpp').write_text(live)


if __name__ == '__main__':
    import sys
    firmware(*(Path(p).resolve() for p in sys.argv[1:]))
