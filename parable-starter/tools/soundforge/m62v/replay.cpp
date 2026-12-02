#include "model.h"

#ifdef M62V_FLOAT
using Voltage = float;
#else
using Voltage = double;
#endif

static M62V<Voltage> model;
extern "C" void reset_circuit() { model.reset(); }

extern "C" void render_block(const float* input, float* aux, unsigned count) {
    for (unsigned i = 0; i < count; ++i)
        aux[i] = float(model.tick(Voltage(input[i])).aux);
}

extern "C" unsigned iterations() { return model.iterations; }
extern "C" unsigned unsettled() { return model.unsettled; }
extern "C" unsigned rejected() { return model.rejected; }
