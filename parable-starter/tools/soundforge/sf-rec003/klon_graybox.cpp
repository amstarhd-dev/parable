#include "klon_graybox.h"

#include <algorithm>
#include <cmath>
#include <complex>

namespace soundforge {
namespace {
constexpr double pi = 3.14159265358979323846;
constexpr double thermal = 1.5 * (1.380649e-23 / 1.602176634e-19) * 300;
constexpr double saturation = 600e-9;
constexpr double modelRate = 48000;
constexpr float tableLimit = 64.f;
constexpr float driveRail = 3.f;

enum Node {
    Ground = -1, InputJack, Buffer, Pre, CleanUpper, DrivePlus, Feedback,
    DriveMinus, DriveOut, ClipNode, Post, CleanWiper, FF1, SumMinus, SumOut,
    ToneMinus, ToneOut, LevelTop, BypassHighpass, Bypass, OutputJack, Nodes
};
constexpr int maxOrder = Nodes + 8;
using NodeVector = std::array<double, Nodes>;

NodeVector between(Node p, Node n) {
    NodeVector v{};
    if (p != Ground) v[p] = 1.;
    if (n != Ground) v[n] = -1.;
    return v;
}

template<class Real, std::size_t Columns>
bool eliminate(std::array<std::array<Real, Columns>, maxOrder>& a, int order) {
    for (int col = 0; col < order; ++col) {
        int pivot = col;
        for (int k = col + 1; k < order; ++k)
            if (std::abs(a[k][col]) > std::abs(a[pivot][col])) pivot = k;
        if (!(std::abs(a[pivot][col]) > 1e-20)) return false;
        std::swap(a[pivot], a[col]);
        const Real divisor = a[col][col];
        for (std::size_t j = col; j < Columns; ++j) a[col][j] /= divisor;
        for (int k = 0; k < order; ++k) {
            if (k == col) continue;
            const Real weight = a[k][col];
            for (std::size_t j = col; j < Columns; ++j) a[k][j] -= weight * a[col][j];
        }
    }
    return true;
}

double diodeCurrent(double volts) {
    return 2 * saturation * std::sinh(volts / thermal);
}

double inversePort(double openVoltage, double resistance) {
    double lo = 0, hi = .8;
    // Monotone inverse, evaluated off the audio thread.
    for (int k = 0; k < 40; ++k) {
        const double mid = (lo + hi) / 2;
        if (mid + resistance * diodeCurrent(mid) > openVoltage) hi = mid;
        else lo = mid;
    }
    return (lo + hi) / 2;
}
}  // namespace

bool KlonGraybox::prepareMode(Mode& mode, double g, double t, double l, bool rail) noexcept {
    constexpr int offset = maxOrder;
    std::array<std::array<double, offset + Inputs>, maxOrder> a{};
    int order = Nodes;
    auto conductance = [&](const NodeVector& v, double value) {
        for (int i = 0; i < Nodes; ++i)
            for (int j = 0; j < Nodes; ++j) a[i][j] += value * v[i] * v[j];
    };
    auto resistor = [&](Node p, Node n, double r) { conductance(between(p, n), 1 / r); };
    auto constraint = [&](const NodeVector& row, const NodeVector& column) {
        for (int n = 0; n < Nodes; ++n) {
            a[order][n] = row[n];
            a[n][order] = column[n];
        }
        return order++;
    };
    auto branch = [&](const NodeVector& v, double r) {
        if (r == 0) constraint(v, v);
        else conductance(v, 1 / r);
    };
    auto amp = [&](Node plus, Node minus, Node out) {
        constraint(between(plus, minus), between(out, Ground));
    };

    resistor(InputJack, Ground, 1e6);
    resistor(BypassHighpass, Ground, 100e3);
    resistor(BypassHighpass, Bypass, 560);
    resistor(Bypass, OutputJack, 68e3);
    resistor(LevelTop, OutputJack, 68e3);
    resistor(OutputJack, Ground, 100e3);
    resistor(OutputJack, Ground, 1e6);
    resistor(Pre, CleanUpper, 5100);
    resistor(Pre, DrivePlus, 10000);
    resistor(Pre, FF1, 1500);
    resistor(FF1, SumMinus, 15000);
    resistor(CleanUpper, Ground, 1500);
    resistor(CleanUpper, Ground, 100e3);
    branch(between(DrivePlus, Ground), 100e3 * g);
    resistor(Feedback, Ground, 2000 + 100e3 * (1 - g));
    resistor(Feedback, DriveMinus, 15000);
    resistor(DriveMinus, DriveOut, 422e3);
    resistor(Post, SumMinus, 47000);
    resistor(SumMinus, CleanWiper, 27000);
    resistor(SumMinus, SumOut, 392e3);
    resistor(SumOut, ToneMinus, 100e3);
    resistor(ToneMinus, ToneOut, 100e3);
    resistor(SumOut, ToneOut, 16500);
    resistor(LevelTop, Ground, 10000);

    NodeVector wiper = between(Ground, CleanWiper);
    wiper[CleanUpper] = 1 - g;
    branch(wiper, 100e3 * g * (1 - g));
    NodeVector level = between(Ground, OutputJack);
    level[LevelTop] = l;
    branch(level, 10000 * l * (1 - l));

    amp(InputJack, Buffer, Buffer);
    if (rail) {
        const auto drive = between(DriveOut, Ground);
        a[constraint(drive, drive)][offset + Rail] = 1;
    } else {
        amp(DrivePlus, DriveMinus, DriveOut);
    }
    amp(Ground, SumMinus, SumOut);
    amp(Ground, ToneMinus, ToneOut);

    struct Capacitor { NodeVector v; double conductance, series; };
    std::array<Capacitor, states> caps{};
    int capCount = 0;
    auto cap = [&](NodeVector v, double c, double series = 0.) {
        const double k = 1 / (series + 1 / (2 * modelRate * factor_ * c));
        conductance(v, k);
        for (int n = 0; n < Nodes; ++n) a[n][offset + capCount] = k * v[n];
        caps[capCount++] = {v, k, series};
    };
    cap(between(InputJack, Ground), 100e-9, 11000);
    a[InputJack][offset + Guitar] = caps[0].conductance;
    cap(between(Buffer, BypassHighpass), 4.7e-6);
    cap(between(Buffer, Pre), 100e-9);
    cap(between(Pre, CleanUpper), 68e-9);
    cap(between(Pre, DrivePlus), 68e-9);
    cap(between(CleanUpper, Ground), 390e-9, 1000);
    cap(between(Feedback, DriveMinus), 82e-9);
    cap(between(DriveMinus, DriveOut), 390e-12);
    cap(between(DriveOut, ClipNode), 1e-6, 1000);
    cap(between(ClipNode, Post), 1e-6);
    cap(between(Post, CleanWiper), 2.2e-9, 22000);  // C11: shared nonlinear port load.
    cap(between(SumMinus, CleanWiper), 27e-9, 12000);
    cap(between(SumMinus, SumOut), 820e-12);
    const double rt = 4700 + 10000 * t, rb = 1800 + 10000 * (1 - t);
    NodeVector tone = between(Ground, ToneMinus);
    tone[SumOut] = rt / (rt + rb);
    tone[ToneOut] = rb / (rt + rb);
    cap(tone, 3.9e-9, rt * rb / (rt + rb));
    cap(between(ToneOut, LevelTop), 4.7e-6, 560);
    cap(between(FF1, Ground), 1e-6);

    // Positive diode current leaves ClipNode.
    a[ClipNode][offset + Diode] = -1.;
    if (capCount != states || !eliminate(a, order)) return false;
    for (int j = 0; j < Inputs; ++j) {
        const int rhs = offset + j;
        for (int k = 0; k < states; ++k) {
            const auto& c = caps[k];
            double u = k == 0 && j == Guitar ? -1 : 0;
            for (int n = 0; n < Nodes; ++n) u += c.v[n] * a[n][rhs];
            const double previous = k == j ? 1 : 0;
            const double v = u - c.series * c.conductance * (u - previous);
            mode.response[k][j] = float(2 * v - previous);
        }
        mode.response[Jack][j] = l == 0 ? 0 : float(a[OutputJack][rhs]);
        mode.response[Clip][j] = float(a[ClipNode][rhs]);
        mode.response[Drive][j] = float(a[DriveOut][rhs]);
        mode.response[Wiper][j] = float(a[CleanWiper][rhs]);
    }
    const double r = -mode.response[Clip][Diode];
    if (!(r > 0 && std::isfinite(r))) return false;
    for (int i = 0; i <= knots; ++i) {
        const double u = double(i) / knots;
        mode.diodeTable[i] = float(inversePort(tableLimit * u * u, r));
    }
    return true;
}

bool KlonGraybox::prepare(float gain, float treble, float level, unsigned factor) noexcept {
    auto control = [](float value) { return value >= 0 && value <= 1; };
    if (!control(gain) || !control(treble) || !control(level) || (factor != 1 && factor != 2))
        return false;
    KlonGraybox next;
    next.factor_ = factor;
    if (!next.prepareMode(next.modes_[0], gain, treble, level, false) ||
        !next.prepareMode(next.modes_[1], gain, treble, level, true)) return false;
    double sum = 0;
    for (int k = 0; k < firLength; ++k) {
        constexpr double cutoff = .2;
        const int n = k - (firLength - 1) / 2;
        const double ideal = n ? std::sin(2 * pi * cutoff * n) / (pi * n) : 2 * cutoff;
        const double phase = 2 * pi * k / (firLength - 1);
        next.taps_[k] = float(ideal * (.42 - .5 * std::cos(phase) + .08 * std::cos(2 * phase)));
        sum += next.taps_[k];
    }
    for (auto& tap : next.taps_) tap = float(tap / sum);
    *this = next;
    return true;
}

void KlonGraybox::reset() noexcept {
    s_.fill(0);
    up_.fill(0);
    down_.fill(0);
    upIndex_ = downIndex_ = rails_ = containment_ = resets_ = outputClamps_ = 0;
}

float KlonGraybox::lookup(const Mode& mode, float openVoltage) noexcept {
    const float position = std::sqrt(std::min(std::abs(openVoltage), tableLimit) / tableLimit) * knots;
    const int bin = std::min(int(position), knots - 1);
    const float lower = mode.diodeTable[bin];
    return std::copysign(lower + (position - bin) * (mode.diodeTable[bin + 1] - lower), openVoltage);
}

double KlonGraybox::portResistance() const noexcept { return -modes_[0].response[Clip][Diode]; }
float KlonGraybox::diodeVoltage(float openVoltage) const noexcept {
    return std::isfinite(openVoltage) ? lookup(modes_[0], openVoltage) : 0;
}

float KlonGraybox::tick(float input) noexcept {
    s_[Guitar] = input;
    s_[Rail] = s_[Diode] = 0;
    auto dot = [&](const Equation& a) {
        float value = 0;
        for (int k = 0; k < Inputs; ++k) value += a[k] * s_[k];
        return value;
    };
    auto port = [&](const Mode& mode) {
        s_[Diode] = 0;
        const float e = dot(mode.response[Clip]);
        if (!std::isfinite(e) || std::abs(e) > tableLimit) return false;
        s_[Diode] = (e - lookup(mode, e)) / -mode.response[Clip][Diode];
        return true;
    };
    auto fail = [&] {
        s_.fill(0);
        ++containment_;
        ++resets_;
        return 0.f;
    };
    const Mode* mode = &modes_[0];
    if (!port(*mode)) return fail();
    const float drive = dot(mode->response[Drive]);
    if (std::abs(drive) > driveRail) {
        mode = &modes_[1];
        s_[Rail] = std::copysign(driveRail, drive);
        if (!port(*mode)) return fail();
        ++rails_;
    }
    const float y = dot(mode->response[Jack]);
    Equation next{};
    for (int k = 0; k < states; ++k) {
        next[k] = dot(mode->response[k]);
        if (!(std::abs(next[k]) < 96)) return fail();
    }
    s_ = next;
    return y;
}

float KlonGraybox::process(float input) noexcept {
    if (!factor_) return 0;
    if (!std::isfinite(input)) {
        ++containment_;
        return 0;
    }
    if (std::abs(input) > 2) {
        ++containment_;
        input = std::clamp(input, -2.f, 2.f);
    }
    float result = 0;
    if (factor_ == 1) {
        result = tick(input);
    } else {
        up_[upIndex_] = input;
        for (unsigned phase = 0; phase < 2; ++phase) {
            unsigned read = upIndex_;
            float x = 0;
            for (unsigned k = phase; k < firLength; k += 2) {
                x += taps_[k] * up_[read];
                read = (read + 1) % up_.size();
            }
            down_[downIndex_] = tick(2 * x);
            if (!phase) {
                read = downIndex_;
                for (auto tap : taps_) {
                    result += tap * down_[read];
                    read = (read + 1) % down_.size();
                }
            }
            downIndex_ = (downIndex_ + down_.size() - 1) % down_.size();
        }
        upIndex_ = (upIndex_ + up_.size() - 1) % up_.size();
    }
    result /= 8;
    if (!std::isfinite(result)) {
        s_.fill(0);
        down_.fill(0);
        up_.fill(0);
        ++containment_;
        ++resets_;
        return 0;
    }
    if (std::abs(result) > 1) {
        ++containment_;
        ++outputClamps_;
        return std::clamp(result, -1.f, 1.f);
    }
    return result;
}

std::array<double, 6> KlonGraybox::smallSignal(double hz) const noexcept {
    using C = std::complex<double>;
    const auto& rows = modes_[0].response;
    const double g = 2 * saturation / thermal;
    const double scale = -g / (1 + g * portResistance());
    auto linear = [&](int i, int j) {
        return rows[i][j] + rows[i][Diode] * scale * rows[Clip][j];
    };
    std::array<std::array<C, states + 1>, maxOrder> a{};
    const auto z = std::polar(1., 2 * pi * hz / (modelRate * factor_));
    for (int i = 0; i < states; ++i) {
        for (int j = 0; j < states; ++j) a[i][j] = (i == j ? z : C{}) - linear(i, j);
        a[i][states] = linear(i, Guitar);
    }
    if (!eliminate(a, states)) return {};
    auto tap = [&](int i) {
        C result = linear(i, Guitar);
        for (int j = 0; j < states; ++j) result += linear(i, j) * a[j][states];
        return result;
    };
    const auto jack = tap(Jack), clip = tap(Clip), wiper = tap(Wiper);
    return {jack.real(), jack.imag(), clip.real(), clip.imag(), wiper.real(), wiper.imag()};
}

}  // namespace soundforge
