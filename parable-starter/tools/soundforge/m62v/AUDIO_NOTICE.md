# M62V listening example

The raw and matched AUX renders use the same Guitar-TECHS Player 3
direct-input performance 03. Credit Hegel Emmanuel Pedroza Villalobos,
Termeh Taheri, Wallace Abreu, Ryan M. Corey and Iran R. Roman.
Guitar-TECHS, ICASSP 2025. [Dataset](https://zenodo.org/records/14963133) ·
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

The source is the verified Guitar-TECHS DI prepared directly from the
original 24-bit recording by `tools/klon_input.py`. The manifest in the ZIP
gives the prepared input hash. This lab takes the first eight seconds,
applies 10 ms fades to both excerpt boundaries and adds one second of
zero input for the tail. The clips use the 384 kHz native circuit and
polyphase conversion to 48 kHz. The nominal and overload input peaks
are .004 V and 1 V. [Source archive](https://zenodo.org/api/records/14963133/files/P3_music.zip/content)
The raw AUX copies share a divisor of 8 V per full scale. The matched
copies and the matched dry use one whole-clip RMS gain per file with
a common .85 full-scale peak ceiling. Exact gains are in the manifest.
The recording has no cabinet or post-render EQ.
