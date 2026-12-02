#include "model.h"
#include <cstdio>

#ifdef M62V_FLOAT
using Voltage = float;
#else
using Voltage = double;
#endif

int main() {
    M62V<Voltage> model;
    model.reset();
    double source;
    while (std::fread(&source, sizeof(source), 1, stdin) == 1) {
        const auto sample = model.tick(Voltage(source));
        const double ports[] = {sample.mic, sample.aux, sample.control, sample.q4c, sample.q8c};
        if (std::fwrite(ports, sizeof(double), 5, stdout) != 5)
            return 1;
    }
    std::fprintf(stderr, "iterations=%u unsettled=%u rejected=%u\n",
                 model.iterations, model.unsettled, model.rejected);
    return std::ferror(stdin) ? 1 : 0;
}
