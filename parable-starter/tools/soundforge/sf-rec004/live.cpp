#include "daisy_seed.h"
#include "klon_graybox.h"
#include "identity.h"
#include "usbd_core.h"
#include "usbd_cdc.h"

#include <atomic>
#include <cmath>
#include <cstdio>
#include <cstring>

extern "C" USBD_HandleTypeDef hUsbDeviceFS;
extern "C" char _estack, _edtcmram_bss;

namespace {
constexpr unsigned sampleRate = 48000, frames = 48, blocksPerCase = 3000;
constexpr float adcVolts = .2f;
constexpr float monitorScale = .25f;
constexpr unsigned syntheticLength = 480;
constexpr float gains[]{0, .5f, .95f};
constexpr float syntheticPeaks[]{.025f, .2f, .4f};
daisy::DaisySeed hw;
soundforge::KlonGraybox presets[3];
float stimulus[syntheticLength];
unsigned coreHz, deadline, selectedGain = 1, preparationCycles, preparationStack;
bool boardOk, counterOk, prepared, audioRunning, synthetic, fatal;
unsigned caseNumber, stimulusIndex, guardFailure;
std::atomic<bool> finished{false};
static_assert(std::atomic<bool>::is_always_lock_free, "Audio completion flag must not lock");

struct Stats {
    uint32_t blocks, maxCycles, overruns, nonfinite, frameErrors;
    float inputPeak, outputPeak, inputSquares, outputSquares;
    uint64_t sumCycles;
};
Stats stats{};
constexpr unsigned rxSize = 128;
volatile unsigned rxWrite = 0, rxRead = 0;
volatile bool rxOverflow = false;
char rx[rxSize];
char nonce[33]{};
char transmit[600];

void zero(daisy::AudioHandle::OutputBuffer out, size_t n) {
    for (size_t j = 0; j < n; ++j) out[0][j] = out[1][j] = 0;
}

void audio(daisy::AudioHandle::InputBuffer in, daisy::AudioHandle::OutputBuffer out, size_t size) {
    const uint32_t start = DWT->CYCCNT;
    if (finished.load(std::memory_order_relaxed)) {
        zero(out, size);
        return;
    }
    if (size != frames) {
        ++stats.frameErrors;
    } else {
        auto& effect = presets[selectedGain];
        for (size_t j = 0; j < size; ++j) {
            const float x = synthetic ? stimulus[stimulusIndex] : in[0][j] * adcVolts;
            if (synthetic && ++stimulusIndex == syntheticLength) stimulusIndex = 0;
            if (!std::isfinite(x)) { ++stats.nonfinite; break; }
            const float y = effect.process(x) * monitorScale;
            if (!std::isfinite(y)) { ++stats.nonfinite; break; }
            stats.inputPeak = std::max(stats.inputPeak, std::abs(x));
            stats.outputPeak = std::max(stats.outputPeak, std::abs(y));
            stats.inputSquares += x*x;
            stats.outputSquares += y*y;
            out[0][j] = out[1][j] = synthetic ? 0.f : y;
        }
    }
    const bool numerical = presets[selectedGain].numericalResets() != 0;
    if (stats.nonfinite || stats.frameErrors || numerical) zero(out, size);
    __DSB();
    const uint32_t elapsed = DWT->CYCCNT - start;
    stats.maxCycles = std::max(stats.maxCycles, elapsed);
    stats.sumCycles += elapsed;
    if (elapsed >= deadline) {
        ++stats.overruns;
        zero(out, size);
    }
    ++stats.blocks;
    if (stats.overruns || stats.nonfinite || stats.frameErrors || numerical ||
        (synthetic && stats.blocks >= blocksPerCase))
        finished.store(true, std::memory_order_release);
}

void receive(uint8_t* bytes, uint32_t* length) {
    for (unsigned i = 0; i < *length; ++i) {
        const unsigned next = (rxWrite + 1) % rxSize;
        if (next == rxRead) { rxOverflow = true; break; }
        rx[rxWrite] = char(bytes[i]);
        rxWrite = next;
    }
}

bool txIdle() {
    return hUsbDeviceFS.dev_state == USBD_STATE_CONFIGURED && hUsbDeviceFS.pClassData &&
           !static_cast<const USBD_CDC_HandleTypeDef*>(hUsbDeviceFS.pClassData)->TxState;
}
template<class... Args> void send(const char* format, Args... args) {
    const uint32_t start = HAL_GetTick();
    while (!txIdle() && HAL_GetTick() - start < 500) hw.DelayMs(1);
    if (!txIdle()) return;
    const int n = std::snprintf(transmit, sizeof(transmit), format, args...);
    const uint32_t mask = __get_PRIMASK();
    __disable_irq();
    if (n > 0 && size_t(n) < sizeof(transmit) && txIdle())
        hw.usb_handle.TransmitInternal(reinterpret_cast<uint8_t*>(transmit), size_t(n));
    __set_PRIMASK(mask);
}

void stop() {
    if (audioRunning) hw.StopAudio();
    audioRunning = false;
}
void start(bool test, unsigned index) {
    stop();
    if (fatal || !prepared) return;
    synthetic = test;
    selectedGain = test ? index / 3 : index;
    stimulusIndex = 0;
    if (test) {
        for (unsigned j = 0; j < syntheticLength; ++j) {
            const float t = 6.28318530718f*j/sampleRate;
            stimulus[j] = syntheticPeaks[index % 3] * (.65f*std::sin(700*t) + .35f*std::sin(7300*t));
        }
    }
    stats = {};
    presets[selectedGain].reset();
    finished.store(false, std::memory_order_relaxed);
    hw.StartAudio(audio);
    audioRunning = true;
}

void report(const Stats& m, bool test, unsigned index, unsigned gain,
            unsigned resets, unsigned clips, unsigned containment, unsigned rails) {
    const float denom = m.blocks ? float(m.blocks) * frames : 1.f;
    // Integer microvolts for model input, ppm full scale for monitored output.
    send("KLON_ROW nonce=%s mode=%s index=%lu gain_index=%lu blocks=%lu peak=%lu mean=%lu "
         "deadline=%lu hits=%lu nonfinite=%lu frame_errors=%lu resets=%lu clamps=%lu "
         "containment=%lu rails=%lu in_peak_uV=%lu in_rms_uV=%lu out_peak_ppm=%lu out_rms_ppm=%lu\n",
         nonce, test ? "diag" : "live", (unsigned long)index, (unsigned long)gain,
         (unsigned long)m.blocks, (unsigned long)m.maxCycles,
         (unsigned long)(m.blocks ? m.sumCycles/m.blocks : 0), (unsigned long)deadline,
         (unsigned long)m.overruns, (unsigned long)m.nonfinite, (unsigned long)m.frameErrors,
         (unsigned long)resets, (unsigned long)clips, (unsigned long)containment, (unsigned long)rails,
         (unsigned long)(m.inputPeak*1e6f), (unsigned long)(std::sqrt(m.inputSquares/denom)*1e6f),
         (unsigned long)(m.outputPeak*1e6f), (unsigned long)(std::sqrt(m.outputSquares/denom)*1e6f));
}

void command(const char* line) {
    if (!std::strncmp(line, "HELLO ", 6) && std::strlen(line + 6) == 32 &&
        std::strspn(line + 6, "0123456789abcdef") == 32) {
        std::memcpy(nonce, line + 6, 33);
        const auto* uid = reinterpret_cast<const uint32_t*>(UID_BASE);
        send("KLON_ID nonce=%s build=%s candidate=%s uid=%08lx%08lx%08lx chip=%lu flash_kib=%lu "
             "seed3=%lu core=%lu rate=%lu frames=%lu counter=%lu deadline=%lu ready=%lu fatal=%lu "
             "prep_cycles=%lu stack_bytes=%lu\n",
             nonce, BUILD_ID, CANDIDATE_REV, (unsigned long)uid[0], (unsigned long)uid[1],
             (unsigned long)uid[2], (unsigned long)DBGMCU->IDCODE,
             (unsigned long)*reinterpret_cast<const uint16_t*>(FLASHSIZE_BASE), (unsigned long)boardOk,
             (unsigned long)coreHz, (unsigned long)hw.AudioSampleRate(), (unsigned long)hw.AudioBlockSize(),
             (unsigned long)counterOk, (unsigned long)deadline, (unsigned long)prepared,
             (unsigned long)fatal, (unsigned long)preparationCycles, (unsigned long)preparationStack);
        return;
    }
    if (!nonce[0] || fatal || !prepared || (audioRunning && synthetic)) return;
    if (!std::strncmp(line, "DIAG ", 5) && !std::strcmp(line + 5, nonce)) {
        caseNumber = 0;
        start(true, caseNumber);
    } else if (!std::strncmp(line, "LIVE ", 5) && line[5] >= '0' && line[5] <= '2' &&
               line[6] == ' ' && !std::strcmp(line + 7, nonce)) {
        start(false, unsigned(line[5] - '0'));
        send("KLON_LIVE nonce=%s gain_index=%c\n", nonce, line[5]);
    }
}

void mainLoop() {
    hw.usb_handle.SetReceiveCallback(receive, daisy::UsbHandle::FS_INTERNAL);
    char line[96];
    unsigned length = 0;
    uint32_t lastReport = HAL_GetTick();
    for (;;) {
        if (rxOverflow) {
            __disable_irq(); rxRead = rxWrite; rxOverflow = false; __enable_irq();
            length = sizeof(line);
        }
        while (rxRead != rxWrite) {
            const char c = rx[rxRead];
            rxRead = (rxRead + 1) % rxSize;
            if (c == '\n') {
                if (length < sizeof(line)) { line[length] = 0; command(line); }
                length = 0;
            } else if (length < sizeof(line)) line[length++] = c;
        }
        if (audioRunning) {
            const bool done = finished.load(std::memory_order_acquire);
            if (done || (!synthetic && HAL_GetTick() - lastReport >= 1000)) {
                if (done) stop();
                __disable_irq();
                const auto m = stats;
                const unsigned r = presets[selectedGain].numericalResets();
                const unsigned c = presets[selectedGain].outputClamps();
                const unsigned ct = presets[selectedGain].containment();
                const unsigned rails = presets[selectedGain].railEngagements();
                __enable_irq();
                if (done) fatal = m.overruns || m.nonfinite || m.frameErrors || r;
                report(m, synthetic, synthetic ? caseNumber : selectedGain, selectedGain, r, c, ct, rails);
                lastReport = HAL_GetTick();
                if (done && synthetic) {
                    if (!fatal && ++caseNumber < 9) start(true, caseNumber);
                    else send("KLON_END nonce=%s rows=%lu fatal=%lu\n", nonce,
                              (unsigned long)(fatal ? caseNumber+1 : caseNumber), (unsigned long)fatal);
                }
            }
        }
        hw.SetLed(fatal || guardFailure ? false : audioRunning && !synthetic);
        hw.DelayMs(1);
    }
}
}  // namespace

int main() {
    hw.Init(true);
    hw.SetAudioSampleRate(daisy::SaiHandle::Config::SampleRate::SAI_48KHZ);
    hw.SetAudioBlockSize(frames);
    SystemCoreClockUpdate();
    coreHz = SystemCoreClock;
    boardOk = hw.CheckBoardVersion() == daisy::DaisySeed::BoardVersion::DAISY_SEED_3;
    CoreDebug->DEMCR |= CoreDebug_DEMCR_TRCENA_Msk;
    DWT->LAR = 0xC5ACCE55;
    DWT->CYCCNT = 0;
    DWT->CTRL |= DWT_CTRL_CYCCNTENA_Msk;
    __DSB(); __ISB();
    const unsigned first = DWT->CYCCNT;
    for (unsigned i = 0; i < 32; ++i) __NOP();
    counterOk = DWT->CYCCNT != first;
    preparationStack = reinterpret_cast<uintptr_t>(&_estack) -
                       reinterpret_cast<uintptr_t>(&_edtcmram_bss);
    guardFailure = preparationStack < 64 * 1024;
    if (boardOk && counterOk && coreHz == 480000000 && hw.AudioSampleRate() == sampleRate &&
        hw.AudioBlockSize() == frames && !guardFailure) {
        deadline = coreHz / (sampleRate / frames);
        const auto before = DWT->CYCCNT;
        prepared = true;
        for (unsigned i = 0; i < 3; ++i)
            prepared = presets[i].prepare(gains[i], .5f, .5f, 2) && prepared;
        preparationCycles = DWT->CYCCNT - before;
    }
    hw.usb_handle.Init(daisy::UsbHandle::FS_INTERNAL);
    mainLoop();
}
