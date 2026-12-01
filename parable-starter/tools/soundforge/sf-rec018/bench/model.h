#pragma once

extern "C" {
extern float loc_fixture_output[];
extern unsigned loc_fixture_faults;

void loc_prepare(float amount, unsigned leaky) noexcept;
void loc_register(float amount) noexcept;
float loc_process(float input) noexcept;
void loc_fixture(unsigned mode) noexcept;
}
