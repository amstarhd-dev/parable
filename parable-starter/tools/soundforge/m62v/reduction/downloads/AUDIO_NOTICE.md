# M62V reduction audition source

Credit Hegel Emmanuel Pedroza Villalobos, Termeh Taheri, Wallace Abreu,
Ryan M. Corey and Iran R. Roman. Guitar-TECHS, ICASSP 2025.
[Dataset](https://zenodo.org/records/14963133) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

The audition uses Player 3 take 03, prepared directly from the original
recording with the repository's `tools/klon_input.py`. Take 11 is a
separate held-out performance prepared by `tools/muff_input.py`.
Both use identical mono source content for the compared models,
10 ms fades at the excerpt boundaries and half a second of zero input
for the decay. The manifest identifies both source hashes and segments.

The 384 kHz native circuit and 2× solver-free model use the same voltage
calibration at each drive. WAVs are 48 kHz mono PCM16. The fixed-gain
pairs use 8 V per full scale. RMS matching applies a single gain per
file, using a shared target, with no equalization, cabinet or extra
distortion. The 2× transport is compensated by its declared 15 frames.
