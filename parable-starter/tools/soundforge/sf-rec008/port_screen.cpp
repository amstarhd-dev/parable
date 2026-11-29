#include "klon_graybox.h"
#include "lab_wav.h"

#include <algorithm>
#include <cmath>
#include <iomanip>
#include <iostream>

namespace soundforge {
struct KlonFirTest {
    static std::array<unsigned, 5> terms(const KlonGraybox& effect) {
        const auto row = [](const auto& a) { return unsigned(std::count(a.begin(), a.end(), 0.f)); };
        const auto& c = effect.modes_[0].response[KlonGraybox::Clip];
        const auto& d = effect.modes_[0].response[KlonGraybox::Drive];
        const auto& r = effect.modes_[1].response[KlonGraybox::Clip];
        const auto products = [&](const auto& a, const auto& b) {
            unsigned count = 0;
            for (unsigned k=0; k<=KlonGraybox::Guitar; ++k)
                count += a[k] != 0 && a[k] == b[k];
            return count;
        };
        return {row(c), row(d), row(r), products(c,d), products(c,r)};
    }
};
}

int main() {
    using namespace soundforge;
    std::cout << std::setprecision(10);
    std::cerr << "gain,treble,level,clip_normal_zero_terms,drive_normal_zero_terms,clip_rail_zero_terms,normal_nonzero_shared_products,clip_modes_nonzero_shared_products\n";
    for (float g : {0.f,.02f,.23f,.5f,.78f,.95f,1.f}) {
        for (float t : {0.f,.14f,.5f,.79f,1.f}) {
            for (float l : {0.f,.31f,.5f,.88f,1.f}) {
                KlonGraybox b;
                lab::require(b.prepare(g,t,l,2), "Prepare");
                const auto z = KlonFirTest::terms(b);
                std::cerr << g << ',' << t << ',' << l << ',' << z[0] << ',' << z[1] << ',' << z[2] << ',' << z[3] << ',' << z[4] << '\n';
            }
        }
    }
    std::cout << "mode,gain,input_peak_V,ticks,ordered_minus_factored_open_terms,lookup_differences,"
                 "rail_comparison_differences,max_open_error_V,max_lookup_error_V,max_drive_error_V,"
                 "max_ordered_drive_V,max_audio_error,relative_RMS_dB,RMS_reference"
                 ",first_audio_diff_frame,worst_frame,rail_count\n";
    for (float g : {0.f,.5f,.95f}) for (float a : {.025f,.4f}) {
        for (unsigned mode : {0u,1u,2u,3u}) {
            KlonGraybox b, c;
            KlonStructure net;
            KlonFir f, u;
            KlonPortProbe p{mode};
            lab::require(b.prepare(g,.5f,.5f,2) && net.prepare(g,.5f,.5f), "Prepare");
            c=b;
            double e=0, r=0, peak=0;
            int first=-1, worst=-1;
            constexpr int count=19200;
            for (int n=0; n<count; ++n) {
                const float x = float(double(a)*std::cos(6.2831853071795864769*(1000*(n%48000)%48000)/48000));
                const double y=b.processFir(x,net,f), z=c.processProbe(x,net,u,p);
                const double delta=std::abs(y-z);
                if (delta && first==-1) first=n;
                if (delta>peak) { peak=delta; worst=n; }
                r+=y*y; e+=delta*delta;
            }
            std::cout << mode << ',' << g << ',' << a << ',' << p.ticks << ',' << p.openChanged
                      << ',' << p.clipChanged << ',' << p.railChanged << ',' << p.maxOpenDelta << ','
                      << p.maxClipDelta << ',' << p.maxDriveDelta << ',' << p.maxOrderedDrive << ','
                      << peak << ',' << (e ? 10*std::log10(e/r) : -300)
                      << ',' << std::sqrt(r/count) << ',' << first << ',' << worst << ',' << c.railEngagements() << '\n';
        }
    }
}
