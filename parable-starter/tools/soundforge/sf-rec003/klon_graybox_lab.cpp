// Host-only comparison with the pinned native SF-011 reference.
#include "klon_graybox.h"
#include "parable_klon.h"
#include "lab_wav.h"
#include "analysis.h"

#include <array>
#include <chrono>
#include <complex>
#include <iomanip>
#include <iostream>
#include <limits>

namespace {
constexpr int rate = 48000;
constexpr int period = 9600;
constexpr double tau = 6.2831853071795864769;
using C = std::complex<double>;
using soundforge::KlonGraybox;
using parable::dsp::Klon;

struct Pair {
    Klon reference;
    KlonGraybox candidate;

    explicit Pair(float gain) {
        lab::require(reference.prepare(rate, {gain, .5f, .5f, false}), "Reference prepare");
        lab::require(candidate.prepare(gain, .5f, .5f), "Candidate prepare");
    }
    void check() const {
        lab::require(!reference.failures() && !reference.invalidInputs() &&
                     !reference.inputClamps() && !reference.outputClamps(), "Reference containment");
        lab::require(!candidate.containment(), "Candidate containment");
    }
};
C basis(int hz, int n) {
    return std::polar(1., -tau * (hz * (n % rate) % rate) / rate);
}
double db(double ratio) { return soundforge::db(ratio); }
double ratioDb(C a, C b) { return db(std::abs(a) / std::max(1e-15, std::abs(b))); }

void sanity(const std::filesystem::path& dir) {
    std::ofstream ac(dir / "linear.csv");
    lab::require(bool(ac), "Cannot write linear receipt");
    ac << std::setprecision(10);
    ac << "gain,hz,port_ohms,out_real,out_imag,clip_real,clip_imag,cw_real,cw_imag\n";
    constexpr double thermal = 1.5 * (1.380649e-23 / 1.602176634e-19) * 300;
    double maxResidual = 0;
    for (float gain : {0.f, .5f, .95f, 1.f}) {
        KlonGraybox c;
        lab::require(c.prepare(gain, .5f, .5f), "Linear prepare");
        for (int i = -600; i <= 600; ++i) {
            const float e = float(i) / 100;
            const double v = c.diodeVoltage(e);
            const double reconstructed = v + c.portResistance() * 1.2e-6 * std::sinh(v / thermal);
            maxResidual = std::max(maxResidual, std::abs(reconstructed - e));
        }
        for (double hz : {100., 1000.}) {
            ac << double(gain == .95f ? .95 : gain) << ',' << hz << ',' << c.portResistance();
            for (const auto x : c.smallSignal(hz)) ac << ',' << x;
            ac << '\n';
        }
    }
    lab::require(maxResidual < .003, "Prepared Shockley inverse residual");
    std::cout << "LUT residual max " << maxResidual << " V over +/-6 V\n";
    for (float g : {0.f, .5f, 1.f})
        for (float t : {0.f, .5f, 1.f})
            for (float l : {0.f, .5f, 1.f}) {
                KlonGraybox c;
                lab::require(c.prepare(g, t, l), "Endpoint prepare");
                std::array<float, 2400> first{};
                for (int pass = 0; pass < 2; ++pass) {
                    for (int i = 0; i < int(first.size()); ++i) {
                        const float x = float(2 * basis(7300, i).real());
                        const float y = c.process(x);
                        lab::require(std::isfinite(y) && std::abs(y) <= 1 && (l != 0 || y == 0),
                                     "Endpoint hot output");
                        if (pass == 0) first[i] = y;
                        else lab::require(first[i] == y, "Reset determinism");
                    }
                    lab::require(c.numericalResets() == 0 && c.containment() == c.outputClamps(),
                                 "Unexpected numerical containment under stress");
                    if (pass == 0 && c.outputClamps())
                        std::cout << "Hot jack software clamps at G/T/L " << g << "/" << t
                                  << "/" << l << ": " << c.outputClamps() << '\n';
                    c.reset();
                }
                lab::require(c.process(std::numeric_limits<float>::infinity()) == 0 &&
                             c.containment() == 1 && !c.prepare(.5f, .5f, 1.01f),
                             "Input/preparation guard");
            }
}

void tones(const std::filesystem::path& dir) {
    std::ofstream out(dir / "tones.csv");
    lab::require(bool(out), "Cannot write tone receipt");
    out << std::setprecision(10);
    out << "purpose,gain,hz,input_peak_V,harmonic,ref_peak_V,candidate_peak_V,"
           "error_dB,phase_error_deg,ref_rail,gray_rail\n";
    auto render = [&](const char* purpose, float gain, int hz, double amplitude) {
        Pair m(gain);
        std::array<C, 5> ref{}, gray{};
        for (int n = 0; n < 2 * period; ++n) {
            const float x = float(amplitude * basis(hz, n).real());
            const float a = m.reference.process(x), b = m.candidate.process(x);
            if (n < period) continue;
            for (int h = 1; h <= 5; ++h) {
                if (2 * h * hz >= rate) break;
                const C z = basis(h * hz, n) * (16. / period);
                ref[h - 1] += double(a) * z;
                gray[h - 1] += double(b) * z;
            }
        }
        m.check();
        for (int h = 1; h <= 5; ++h) {
            if (2 * h * hz >= rate) break;
            const C a = ref[h - 1] / basis(h * hz, 48);
            const C b = gray[h - 1] / basis(h * hz, m.candidate.latency());
            out << purpose << ',' << (gain == .95f ? .95 : gain) << ',' << hz << ',' << amplitude
                << ',' << h << ',' << std::abs(a) << ',' << std::abs(b) << ',' << ratioDb(b, a)
                << ',' << std::arg(b * std::conj(a)) * 360 / tau << ',' << m.reference.railSamples()
                << ',' << m.candidate.railEngagements() << '\n';
        }
    };
    for (float gain : {0.f, .5f, .95f}) {
        for (int hz : {85, 385, 1235, 4185, 8575})
            for (double level : {.013, .11, .31}) render("heldout", gain, hz, level);
        for (double level : {.005, .025, .2, .4}) render("compression", gain, 1000, level);
    }
}

void alias(const std::filesystem::path& dir) {
    std::ofstream out(dir / "alias.csv");
    lab::require(bool(out), "Cannot write alias receipt");
    out << std::setprecision(10);
    out << "input_hz,input_peak_V,model,bin_hz,dBc\n";
    for (int hz : {7300, 7900}) {
        for (unsigned mode : {1u, 2u, 12u}) {
            Pair m(.5f);
            if (mode == 1) lab::require(m.candidate.prepare(.5f, .5f, .5f, 1), "1x prepare");
            std::array<C, 6> bins{};
            const std::array frequencies{hz, 48000 - 5 * hz, 7 * hz - 48000,
                                         48000 - 6 * hz, 48000 - 4 * hz, 3 * hz};
            for (int n = 0; n < 2 * period; ++n) {
                const float x = float(.4 * basis(hz, n).real());
                const double y = mode == 12 ? m.reference.process(x) : m.candidate.process(x);
                if (n < period) continue;
                for (std::size_t j = 0; j < bins.size(); ++j) bins[j] += y * basis(frequencies[j], n);
            }
            m.check();
            for (std::size_t j = 0; j < bins.size(); ++j)
                out << hz << ",0.4," << mode << ',' << frequencies[j] << ',' << ratioDb(bins[j], bins[0]) << '\n';
        }
    }
}

void intermod(const std::filesystem::path& dir) {
    std::ofstream out(dir / "intermod.csv");
    lab::require(bool(out), "Cannot write IM receipt");
    out << std::setprecision(10) << "input_peak_per_tone_V,hz,ref_peak_V,candidate_peak_V,error_dB\n";
    constexpr std::array bins{300, 400, 700, 1100, 1500, 1800, 2100, 3300};
    for (double level : {.025, .2}) {
        Pair m(.5f);
        std::array<C, bins.size()> ref{}, gray{};
        for (int n = 0; n < 2 * period; ++n) {
            const float x = float(level * (basis(700, n).real() + basis(1100, n).real()));
            const double a = m.reference.process(x), b = m.candidate.process(x);
            if (n < period) continue;
            for (std::size_t j = 0; j < bins.size(); ++j) {
                const C z = basis(bins[j], n) * (16. / period);
                ref[j] += a * z;
                gray[j] += b * z;
            }
        }
        m.check();
        for (std::size_t j = 0; j < bins.size(); ++j)
            out << level << ',' << bins[j] << ',' << std::abs(ref[j]) << ',' << std::abs(gray[j])
                << ',' << ratioDb(gray[j], ref[j]) << '\n';
    }
}

void attacks(const std::filesystem::path& dir) {
    std::ofstream out(dir / "attacks.csv");
    lab::require(bool(out), "Cannot write attack receipt");
    out << std::setprecision(10) << "conditioning_peak_V,window_start_ms,ref_rms_V,candidate_rms_V,error_dB\n";
    constexpr int frames = rate / 5;
    for (double hard : {0., .4}) {
        Pair m(.5f);
        for (int n = 0; n < rate / 10; ++n) {
            m.reference.process(0);
            m.candidate.process(0);
        }
        std::vector<float> a(frames + 48), b(frames + 48);
        for (int n = 0; n < frames + 48; ++n) {
            const double t = double(n) / rate;
            const double local = t < .04 ? t : t - .06;
            const double amplitude = t < .04 ? hard : t >= .06 && t < .10 ? .025 : 0.;
            const double envelope = std::sin(tau * .25 * std::clamp(local / .001, 0., 1.)) *
                                    std::exp(-std::max(local, 0.) / .015);
            const float x = float(amplitude * envelope * basis(700, n).real());
            a[n] = 8 * m.reference.process(x);
            b[n] = 8 * m.candidate.process(x);
        }
        m.check();
        for (int n = 0; n < frames; n += 240) {
            const auto rms = [&](const auto& data, int delay) {
                return soundforge::stats(std::vector<float>(
                    data.begin() + n + delay, data.begin() + n + delay + 240)).rms;
            };
            const double reference = rms(a, 48), candidate = rms(b, m.candidate.latency());
            out << hard << ',' << n / 48 << ',' << reference << ',' << candidate << ','
                << db(candidate / std::max(1e-15, reference)) << '\n';
        }
    }
}

void audition(const std::filesystem::path& di, const std::filesystem::path& dir, double peak, bool probe) {
    auto input = lab::read(di);
    lab::require(input.rate == rate && input.samples.size() == 20 * rate, "Expected 20 s take03");
    const double calibration = peak / soundforge::stats(input.samples).peak;
    for (auto& v : input.samples) v = float(v * calibration);
    const int begin = (probe ? 11 : 9) * rate;
    constexpr int end = 12 * rate;
    const auto save = [&](const std::string& name, const std::vector<float>& samples, double gain) {
        lab::Wave output{rate, samples};
        for (auto& value : output.samples) value = float(value * gain);
        lab::write(dir / (name + ".wav"), output);
    };
    std::ofstream out(dir / "levels.csv"), timing(dir / "timing.csv");
    lab::require(out && timing, "Cannot write listening or timing receipts");
    out << std::setprecision(10) << "label,gain,source_scale_V_per_unit,raw_rms,raw_peak,match_gain,"
                                  "matched_rms,matched_peak,removed_FIR_frames\n";
    timing << std::setprecision(10) << "gain,rep,ref_us,gray_us,frames,ref_checksum,gray_checksum\n";
    std::vector<float> dry(input.samples.begin() + begin, input.samples.begin() + end);
    for (auto& v : dry) v /= 8;
    save("dry", dry, 1);
    for (float gain : {0.f, .5f, .95f}) {
        if (probe && gain != .5f) continue;
        Pair m(gain);
        const std::string tag = gain == 0 ? "low" : gain == .5f ? "mid" : "high";
        std::vector<float> a(end - begin), b(end - begin);
        // Advance both from the beginning of the take. Capture the same 9–12 s
        // excerpt after compensating only the known FIR frame delays.
        for (int n = 0; n < end + 48; ++n) {
            const float x = input.samples[n];
            const float ref = m.reference.process(x), gray = m.candidate.process(x);
            if (n >= begin + 48 && n < end + 48) a[n - begin - 48] = ref;
            const int d = m.candidate.latency();
            if (n >= begin + d && n < end + d) b[n - begin - d] = gray;
        }
        m.check();
        const auto sa = soundforge::stats(a), sb = soundforge::stats(b);
        const double target = std::min(soundforge::rmsTarget(std::array{a, b}, .070794578, .89),
                                       16 * std::min(sa.rms, sb.rms));
        const auto emit = [&](const std::string& label, const auto& s, auto stats, int d) {
            const double match = soundforge::rmsGain(stats, target);
            save(label + "-raw", s, 1);
            save(label + "-matched", s, match);
            out << label << ',' << (gain == .95f ? .95 : gain) << ',' << calibration << ','
                << stats.rms << ',' << stats.peak << ',' << match << ',' << stats.rms * match
                << ',' << stats.peak * match << ',' << d << '\n';
        };
        emit(tag + "-SF011", a, sa, 48);
        emit(tag + "-candidate", b, sb, m.candidate.latency());
        if (probe) continue;
        for (int rep = 0; rep < 5; ++rep) {
            Pair timed(gain);
            const auto run = [&](auto& model) {
                double checksum = 0;
                for (int i = begin - 4800; i < begin; ++i) model.process(input.samples[i]);
                const auto start = std::chrono::steady_clock::now();
                for (int i = begin; i < begin + rate; ++i) checksum += std::abs(model.process(input.samples[i]));
                const auto endTime = std::chrono::steady_clock::now();
                return std::pair{std::chrono::duration<double, std::micro>(endTime - start).count(), checksum};
            };
            std::pair<double, double> ref, gray;
            if (rep % 2) {
                gray = run(timed.candidate);
                ref = run(timed.reference);
            } else {
                ref = run(timed.reference);
                gray = run(timed.candidate);
            }
            timed.check();
            timing << (gain == .95f ? .95 : gain) << ',' << rep << ',' << ref.first << ','
                   << gray.first << ',' << rate << ',' << ref.second << ',' << gray.second << '\n';
        }
    }
}
}  // namespace

int main(int argc, char** argv) {
    try {
        lab::require(argc == 3 || argc == 4, "Use <check|alias|measure|audio|audio-quiet|audio-hot> <existing_output_dir> [take03]");
        const std::string action = argv[1];
        const std::filesystem::path out = argv[2];
        std::cout << "Reference instance " << sizeof(Klon) << " B, candidate "
                  << sizeof(KlonGraybox) << " B\n";
        if (action == "check") sanity(out);
        else if (action == "alias") alias(out);
        else if (action == "measure") {
            tones(out);
            intermod(out);
            attacks(out);
        } else if (action == "audio" && argc == 4) audition(argv[3], out, .2, false);
        else if ((action == "audio-quiet" || action == "audio-hot") && argc == 4)
            audition(argv[3], out, action == "audio-quiet" ? .04 : .4, true);
        else throw std::runtime_error("Unknown action");
    } catch (const std::exception& e) {
        std::cerr << e.what() << '\n';
        return 1;
    }
}
