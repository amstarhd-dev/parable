#include "structure.h"

#include <algorithm>
#include <cmath>
#include <limits>

namespace soundforge {
namespace {
constexpr double kRate = 96000.;
constexpr double g(double ohms) { return 1. / ohms; }

struct Block {
    double a, b, c, d;
    double inverseDet() const { return 1 / (a*d - b*c); }
    double condition() const {
        const double n = std::max(std::abs(a) + std::abs(b), std::abs(c) + std::abs(d));
        const double nInv = std::max(std::abs(d) + std::abs(b), std::abs(c) + std::abs(a));
        return n * nInv / std::abs(a*d - b*c);
    }
};
}

bool KlonStructure::prepare(float gain, float treble, float level) noexcept {
    const auto valid = [](float x) { return x >= 0 && x <= 1; };
    if (!valid(gain) || !valid(treble) || !valid(level)) return false;
    const double G = gain, T = treble, L = level;
    muted = level == 0;
    std::array<double, 16> k{};
    // Same ordering as the frozen preparation. The last cap is FF1.
    auto cap = [&](int i, double farads, double series = 0) {
        k[i] = 1 / (series + 1 / (2*kRate*farads));
        uScale[i] = float(2*(1-series*k[i]));
        zScale[i] = float(2*series*k[i]-1);
    };
    const double rt = 4700 + 10000*T, rb = 1800 + 10000*(1-T);
    const double tw0 = rt/(rt+rb), tw1 = rb/(rt+rb);
    cap(0,100e-9,11000); cap(1,4.7e-6); cap(2,100e-9); cap(3,68e-9);
    cap(4,68e-9); cap(5,390e-9,1000); cap(6,82e-9); cap(7,390e-12);
    cap(8,1e-6,1000); cap(9,1e-6); cap(10,2.2e-9,22000); cap(11,27e-9,12000);
    cap(12,820e-12); cap(13,3.9e-9,rt*rb/(rt+rb)); cap(14,4.7e-6,560);
    cap(15,1e-6);

    const double preToDp = g(10000)+k[4], preToFf = g(1500);
    const double ffDen = preToFf+g(15000)+k[15];
    // Use the branch resistance form of the divider for Gain=0 exactly.
    const double dpDen = 1 + 100e3*G*preToDp;
    const double dpPre64 = 100e3*G*preToDp/dpDen, dpZ64 = -100e3*G*k[4]/dpDen;
    const double ffPre64 = preToFf/ffDen, ffZ64 = k[15]/ffDen;
    bufferGain = float(k[0]/(g(1e6)+k[0]));
    dpPre = float(dpPre64); dpZ = float(dpZ64); ffPre = float(ffPre64); ffZ = float(ffZ64);

    // Ideal drive amp: normal mode imposes dm = dp; rail mode imposes dout = r.
    const double fbG = g(2000+100e3*(1-G)), dmFb = g(15000)+k[6], dmDrive = g(422e3)+k[7];
    const double fbDen = fbG+dmFb, feedbackLoad = fbG*dmFb/fbDen;
    const double fbZCurrent = fbG*k[6]/fbDen;
    const double driveGain64 = 1+feedbackLoad/dmDrive;
    const double dmDen = dmDrive+feedbackLoad;
    feedbackDm = float(dmFb/fbDen); feedbackZ = float(k[6]/fbDen);
    driveDp = float(driveGain64); driveZ6 = float(fbZCurrent/dmDrive); driveZ7 = float(-k[7]/dmDrive);
    dmRail = float(dmDrive/dmDen); dmZ6 = float(-fbZCurrent/dmDen); dmZ7 = float(k[7]/dmDen);

    // Wiper Thevenin relation, safe at either endpoint with r == 0.
    const double w = 1-G, r = 100e3*G*(1-G);
    const double wLoad = k[10]+k[11]+g(27000), wDen = 1+r*wLoad;
    const double pcu = g(5100)+k[3];
    const Block core{k[2]+pcu+preToDp*(1-dpPre64)+preToFf*(1-ffPre64), -pcu,
                     -pcu, pcu+g(1500)+g(100e3)+k[5]+w*w*wLoad/wDen};
    const double cInv = core.inverseDet(), a = core.d*cInv, b = -core.b*cInv,
                 c = -core.c*cInv, d = core.a*cInv;
    const double prePost64 = b*w*k[10]/wDen, upperPost64 = d*w*k[10]/wDen;
    const double wiperUpper64 = w/wDen, wiperRhs64 = r/wDen;
    const double wiperPost64 = wiperUpper64*upperPost64+wiperRhs64*k[10];
    prePre = float(a); preUpper = float(b); upperPre = float(c); upperUpper = float(d);
    prePost = float(prePost64); upperPost = float(upperPost64); wiperPost = float(wiperPost64);
    wiperUpper = float(wiperUpper64); wiperRhs = float(wiperRhs64);
    preBuffer = float(k[2]); preZ3 = float(k[3]); preZ4 = float(k[4]+preToDp*dpZ64);
    preZ15 = float(preToFf*ffZ64); upperZ3 = float(-k[3]); upperZ5 = float(k[5]);
    upperW = float(w/wDen); wiperPostRhs = float(k[10]); wiperZ11 = float(-k[10]);
    wiperZ12 = float(-k[11]);

    // Schur complement of Pre, CleanUpper and CleanWiper leaves Post and Clip.
    const double pDen = k[9]+g(47000)+k[10]*(1-wiperPost64);
    const double pClip = k[9]/pDen;
    const double dPost = driveGain64*dpPre64*prePost64;
    const double clipFeed = k[9]+k[8]*dPost;
    const double cDen = k[8]+k[9]-clipFeed*pClip;
    const double cRailDen = k[8]+k[9]-k[9]*pClip;
    postClip = float(pClip); postWiper = float(k[10]/pDen);
    postZ9 = float(-k[9]/pDen); postZ10 = float(k[10]/pDen);
    drivePost = float(dPost); clipR = float(1/cDen); clipRrail = float(1/cRailDen);
    clipDriveGain = float(k[8]); clipRailGain = float(k[8]);
    clipPostGain = float(clipFeed); clipPostRail = float(k[9]);
    clipZ8 = float(-k[8]); clipZ9 = float(k[9]);

    const double sDen = g(392e3)+k[12];
    sumFF = float(-g(15000)/sDen); sumPost = float(-g(47000)/sDen);
    sumWiper = float(-(g(27000)+k[11])/sDen);
    sumZ12 = float(-k[11]/sDen); sumZ13 = float(-k[12]/sDen);
    const double tDen = g(100e3)+k[13]*tw1;
    toneSum = float(-(g(100e3)+k[13]*tw0)/tDen); toneZ = float(k[13]/tDen);
    toneUpper = float(tw0); toneLower = float(tw1);

    // Fold the unloaded 560/68k wire between the bypass HP node and the jack.
    // Then eliminate the level-pot wiper branch, including exact wire endpoints.
    const double jp = g(68e3), jb = g(68e3+560), jSum = g(100e3)+g(1e6)+jp+jb;
    const double lr = 10000*L*(1-L), jDen = 1+lr*jSum;
    const double jLevel = (L+lr*jp)/jDen, jBypass = lr*jb/jDen;
    const Block output{k[1]+g(100e3)+jb-jb*jBypass, -jb*jLevel,
                       -L*jb+(L*jSum-jp)*jBypass,
                       k[14]+g(10000)+jp-L*jp+(L*jSum-jp)*jLevel};
    const double oInv = output.inverseDet();
    bypassBypass = float(output.d*oInv); bypassLevel = float(-output.b*oInv);
    levelBypass = float(-output.c*oInv); levelLevel = float(output.a*oInv);
    bypassBuffer = float(k[1]); levelTone = float(k[14]);
    jackBypass = float(jBypass); jackLevel = float(jLevel);

    condCore = core.condition(); condOutput = output.condition();
    minDenominator = std::min({1/cInv, 1/oInv, cDen, cRailDen, pDen, ffDen, dpDen,
                              fbDen, dmDen, wDen, sDen, tDen, jDen});
    return minDenominator > 0 && std::isfinite(condCore) && std::isfinite(condOutput) &&
           clipR > 0 && clipRrail > 0 && std::isfinite(clipR) && std::isfinite(clipRrail);
}

KlonStructure::Open KlonStructure::open(const State& z) const noexcept {
    const float buffer = bufferGain*(z[0]+z[16]);
    const float w = wiperZ11*z[10]+wiperZ12*z[11];
    const float qPre = preBuffer*(buffer-z[2])+preZ3*z[3]+preZ4*z[4]+preZ15*z[15];
    const float qUpper = upperZ3*z[3]+upperZ5*z[5]+upperW*w;
    const float pre = prePre*qPre+preUpper*qUpper;
    const float upper = upperPre*qPre+upperUpper*qUpper;
    const float wiper = wiperUpper*upper+wiperRhs*w;
    const float post = postWiper*wiper+postZ9*z[9]+postZ10*z[10];
    const float dp = dpPre*pre+dpZ*z[4];
    const float drive = driveDp*dp+driveZ6*z[6]+driveZ7*z[7];
    const float h = clipZ8*z[8]+clipZ9*z[9];
    return {buffer,pre,upper,wiper,drive,post,
            clipR*(clipDriveGain*drive+clipPostGain*post+h),
            clipRrail*(clipPostRail*post+h)};
}

KlonStructure::Nodes KlonStructure::solve(const State& z, const Open& o, float clip,
                                         float rail, bool onRail) const noexcept {
    const float post = o.post+postClip*clip;
    const float pre = o.pre+prePost*post, upper = o.upper+upperPost*post;
    const float wiper = o.wiper+wiperPost*post;
    const float dp = dpPre*pre+dpZ*z[4];
    const float drive = onRail ? rail : o.drive+drivePost*post;
    const float dm = onRail ? dmRail*rail+dmZ6*z[6]+dmZ7*z[7] : dp;
    const float fb = feedbackDm*dm+feedbackZ*z[6];
    const float ff = ffPre*pre+ffZ*z[15];
    const float sum = sumFF*ff+sumPost*post+sumWiper*wiper+sumZ12*z[11]+sumZ13*z[12];
    const float tone = toneSum*sum+toneZ*z[13];
    const float bRhs = bypassBuffer*(o.buffer-z[1]), lRhs = levelTone*(tone-z[14]);
    const float bypass = bypassBypass*bRhs+bypassLevel*lRhs;
    const float top = levelBypass*bRhs+levelLevel*lRhs;
    const float jack = muted ? 0.f : jackBypass*bypass+jackLevel*top;
    return {o.buffer,pre,upper,wiper,dp,dm,fb,drive,clip,post,ff,sum,tone,bypass,top,jack};
}

void KlonStructure::advance(const State& z, const Nodes& v, State& next) const noexcept {
    const std::array<float, 16> u{
        v.buffer-z[16], v.buffer-v.bypass, v.buffer-v.pre, v.pre-v.upper, v.pre-v.drivePlus,
        v.upper, v.feedback-v.driveMinus, v.driveMinus-v.driveOut, v.driveOut-v.clip,
        v.clip-v.post, v.post-v.wiper, -v.wiper, -v.sum,
        toneUpper*v.sum+toneLower*v.tone, v.tone-v.level, v.ff1
    };
    for (unsigned i=0;i<u.size();++i) next[i]=uScale[i]*u[i]+zScale[i]*z[i];
    next[16] = next[17] = next[18] = 0;
}

}  // namespace soundforge
