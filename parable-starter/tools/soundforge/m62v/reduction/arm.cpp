#include "reduced.h"

static m62v_reduced::Model<M62V_FACTOR> model;

extern "C" void reset_circuit() {
    // Static, trivially copyable state with zero as the declared reset value.
    auto* bytes = reinterpret_cast<volatile unsigned char*>(&model);
    for (unsigned i=0; i<sizeof(model); ++i) bytes[i]=0;
}

extern "C" void render_block(const float* input, float* out, unsigned count) {
    for (unsigned i=0; i<count; ++i) {
        const auto ports = model.step(input[i]);
        out[2*i] = ports.mic;
        out[2*i+1] = ports.aux;
    }
}
