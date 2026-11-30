# Guitar sources and processing

Hegel Emmanuel Pedroza Villalobos, Termeh Taheri, Wallace Abreu, Ryan M. Corey
and Iran R. Roman. *Guitar-TECHS: An Electric Guitar Dataset Covering
Techniques, Musical Excerpts, Chords and Scales Using a Diverse Array of
Hardware*, ICASSP 2025. Player 3 direct-input performances 11 and 03,
CC BY 4.0. [Dataset record 14963133](https://doi.org/10.5281/zenodo.14963133) ·
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

Prepare take11 using the existing `tools/muff_input.py`. Prepare take03
using `tools/klon_input.py` from the same P3 music archive. Both keep
channel 0 of dual-mono PCM24 and quantize to PCM16. Take03 is trimmed to
the first 20 seconds. Verified prepared audio hashes follow.

- Take11 `f0299640eaebf29328716567fbf60e0a5639e916ed5d2f81bf37b8ef032ab2bc`
- Take03 `75ae5e73c72e6774fb75e6318dc91ba66347fb65290949e947144033eb648f52`

Diagnostic pairs contain four seconds of guitar. Fresh pairs contain three
seconds. Each includes .75 seconds of tail, with known transport removed
(52 frames for approved REC016, 48 and 50 for the two candidates). Software calibration is
.2 V peak for full take11 and .3 V for take03. Raw gain is unity. The matched
versions use one RMS gain per output, with a 16× gain ceiling and no
cabinet, amplifier, EQ or compressor. No fault voice is included.
