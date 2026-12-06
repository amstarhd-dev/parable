# Evidence record

Source checkout at 767a3c402b972fc20df8aea0729adf794f4b7a38. Changes under research/kw51 only. The baseline registry validated all 13 existing assets. The C++ Release build used CMake 3.31.10. No target attached and no musical audition.

The three bench tests cover energy balance/reciprocity, terminal and mechanical limits and manufacturer rating arithmetic. Independently integrating the synthetic electrical/mechanical differential equations at 37 Hz and demodulating the steady response gave relative complex errors below 5e-13 for current, displacement and velocity. Run python3 -B research/kw51/validation/check_time_domain.py with SciPy and NumPy. This checks phase as well as amplitude for the synthetic parameters. It is not a test of a physical V650.

BU 3077 p. 5 specifies HPA-K full-power bandwidth 20 Hz–5 kHz. DC–10 kHz describes modulation range. 1 V RMS differential input corresponds to 100 V RMS nominal output. The 5 kVA/50 A/100 V combination implies a 2 Ω matched resistive test load. The sine checker covers that rating and returns an out-of-rating indication for overload. It does not extrapolate the protection waveform. Reproduction: python3 -B research/kw51/validation/test_amplifier.py.

Release baseline: GNU C++ 14.2.0, CMake 3.31.10. All 40/40 CTest tests passed, total elapsed 230.89 s. The isolated KW51 unittest discovery ran seven tests, all passing. The time-domain comparison is a separate executable check. Run python3 -B -m unittest discover -s research/kw51/validation to exercise all seven. These are host-side results only.
