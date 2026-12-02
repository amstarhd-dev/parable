#pragma once

#include "tables.h"

#ifndef M62V_FACTOR
#define M62V_FACTOR 2
#endif

namespace m62v_reduced {

inline float min(float a, float b) { return a < b ? a : b; }
inline float max(float a, float b) { return a < b ? b : a; }
inline float clamp(float x, float a, float b) { return min(max(x, a), b); }

struct Stereo {
    float mic, aux;
};

struct Ports {
    float mic, aux, control, q4, q8, q3, gate, distance, collector, emitter, pump;
};

struct Stage {
    float output, current;
};

inline Stage interpolate(const float* table, float position, unsigned end) {
    position = clamp(position, 0, float(end));
    const auto i = min(float(unsigned(position)), float(end-1));
    const auto n = 2*unsigned(i);
    const float t = position-i;
    return {table[n]+t*(table[n+2]-table[n]), table[n+1]+t*(table[n+3]-table[n+1])};
}

struct Rectified {
    float base, current;
};

inline Rectified slice(const short* table, unsigned row, unsigned bin, float t) {
    const short* p = table+2*(193*row+bin);
    return {float(p[0])+t*float(p[2]-p[0]), float(p[1])+t*float(p[3]-p[1])};
}

inline float controlIndex(float v) {
    if (v <= 6) return v*.5f;
    if (v <= 7.5f) return 3 + (v-6)*(2.f/3);
    if (v <= 8.25f) return 4 + (v-7.5f)*(4.f/3);
    if (v <= 8.625f) return 5 + (v-8.25f)*(8.f/3);
    if (v <= 8.8125f) return 6 + (v-8.625f)*(16.f/3);
    if (v <= 8.90625f) return 7 + (v-8.8125f)*(32.f/3);
    if (v <= 8.953125f) return 8 + (v-8.90625f)*(64.f/3);
    if (v <= 8.9765625f) return 9 + (v-8.953125f)*(128.f/3);
    return 10 + (v-8.9765625f)*(256.f/3);
}

inline Rectified rectify(const short* table, float drive, unsigned row, float u,
                         float passiveDivider) {
    // Above the supply the PNP is off. Continue the base pull-up load
    // analytically instead of clamping the base at the measured table edge.
    if (drive >= 0)
        return {drive*passiveDivider,0};
    const float x = clamp(32*drive+192, 0, 192);
    const unsigned i = x < 192 ? unsigned(x) : 191;
    const auto a = slice(table, row, i, x-i);
    const auto b = slice(table, row+1, i, x-i);
    return {(a.base+u*(b.base-a.base))*(1.f/2048), a.current+u*(b.current-a.current)};
}

template <unsigned Rate, bool Loaded = true>
class AuxiliaryStage {
    static constexpr float dt=1.f/Rate;
    float inputCharge=0, outputCharge=0;
public:
    struct Output { float aux, collector, inputCurrent; };
    Output step(float input) {
        const float* map = Loaded ? m62v_ports::q8 : m62v_ports::q8Forced;
        const auto q8=interpolate(map,256+64*(input-inputCharge),512);
        inputCharge=clamp(inputCharge+q8.current*(dt*.5f),-7,7);
        outputCharge+=(q8.output-outputCharge)*(dt/(57000*5e-6f));
        return {q8.output-outputCharge,q8.output,q8.current};
    }
};

template <unsigned Rate>
class Circuit {
    static constexpr float dt = 1.f/Rate;
    static constexpr float series = 33150.f;
    static constexpr float micDivider = 47000.f/50300.f;
    static constexpr float bufferAlpha = 6.28318530718f*m62v_ports::bufferHighpassHz*dt;
    static constexpr float bInputConductance = (m62v_ports::inputLoad-1)*1e6f/series-1e6f/330000;
    static constexpr float q3Phase = m62v_ports::q3Phase[Rate==48000 ? 0 : (Rate==96000 ? 1 : 2)];
    float cin = 0, sourceShift = 0, bufferDC = 0;
    float c3 = 0, c4 = 0, c5 = 0;
    float c6 = 0, c7 = 0, control = 0, q3PhaseState = 0;
    AuxiliaryStage<Rate> auxiliary;

    static float gate(float delta) {
        if (delta <= 0)
            return delta;
        const float bin = clamp(delta*32, 0, 112);
        const unsigned i = bin<112 ? unsigned(bin) : 111;
        const float* p = m62v_ports::gate + i;
        return p[0]+(bin-i)*(p[1]-p[0]);
    }

    // Invert the shunt's square-law branch in closed form. The off branch
    // sees the measured small-signal residual circuit loading. Source/drain
    // lead resistance is incorporated in the effective channel overdrive.
    static float fet(float drive, float p) {
        const float loading = m62v_ports::inputLoad;
        constexpr float k = .001f*series;
        if (p <= 0) {
            const float pastThreshold = loading*p-drive;
            if (pastThreshold <= 0)
                return drive/loading;
            return p-2*pastThreshold/(loading+__builtin_sqrtf(
                   loading*loading+4*k*pastThreshold));
        }
        p /= 1+.04f*p;
        const float biasCurrent = k*p*p;
        if (drive >= loading*p+biasCurrent)
            return (drive-biasCurrent)/loading;
        const float a = loading+2*k*p;
        return 2*drive/(a+__builtin_sqrtf(max(0, a*a-4*k*drive)));
    }

    static float q3Index(float v) {
        if (v < -.064f) return (v+2)*(64/1.936f);
        if (v > .064f) return 192+(v-.064f)*(64/1.936f);
        return 128+1000*v;
    }

    static void coupling(float& cap, float current) {
        cap = clamp(cap+current*(dt*.5f), -7, 7);
    }

public:
    Ports step(float input) {
        // Q9 feeds the Darlington, whose loaded emitter drives the MIC tap
        // and Q3. Q6/Q7 feed control back to Q9 on the following tick.
        const float source = 5.949572f+sourceShift;
        const float vgate = gate(control-source);
        const float gateCurrent = max(0, control-source-vgate); // µA through 1 MΩ
        const float u = input-cin-sourceShift;
        const float shunted = fet(u, vgate+2);
        cin += (u-shunted)*(dt/(series*.1e-6f));
        const float sourceCurrent = (u-shunted)*(1e6f/series)-shunted*bInputConductance;
        sourceShift += (gateCurrent+sourceCurrent-sourceShift*(1e6f*(1.f/33000+1.f/120000)))*(dt*.1f);
        const float drain = shunted+sourceShift;
        bufferDC += (drain-bufferDC)*bufferAlpha;
        const float distance = (drain-bufferDC)*m62v_ports::bufferGain;
        const float mic = distance*micDivider;

        const auto q3 = interpolate(m62v_ports::q3, q3Index(distance-c3), 256);
        const float q3Out = q3Phase*q3.output+q3PhaseState;
        q3PhaseState = q3.output-q3Phase*q3Out;
        const auto q4 = interpolate(m62v_ports::q4, 192+64*(q3Out*m62v_ports::q4SourceGain-c4), 384);
        coupling(c3, q3.current);
        coupling(c4, q4.current);

        // Load Q4 with Q8 then Q5. Replace each nominal shunt's effect
        // with the current from that port's nonlinear Thevenin table.
        const float q8In=q4.output*m62v_ports::q8SourceGain;
        const auto q8 = auxiliary.step(q8In);
        const float afterAuxLoad=q8In-q8.inputCurrent*(m62v_ports::q8Resistance*1e-6f);
        const float openQ4 = afterAuxLoad*m62v_ports::q5SourceGain;
        // Q5's collector and emitter each drive their own rectifier.
        const float phase = clamp(256+64*(openQ4-c5), 0, 512);
        const unsigned i = phase<512 ? unsigned(phase) : 511;
        const float t = phase-i;
        const float* q5 = m62v_ports::q5+3*i;
        const float collectorOpen = q5[0]+t*(q5[3]-q5[0]);
        const float emitter = q5[1]+t*(q5[4]-q5[1]);
        const float q5Input = q5[2]+t*(q5[5]-q5[2]);
        coupling(c5, q5Input);
        const float q4Loaded = openQ4-q5Input*(m62v_ports::q5Resistance*1e-6f);
        const float ctl = clamp(controlIndex(control), 0, 12);
        const unsigned row = ctl<12 ? unsigned(ctl) : 11;
        const float drive = emitter-c7;
        const auto q7 = rectify(m62v_ports::detector1, drive, row, ctl-row, 47000.f/47230);
        // As Q5 approaches cutoff its emitter resistance increases from its
        // active-region value toward the 10 kΩ emitter load. Interpolate two
        // loaded solutions with conductance as the interpolation coordinate.
        const float emittance = clamp((emitter+1.83158f)*(.9f/250), 1.f/3500, 1.f/230);
        const float soft = ((1.f/230)-emittance)/((1.f/230)-(1.f/3500));
        const auto q7Weak = rectify(m62v_ports::detector2, drive, row, ctl-row, 47000.f/50500);
        const float activeCurrent = (drive-q7.base)*(1.f/230);
        const float weakCurrent = (drive-q7Weak.base)*(1.f/3500);
        const float emitterCurrent = activeCurrent+soft*(weakCurrent-activeCurrent);
        const float collector = clamp(collectorOpen-2949.f*emitterCurrent,-7.17132f,1.82868f);
        const auto q6 = rectify(m62v_ports::detector0, collector-c6, row, ctl-row, 47000.f/57000);
        c6 += (collector-c6-q6.base)*(dt/(10000*2e-6f));
        c7 += emitterCurrent*(dt/2e-6f);
        const float pump = q6.current+q7.current+soft*(q7Weak.current-q7.current);
        control = clamp(control+(pump-control-gateCurrent)*(dt*.5f), 0, 9);
        const float q3Loaded=q3Out*m62v_ports::q4SourceGain-q4.current*(m62v_ports::q4Resistance*1e-6f);
        return {mic,q8.aux,control,q4Loaded,q8.collector,q3Loaded,source+vgate,
                distance,collector,emitter,pump};
    }
};

inline constexpr float halfband[8] = {-0.0001258541307f, 0.001064443005f, -0.003772257231f, 0.009803523146f, -0.02159067148f, 0.0439864716f, -0.09308523723f, 0.3137195823f};

// Type-I halfband. The upsampler evaluates only the two nonzero
// polyphase branches. Decimation uses the even tick for integer latency.
class Upsample {
    float x[16]{};
    unsigned n = 0;
public:
    Stereo step(float input) {
        x[n&15] = input;
        float zero = 0;
        for (unsigned k=0; k<8; ++k)
            zero += (x[(n-k)&15]+x[(n-15+k)&15])*halfband[k];
        const float one = x[(n-7)&15];
        ++n;
        return {2*zero,one};
    }
};

class Downsample {
    Stereo x[32]{};
    unsigned n = 0;
public:
    Stereo step(Stereo a, Stereo b) {
        x[n&31] = a;
        Stereo out{x[(n-15)&31].mic*.5f,x[(n-15)&31].aux*.5f};
        for (unsigned k=0; k<8; ++k) {
            const auto l = x[(n-2*k)&31];
            const auto r = x[(n-30+2*k)&31];
            out.mic += (l.mic+r.mic)*halfband[k];
            out.aux += (l.aux+r.aux)*halfband[k];
        }
        x[(n+1)&31] = b;
        n += 2;
        return out;
    }
};

template <unsigned Factor>
class Model {
    static_assert(Factor==1 || Factor==2 || Factor==4);
    Circuit<48000*Factor> circuit;
    Upsample up, upInner;
    Downsample down, downInner;
    Ports ports{};
    Stereo cell(float x) {
        ports = circuit.step(x);
        return {ports.mic, ports.aux};
    }
    Stereo inner(float x) {
        if constexpr (Factor==4) {
            const auto pair = upInner.step(x);
            const auto a = cell(pair.mic);
            return downInner.step(a,cell(pair.aux));
        } else {
            return cell(x);
        }
    }
public:
    void reset() { *this = {}; }
    Ports step(float input) {
        input = __builtin_isfinite(input) ? clamp(input,-2,2) : 0;
        Stereo y;
        if constexpr (Factor==1) {
            y = cell(input);
        } else {
            const auto pair = up.step(input);
            const auto a = inner(pair.mic);
            y = down.step(a,inner(pair.aux));
        }
        auto result = ports;
        result.mic = y.mic;
        result.aux = y.aux;
        return result;
    }
};

}
