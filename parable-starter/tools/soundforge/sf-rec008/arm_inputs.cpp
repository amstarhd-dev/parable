#include "klon_graybox.h"
#include <cstdio>
#include <type_traits>

using soundforge::KlonGraybox;
using soundforge::KlonStructure;

static_assert(sizeof(KlonGraybox) == 7900 && sizeof(KlonStructure) == 408);
static_assert(std::is_trivially_copyable_v<KlonGraybox> && std::is_trivially_copyable_v<KlonStructure>);

int main() {
    for (float gain : {0.f, .5f, .95f}) {
        KlonGraybox effect;
        KlonStructure net;
        if (!effect.prepare(gain, .5f, .5f) || !net.prepare(gain, .5f, .5f)) return 1;
        if (std::fwrite(&effect, sizeof(effect), 1, stdout) != 1 ||
            std::fwrite(&net, sizeof(net), 1, stdout) != 1) return 2;
    }
}
