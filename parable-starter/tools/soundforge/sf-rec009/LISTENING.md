# LabRAT recovery A/B

These are 6-second pairs from the same Guitar-TECHS take03 performance. A_reference is merged LabRAT. B_recovered is the C++ candidate in the Seed3 comparison build. Prefixes 1, 2, and 3 select Distortion .02, .35, and .9, all with Filter .5 and Volume .7.

Use the matched pair for a direct listening comparison. Both models receive the same DI, scaled using the full 20-second source's 0.2 V peak calibration. The raw WAVs use the model's jack/4 output without gain matching. The matched WAVs add only pairwise RMS matching to −24 dBFS with a shared peak ceiling. Both use the same 48-frame FIR transport and start at the same source sample. No cab, amp, EQ, fades or time alignment were added. The dry file is the same PCM16 source excerpt without model calibration. The full-length numerical comparison is documented in the PR.

Guitar-TECHS take03, Player 3. Credit Hegel Emmanuel Pedroza Villalobos, Termeh Taheri, Wallace Abreu, Ryan M. Corey, and Iran R. Roman. CC BY 4.0. Changes include channel selection, quantization, excerpting, model processing, and the explicit level adjustment in matched files. Source and rights are documented in AUDIO_NOTICE.md. [Original record](https://zenodo.org/records/14963133) · [License](https://creativecommons.org/licenses/by/4.0/)
