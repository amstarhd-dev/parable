#include "rate.h"
#include "recovered.h"
extern "C" {
unsigned char frozen_bytes[sizeof(parable::dsp::RecoveredRat)];
unsigned char ordinary_bytes[sizeof(parable::dsp::RateRat<2>)];
unsigned char local_bytes[sizeof(parable::dsp::RateRat<4,true>)];
}
