#include "recovered.h"

#include <cstdio>
#include <type_traits>

// The emulator calls Rat's constructor on the candidate's first subobject.
static_assert(std::is_standard_layout_v<parable::dsp::RecoveredRat>);
static_assert(sizeof(parable::dsp::RatCircuit)==256);
static_assert(std::is_trivially_copyable_v<parable::dsp::RatCircuit>);

int main() {
    const parable::dsp::RatCircuit circuit;
    return std::fwrite(&circuit,sizeof(circuit),1,stdout)==1 ? 0:1;
}
