// Host-only measurements of the unchanged SF-011 model.
#include "parable_klon.h"
#include "analysis.h"

#include <algorithm>
#include <array>
#include <complex>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <stdexcept>

namespace {
using parable::dsp::Klon;
using Complex = std::complex<double>;
constexpr int rate = 48000;
constexpr int window = rate / 5;
constexpr double tau = 6.2831853071795864769;
constexpr std::size_t channels = 12;
constexpr std::array names{"jack", "drive", "clean1", "clean2", "sum", "clip",
                           "tone", "drive_A", "clean1_A", "clean2_A", "drive_out", "input"};
using Sample = std::array<double, channels>;

// Peak phasor on a cosine reference. The window holds an integer number of cycles.
Complex basis(int frequency, int frame) {
    return std::polar(1., -tau * (frequency * (frame % rate) % rate) / rate);
}

void require(bool ok, const char* message) {
    if (!ok) throw std::runtime_error(message);
}

void checkAnalysis() {
    constexpr int hz = 1000;
    constexpr double a = .8;
    constexpr double b = .25;
    constexpr double c = .5;
    const double phase = .37;
    double state = 0, dc = 0;
    Complex linear{}, first{}, second{}, third{};
    for (int n = 0; n < 2 * window; ++n) {
        const double u = std::cos(tau * hz * n / rate + phase);
        state = a * state + (1 - a) * u;
        if (n < window) continue;
        const double y = u + b * u * u + c * u * u * u;
        dc += y / window;
        linear += state * basis(hz, n) * (2. / window);
        first += y * basis(hz, n) * (2. / window);
        second += y * basis(2 * hz, n) * (2. / window);
        third += y * basis(3 * hz, n) * (2. / window);
    }
    const Complex lag = 1. - a * basis(hz, 1);
    require(std::abs(linear - (1. - a) * std::polar(1., phase) / lag) < 1e-10,
            "Linear amplitude/phase check failed");
    require(std::abs(dc - b / 2) < 1e-10 &&
            std::abs(first - std::polar(1 + .75 * c, phase)) < 1e-10 &&
            std::abs(second - std::polar(b / 2, 2 * phase)) < 1e-10 &&
            std::abs(third - std::polar(c / 4, 3 * phase)) < 1e-10,
            "Polynomial harmonic/DC check failed");
}

Sample read(Klon& model, float input) {
    const double jack = model.process(input) * 8.;
    const auto& p = model.feedbackContributions();
    const auto& i = model.mixCurrents();
    const auto& bias = model.biasNodes();
    const auto& n = model.nodes();
    const auto ac = [&](Klon::Node node) { return n[node] - bias[node]; };
    return {jack, p[0], p[1], p[2], ac(Klon::SumOut) - ac(Klon::SumMinus),
            ac(Klon::Clip), ac(Klon::ToneOut), i[0], i[1], i[2],
            ac(Klon::DriveOut), input};
}

void checkModel(const Klon& model) {
    require(!model.failures() && !model.invalidInputs() &&
            !model.inputClamps() && !model.outputClamps(), "Model containment encountered");
}

struct Capture {
    Sample dc{}, squares{}, peak{};
    std::array<Complex, channels> fundamental{};
    std::array<Complex, 4> harmonic{};
    double pathError = 0, kcl = 0;

    void add(const Sample& s, const Klon& m, int hz, int n, int count) {
        const Complex z = basis(hz, n) * (2. / count);
        pathError = std::max(pathError, std::abs(s[1] + s[2] + s[3] - s[4]));
        kcl = std::max(kcl, std::abs(m.mixResidualAmps()));
        for (std::size_t k = 0; k < channels; ++k) {
            require(std::isfinite(s[k]), "Nonfinite measurement");
            fundamental[k] += s[k] * z;
            dc[k] += s[k] / count;
            squares[k] += s[k] * s[k] / count;
            peak[k] = std::max(peak[k], std::abs(s[k]));
        }
        for (int h = 2; h <= 5; ++h)
            if (2 * h * hz < rate)
                harmonic[h - 2] += s[0] * basis(h * hz, n) * (2. / count);
    }
};

void pair(std::ostream& out, Complex x) { out << ',' << x.real() << ',' << x.imag(); }

void sweep(std::ostream& out) {
    out << "gain,input_peak_V,hz,settle_frames,capture_frames,jack_mean_V,jack_rms_V,jack_peak_V,"
           "path_max_error_V,max_KCL_A,failure,invalid,in_clamp,out_clamp,rails,slews";
    for (auto name : names) out << ',' << name << "_re," << name << "_im";
    for (int h = 2; h <= 5; ++h) out << ",H" << h << "_re,H" << h << "_im";
    out << '\n';
    constexpr std::array frequencies{40, 60, 90, 135, 200, 300, 450, 675, 1000, 1500,
                                     2250, 3350, 5000, 7100, 10000};
    for (float gain : {0.f, .5f, .95f})
        for (double amplitude : {.005, .025, .2, .4})
            for (int hz : frequencies) {
                Klon m;
                require(m.prepare(rate, {gain, .5f, .5f, false}), "Preparation failed");
                const auto run = [&](int settle) {
                    Capture result;
                    for (int n = 0; n < settle + window; ++n) {
                        auto s = read(m, float(amplitude * basis(hz, n).real()));
                        if (n >= settle) result.add(s, m, hz, n, window);
                    }
                    checkModel(m);
                    require(result.pathError < 1e-5 && result.kcl < 1e-10,
                            "Loaded sum check failed");
                    out << (gain == .95f ? .95 : gain) << ',' << amplitude << ',' << hz << ','
                        << settle << ',' << window << ',' << result.dc[0] << ','
                        << std::sqrt(result.squares[0]) << ',' << result.peak[0] << ','
                        << result.pathError << ',' << result.kcl << ',' << m.failures() << ','
                        << m.invalidInputs() << ',' << m.inputClamps() << ',' << m.outputClamps()
                        << ',' << m.railSamples() << ',' << m.slewSamples();
                    for (auto x : result.fundamental) pair(out, x);
                    for (int h = 2; h <= 5; ++h)
                        if (2 * h * hz < rate) pair(out, result.harmonic[h - 2]);
                        else out << ",,";
                    out << '\n';
                };
                run(window);
                if (amplitude == .4 && (hz == 40 || hz == 1000)) {
                    m.reset();
                    run(2 * window);
                }
            }
}

void intermod(std::ostream& out) {
    out << "input_peak_per_tone_V,hz,label,jack_re_V,jack_im_V,clip_re_V,clip_im_V,"
           "sum_re_V,sum_im_V,drive_out_re_V,drive_out_im_V\n";
    constexpr std::array frequencies{300, 400, 700, 1100, 1500, 1800, 2100, 3300};
    constexpr std::array labels{"2f1-f2", "f2-f1", "f1", "f2", "2f2-f1", "f1+f2", "3f1", "3f2"};
    for (double amplitude : {.025, .2}) {
        Klon m;
        require(m.prepare(rate), "Preparation failed");
        std::array<std::array<Complex, 4>, frequencies.size()> bins{};
        for (int n = 0; n < 2 * window; ++n) {
            const auto s = read(m, float(amplitude * (basis(700, n).real() + basis(1100, n).real())));
            if (n < window) continue;
            for (std::size_t k = 0; k < frequencies.size(); ++k) {
                const auto z = basis(frequencies[k], n) * (2. / window);
                const std::array values{s[0], s[5], s[4], s[10]};
                for (std::size_t j = 0; j < values.size(); ++j) bins[k][j] += z * values[j];
            }
        }
        checkModel(m);
        for (std::size_t k = 0; k < frequencies.size(); ++k) {
            out << amplitude << ',' << frequencies[k] << ',' << labels[k];
            for (auto x : bins[k]) pair(out, x);
            out << '\n';
        }
    }
}

void attacks(std::ostream& out) {
    out << "conditioning_peak_V,window_start_ms,input_rms_V,jack_rms_V,clip_rms_V,"
           "sum_rms_V,drive_out_rms_V,jack_mean_V\n";
    constexpr int step = rate / 200;  // 5 ms
    for (double hard : {0., .4}) {
        Klon m;
        require(m.prepare(rate), "Preparation failed");
        for (int n = 0; n < rate / 10; ++n) m.process(0);
        for (int ms = 0; ms < 200; ms += 5) {
            std::array<std::vector<float>, 5> series;
            for (int k = 0; k < step; ++k) {
                const int n = ms * (rate / 1000) + k;
                const double t = double(n) / rate;
                // A 40 ms conditioning burst, then a 20 ms gap and identical
                // quiet probe. A half-sine onset and exponential decay model a pick.
                const double local = t < .04 ? t : t - .06;
                double amplitude = t < .04 ? hard : t >= .06 && t < .10 ? .025 : 0.;
                const double envelope = std::sin(tau * .25 * std::clamp(local / .001, 0., 1.)) *
                                        std::exp(-std::max(local, 0.) / .015);
                const auto s = read(m, float(amplitude * envelope * basis(700, n).real()));
                const std::array values{s[11], s[0], s[5], s[4], s[10]};
                for (std::size_t j = 0; j < values.size(); ++j) series[j].push_back(float(values[j]));
            }
            out << hard << ',' << ms;
            for (const auto& values : series) out << ',' << soundforge::stats(values).rms;
            out << ',' << soundforge::stats(series[1]).mean << '\n';
        }
        checkModel(m);
    }
}
}

int main(int argc, char** argv) {
    try {
        checkAnalysis();
        if (argc == 2 && std::string(argv[1]) == "--self-test") return 0;
        require(argc == 2, "Supply an existing output directory or --self-test");
        const std::string outDir = argv[1];
        std::ofstream sine(outDir + "/sine.csv"), im(outDir + "/intermod.csv"),
                      attack(outDir + "/attacks.csv");
        require(sine && im && attack, "Cannot open evidence files");
        sine << std::setprecision(10);
        im << std::setprecision(10);
        attack << std::setprecision(10);
        sweep(sine);
        intermod(im);
        attacks(attack);
        sine.flush();
        im.flush();
        attack.flush();
        require(sine && im && attack, "Cannot write evidence files");
    } catch (const std::exception& e) {
        std::cerr << e.what() << '\n';
        return 1;
    }
}
