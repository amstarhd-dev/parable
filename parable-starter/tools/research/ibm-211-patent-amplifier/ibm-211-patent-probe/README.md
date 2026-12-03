# IBM patent amplifier listening probe

A preliminary ngspice transcription of the voice-record circuit in Figure 4 of [US3417202A](https://patentimages.storage.googleapis.com/6c/df/d8/ce10123dd201cf/US3417202.pdf#page=2). The tap feeds a 27 Ω recording load and the head feed network. The recording uses the green transformer tap, with the record volume at 50% of its electrical range. The runs use ideal supplies, linear coupled inductors, an assumed 180 Ω microphone source, generic low-junction-voltage PNP models, and a resistive stand-in for the head. The 5 nF assignment in the T2 feedback branch is a reading of the patent drawing. The winding values, turns ratios and transistor characteristics are assumptions. The alternate case varies several of these assumptions together. Tape, playback, the indicator lamp and digital read/write modes are outside this run.

The audition concatenates four four-second renders with half-second gaps. Short splice fades and RMS matching are the only processing before MP3 encoding.

| Starts at | Configuration | Input RMS |
| --- | --- | ---: |
| 0.0 s | Nominal | 0.3 mV |
| 4.5 s | Nominal | 3 mV |
| 9.0 s | Nominal | 30 mV |
| 13.5 s | Alternate | 30 mV |

The input is the first four seconds of Parable's prepared 48 kHz take03-late20s.wav, beginning 9.28 s into P3_music/audio/directinput/directinput_03.wav from [Guitar-TECHS](https://zenodo.org/records/14963133) by Hegel Emmanuel Pedroza Villalobos, Termeh Taheri, Wallace Abreu, Ryan M. Corey and Iran R. Roman, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Prepared WAV SHA-256 `e6f6c8736d2cf31b11bf3c37a14fad47f4d5a40a8b28e0c7cb6f7bbe7afe63a4`. The script resamples the drive to 24 kHz and uses linear interpolation for the simulation.

Reproduce with Python 3, NumPy, SciPy and ngspice with its XSPICE analog models. The discovery run used ngspice 44.2. For an unpacked ngspice installation, set NGSPICE_ANALOG_MODEL to the path of analog.cm. The output directory also receives the uncompressed WAV and per-run voltage traces.

```sh
python3 probe.py take03-late20s.wav ./results /path/to/ngspice
```
