#include "klon_graybox.h"
#include "lab_wav.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <complex>
#include <iomanip>
#include <iostream>

int main() {
    using namespace soundforge;
    using Complex = std::complex<double>;
    constexpr int rate = 48000, excitation = 7300, count = 19200, warmup = 4800;
    constexpr double tau = 6.2831853071795864769;
    // The same diagnostic bins as the PR96 0.4 V alias screen.
    constexpr std::array<int, 6> bins{7300, 11500, 3100, 4200, 18800, 21900};
    KlonGraybox approved, structured, candidate;
    KlonStructure network;
    KlonFir fir;
    lab::require(approved.prepare(.95f,.5f,.5f) && network.prepare(.95f,.5f,.5f), "Prepare");
    candidate = structured = approved;
    std::array<std::array<Complex, bins.size()>,3> projections{};
    for (int n = 0; n < warmup + count; ++n) {
        const double t = tau * (n % (rate / 100)) / rate;
        const float x = .4f * float(std::cos(excitation * t));
        const std::array<float,3> y{approved.process(x), structured.processStructured(x,network),
                                    candidate.processFir(x,network,fir)};
        if (n < warmup) continue;
        for (unsigned k=0; k<bins.size(); ++k) {
            const Complex phase = std::polar(1., -bins[k] * t);
            for (unsigned model=0; model<y.size(); ++model)
                projections[model][k] += double(y[model]) * phase;
        }
    }
    std::cout << "bin_hz,approved_dBc,structured_dBc,optimized_dBc,delta_vs_approved_dBc,delta_vs_structured_dBc\n"
              << std::setprecision(9);
    const auto db = [](double x) { return 20 * std::log10(std::max(x, 1e-15)); };
    for (unsigned k=0; k<bins.size(); ++k) {
        std::cout << bins[k];
        for (const auto& model : projections)
            std::cout << ',' << db(std::abs(model[k]) / std::abs(model[0]));
        for (unsigned ref=0; ref<2; ++ref) {
            const double error = std::abs(projections[2][k]-projections[ref][k]) / std::abs(projections[ref][0]);
            lab::require(error < 1e-4, "Alias screen complex error");
            std::cout << ',' << db(error);
        }
        std::cout << '\n';
    }
}
