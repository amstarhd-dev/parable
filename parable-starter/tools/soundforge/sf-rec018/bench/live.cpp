#include "daisy_seed.h"
#include "usbd_core.h"
#include "usbd_cdc.h"
#include "fixture.h"
#include "identity.h"
#include "model.h"

#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdio>
#include <cstring>

extern "C" USBD_HandleTypeDef hUsbDeviceFS;
extern "C" char _estack, _edtcmram_bss;

namespace {
using namespace capbench;
constexpr unsigned sampleRate = 48000, frames = 48, blocksPerCase = 3000;
constexpr unsigned preferred = 96000, wetLimit = 158400, softStop = 380000;
constexpr unsigned syntheticLength = 4800;
constexpr float monitorGain = .25f;
#include "expected.inc"

daisy::DaisySeed hw;
float stimulus[syntheticLength];
unsigned coreHz, deadline, preparationCycles, preparationStack;
unsigned targetSamples, targetFaults, trialPeak;
double targetPeak, targetError, targetEnergy;
bool boardOk, counterOk, prepared, audioRunning, synthetic, fatal, liveGate;
unsigned caseNumber, stimulusIndex, engine;
unsigned selectedGain = 1;
std::atomic<unsigned> requestedGain{1};
std::atomic<bool> finished{false};
static_assert(std::atomic<unsigned>::is_always_lock_free);
static_assert(std::atomic<bool>::is_always_lock_free);

struct Stats {
    unsigned blocks, peak, overruns, nonfinite, frameErrors, aborted, containment;
    float inputPeak, outputPeak, inputSquares, outputSquares;
    uint64_t sumCycles;
};
Stats stats{};
constexpr unsigned rxSize = 128;
volatile unsigned rxWrite = 0, rxRead = 0;
volatile bool rxOverflow = false;
char rx[rxSize], nonce[33]{}, transmit[600];

void zero(daisy::AudioHandle::OutputBuffer out, size_t count) {
    for (size_t n = 0; n < count; ++n) out[0][n] = out[1][n] = 0;
}

[[gnu::optimize("O3")]] void audio(daisy::AudioHandle::InputBuffer in,
                                   daisy::AudioHandle::OutputBuffer out, size_t count) {
    const uint32_t start = DWT->CYCCNT;
    if (finished.load(std::memory_order_relaxed)) {
        zero(out,count);
        return;
    }
    if (count != frames) {
        ++stats.frameErrors;
    } else {
        if (!synthetic) {
            const unsigned next = requestedGain.load(std::memory_order_relaxed);
            if (next != selectedGain) {
                selectedGain = next;
                loc_register(liveRegister[next]);
            }
        }
        for (size_t n = 0; n < count; ++n) {
            if (DWT->CYCCNT - start >= softStop) { ++stats.aborted; break; }
            const float x = synthetic ? stimulus[stimulusIndex] : in[0][n];
            if (synthetic && ++stimulusIndex == syntheticLength) stimulusIndex = 0;
            if (!std::isfinite(x)) { ++stats.nonfinite; break; }
            const float y = engine == 1 ? std::clamp(x,-1.f,1.f) : loc_process(x);
            if (!std::isfinite(y)) { ++stats.nonfinite; break; }
            if (std::abs(y)>1) { ++stats.containment; break; }
            stats.inputPeak = std::max(stats.inputPeak,std::abs(x));
            stats.outputPeak = std::max(stats.outputPeak,std::abs(y));
            stats.inputSquares += x*x;
            stats.outputSquares += y*y;
            out[0][n] = out[1][n] = synthetic ? 0.f : y*monitorGain;
        }
    }
    __DSB();
    const unsigned elapsed = unsigned(DWT->CYCCNT-start);
    stats.peak = std::max(stats.peak,elapsed);
    stats.sumCycles += elapsed;
    if (elapsed >= deadline) ++stats.overruns;
    ++stats.blocks;
    const bool fault = stats.aborted || stats.overruns || stats.nonfinite ||
                       stats.frameErrors || stats.containment;
    const bool liveOverBudget = !synthetic && engine != 1 && elapsed > wetLimit;
    if (fault || liveOverBudget) {
        if (liveOverBudget) ++stats.aborted;
        zero(out,count);
    }
    if (fault || liveOverBudget || (synthetic && stats.blocks >= blocksPerCase))
        finished.store(true,std::memory_order_release);
}

void receive(uint8_t* bytes, uint32_t* length) {
    for (unsigned i = 0; i < *length; ++i) {
        const unsigned next = (rxWrite+1)%rxSize;
        if (next==rxRead) { rxOverflow=true; break; }
        rx[rxWrite]=char(bytes[i]);
        rxWrite=next;
    }
}

bool txIdle() {
    return hUsbDeviceFS.dev_state==USBD_STATE_CONFIGURED && hUsbDeviceFS.pClassData &&
           !static_cast<const USBD_CDC_HandleTypeDef*>(hUsbDeviceFS.pClassData)->TxState;
}
template<class... Args>
void send(const char* format, Args... args) {
    const auto start=HAL_GetTick();
    while (!txIdle() && HAL_GetTick()-start<500) hw.DelayMs(1);
    if (!txIdle()) return;
    const int n=std::snprintf(transmit,sizeof(transmit),format,args...);
    const auto mask=__get_PRIMASK();
    __disable_irq();
    if (n>0 && size_t(n)<sizeof(transmit) && txIdle())
        hw.usb_handle.TransmitInternal(reinterpret_cast<uint8_t*>(transmit),size_t(n));
    __set_PRIMASK(mask);
}

void stop() {
    if (audioRunning) hw.StopAudio();
    audioRunning=false;
}

void start(bool test,unsigned index,unsigned mode) {
    stop();
    if (fatal || !prepared) return;
    synthetic=test;
    engine=mode;
    selectedGain=test ? index/3 : index;
    requestedGain.store(selectedGain,std::memory_order_relaxed);
    stimulusIndex=0;
    if (test) {
        constexpr float pi2=6.28318530718f;
        for (unsigned n=0; n<syntheticLength; ++n) {
            const float t=float(n)/sampleRate;
            const float contour=n<1920 ? 1.f : n<2880 ? 0.f : .035f;
            const float signal=.59f*std::sin(pi2*170*t)+.34f*std::sin(pi2*4340*t)+.07f*std::sin(pi2*7300*t);
            stimulus[n]=peaks[index%3]*contour*signal;
        }
    }
    loc_prepare(test ? calibrationRegister[selectedGain] : liveRegister[selectedGain],engine==3);
    stats={};
    finished.store(false,std::memory_order_relaxed);
    hw.StartAudio(audio);
    audioRunning=true;
}

void report(const Stats& s, bool test, unsigned index, unsigned gain) {
    const float samples=s.blocks ? float(s.blocks)*frames : 1.f;
    send("LOC_ROW nonce=%s mode=%s index=%u gain_index=%u engine=%u blocks=%u peak=%u mean=%u "
         "deadline=%u hits=%u nonfinite=%u frame_errors=%u aborted=%u containment=%u "
         "in_peak_ppm=%u in_rms_ppm=%u raw_peak_ppm=%u raw_rms_ppm=%u plain_blocks=%u\n",
         nonce,test ? "diag" : "live",index,gain,engine,s.blocks,s.peak,
         unsigned(s.blocks ? s.sumCycles/s.blocks : 0),deadline,s.overruns,s.nonfinite,
         s.frameErrors,s.aborted,s.containment,unsigned(s.inputPeak*1e6f),
         unsigned(std::sqrt(s.inputSquares/samples)*1e6f),unsigned(s.outputPeak*1e6f),
         unsigned(std::sqrt(s.outputSquares/samples)*1e6f),s.blocks);
}

void command(const char* line) {
    if (!std::strncmp(line,"HELLO ",6) && std::strlen(line+6)==32 &&
        std::strspn(line+6,"0123456789abcdef")==32) {
        std::memcpy(nonce,line+6,33);
        const auto* uid=reinterpret_cast<const uint32_t*>(UID_BASE);
        send("LOC_ID nonce=%s build=%s candidate=%s uid=%08lx%08lx%08lx chip=%lu flash_kib=%u "
             "seed3=%u core=%u rate=%u frames=%u counter=%u deadline=%u ready=%u fatal=%u "
             "prep_cycles=%u stack_bytes=%u target_samples=%u target_faults=%u target_peak_ppb=%u target_ratio_ppm=%u\n",
             nonce,BUILD_ID,CANDIDATE_REV,(unsigned long)uid[0],(unsigned long)uid[1],(unsigned long)uid[2],
             (unsigned long)DBGMCU->IDCODE,unsigned(*reinterpret_cast<const uint16_t*>(FLASHSIZE_BASE)),
             unsigned(boardOk),coreHz,unsigned(hw.AudioSampleRate()),unsigned(hw.AudioBlockSize()),
             unsigned(counterOk),deadline,unsigned(prepared),unsigned(fatal),preparationCycles,preparationStack,
             targetSamples,targetFaults,unsigned(std::ceil(targetPeak*1e9)),
             unsigned(std::ceil(1e6*std::sqrt(targetError/std::max(targetEnergy,1e-20)))));
        return;
    }
    if (!nonce[0]) return;
    if (!std::strncmp(line,"STOP ",5) && !std::strcmp(line+5,nonce)) {
        const bool wasDiagnostic=audioRunning && synthetic;
        stop();
        if (wasDiagnostic) liveGate=false;
        send("LOC_STOP nonce=%s\n",nonce);
        return;
    }
    if (fatal || !prepared || (audioRunning && synthetic)) return;
    if (!std::strncmp(line,"DIAG ",5) && !std::strcmp(line+5,nonce)) {
        caseNumber=0;
        trialPeak=0;
        liveGate=false;
        start(true,caseNumber,2);
    } else if (!std::strncmp(line,"LIVE ",5) && line[5]>='0' && line[5]<='2' &&
               line[6]==' ' && line[7]>='1' && line[7]<='3' && line[8]==' ' &&
               !std::strcmp(line+9,nonce)) {
        const unsigned gain=unsigned(line[5]-'0'), mode=unsigned(line[7]-'0');
        if (!liveGate) return;
        if (audioRunning && !finished.load(std::memory_order_acquire) && mode==engine)
            requestedGain.store(gain,std::memory_order_relaxed);
        else if (!audioRunning)
            start(false,gain,mode);
        else if (!finished.load(std::memory_order_acquire))
            start(false,gain,mode);
        else return;
        send("LOC_LIVE nonce=%s gain_index=%u engine=%u\n",nonce,gain,mode);
    }
}

void mainLoop() {
    hw.usb_handle.SetReceiveCallback(receive,daisy::UsbHandle::FS_INTERNAL);
    char line[96]{};
    unsigned length=0;
    uint32_t lastReport=HAL_GetTick();
    for (;;) {
        if (rxOverflow) {
            const auto mask=__get_PRIMASK();
            __disable_irq();
            rxRead=rxWrite;
            rxOverflow=false;
            __set_PRIMASK(mask);
            length=sizeof(line);
        }
        while (rxRead!=rxWrite) {
            const char c=rx[rxRead];
            rxRead=(rxRead+1)%rxSize;
            if (c=='\n') {
                if (length<sizeof(line)) { line[length]=0; command(line); }
                length=0;
            } else if (length<sizeof(line)) line[length++]=c;
        }
        if (audioRunning) {
            const bool done=finished.load(std::memory_order_acquire);
            if (done || (!synthetic && HAL_GetTick()-lastReport>=1000)) {
                if (done) stop();
                const auto mask=__get_PRIMASK();
                __disable_irq();
                const auto s=stats;
                const unsigned gain=selectedGain;
                if (!synthetic) stats={};
                __set_PRIMASK(mask);
                fatal=fatal || s.aborted || s.overruns || s.nonfinite || s.frameErrors || s.containment;
                report(s,synthetic,synthetic ? caseNumber : gain,gain);
                lastReport=HAL_GetTick();
                if (done && synthetic) {
                    trialPeak=std::max(trialPeak,s.peak);
                    const unsigned rows=++caseNumber;
                    if (!fatal && rows<9) start(true,rows,rows>=6 ? 3 : 2);
                    else {
                        liveGate=!fatal && rows==9 && trialPeak>0 && trialPeak<=wetLimit;
                        send("LOC_END nonce=%s rows=%u fatal=%u preferred=%u wet=%u\n",
                             nonce,rows,unsigned(fatal),unsigned(trialPeak<=preferred),unsigned(liveGate));
                    }
                }
                if (fatal) liveGate=false;
            }
        }
        hw.SetLed(!fatal && audioRunning && !synthetic);
        hw.DelayMs(1);
    }
}
}

int main() {
    hw.Init(true);
    hw.SetAudioSampleRate(daisy::SaiHandle::Config::SampleRate::SAI_48KHZ);
    hw.SetAudioBlockSize(frames);
    SystemCoreClockUpdate();
    coreHz=SystemCoreClock;
    boardOk=hw.CheckBoardVersion()==daisy::DaisySeed::BoardVersion::DAISY_SEED_3;
    CoreDebug->DEMCR|=CoreDebug_DEMCR_TRCENA_Msk;
    DWT->LAR=0xC5ACCE55;
    DWT->CYCCNT=0;
    DWT->CTRL|=DWT_CTRL_CYCCNTENA_Msk;
    __DSB(); __ISB();
    const auto prior=DWT->CYCCNT;
    for (unsigned n=0; n<32; ++n) __NOP();
    counterOk=DWT->CYCCNT!=prior;
    preparationStack=reinterpret_cast<uintptr_t>(&_estack)-reinterpret_cast<uintptr_t>(&_edtcmram_bss);
    if (boardOk && counterOk && coreHz==480000000 && hw.AudioSampleRate()==sampleRate &&
        hw.AudioBlockSize()==frames && preparationStack>=65536) {
        deadline=coreHz/(sampleRate/frames);
        const auto begin=DWT->CYCCNT;
        for (unsigned i=0; i<fixtureModes; ++i) {
            loc_fixture(i);
            targetFaults+=loc_fixture_faults;
            for (unsigned n=0; n<fixtureFrames; ++n) {
                const double ref=expected[i][n];
                const double error=loc_fixture_output[n]-ref;
                targetPeak=std::max(targetPeak,std::abs(error));
                targetError+=error*error;
                targetEnergy+=ref*ref;
                ++targetSamples;
            }
        }
        prepared=targetSamples==fixtureModes*fixtureFrames && !targetFaults &&
                 targetPeak<=1e-5 && targetEnergy>0 && targetError<=1e-8*targetEnergy;
        preparationCycles=DWT->CYCCNT-begin;
    }
    hw.usb_handle.Init(daisy::UsbHandle::FS_INTERNAL);
    mainLoop();
}
