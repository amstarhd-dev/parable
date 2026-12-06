# Gate A1 source audit

Scope: public documents inspected for the metric V650 plus HPA-K. A public search cannot establish the contents of unpublished service or calibration records.

| Key | Source, revision and locator | Evidence and applicability |
|---|---|---|
| S1 | [Brüel & Kjær BP 2405–12, April 2014](https://em.susu.ru/wp-content/uploads/2017/01/LDS-V650.pdf), pp. 1–2, Performance Parameters, Characteristics, Amplifier Characteristics and footnotes | Primary V650/V651 data. Differentiates HPA-K and PA1000L system columns. Mechanical drawing and mounting options do not supply coil impedance or a loaded frequency response. |
| S2 | [LDS power amplifiers, BU 3077–11, Nov 2015](https://cse.sc.edu/~adowney2/resources/data_sheets/LDS_Power_Amplifiers.pdf), pp. 4–5, PA and HPA-K tables | Primary electrical ratings and test-load qualifications. The HPA-K uses different limits from PA1000L. |
| S3 | [LDS Small Electromagnetic Vibration Systems, BU 3104](https://disensors.com/wp-content/uploads/2019/07/LDS-V555-V650-V721-V780-Small-Electromagnetic-Vibration-Systems-datasheet-bu3104.pdf), July 2017 PDF, pp. 1–3 | Family rating bars on p. 1 compare products, not response versus frequency. P. 2 confirms paired-system ratings. Its DC–4 kHz range differs from the 5 Hz lower limit in S1 and the current product page. P. 3's 70 V DC at 5.5 Ω and 12.73 A full field are for the FPS field circuit. |
| S4 | [HBK V650](https://www.hbkworld.com/en/products/integrated-systems/vibration-testing/shaker-systems/low-force/v650) and [HPA-K](https://www.hbkworld.com/en/products/integrated-systems/vibration-testing/power-amplifiers/lds-amplifiers/lds-hpa-k), unpaginated product descriptions | Cross-check 5 Hz–4 kHz and the intended pairing. Family-specific interlocks are documented, their transient transfer law is not. |
| M1 | [Smallwood, *Characterizing Electrodynamic Shakers*, SAND96-2791C](https://www.osti.gov/servlets/purl/463651), abstract and two-port characterization | Synchronized terminal V/I, armature acceleration, known loads and force/apparent mass support identification. No serial-specific V650 fit used. |
| M2 | [*Lumped parameter modelling and methodology for extraction of model parameters for an electrodynamic shaker*](https://doi.org/10.1177/0263092317693511), equivalent circuits and known-mass method | Supports separating coil and table via an internal spring/damper and comparing shifted impedance peaks. No transfer of its example coefficients. |
| P1 | [Ling Dynamic Systems, US4641050](https://patents.justia.com/patent/4641050), abstract and claims; [US20050099084A1](https://patents.google.com/patent/US20050099084A1/en), armature description | Design context for a coil-carrying structure and suspension. No evidence these drawings define this V650 winding material, moving mass split or stiffness. |

The search covered model-number variants, armature DC resistance, blocked impedance, force factor, installation/operating/service/maintenance manuals, amplifier output impedance and calibration experiments. Available manufacturer material describes ratings, interfaces and cooling. No accessible V650/V651 service schematic with authenticated moving-coil constants, phase-calibrated terminal sweeps, synchronized load/velocity runs, or dynamic HPA-K trip/reset curve was located. No manufacturer contact or physical test was performed. Third-party V550-series service material and the similarly named Crest/Yamaha audio amplifiers do not identify this configuration.

PDF SHA-256 for S1, S2 and S3 respectively:

    92931cd900664b83a09e3684c006eae2837f1251de88c0aea4802b45a833ea42
    556a499f0b05aa4bdd5119f3506120a7cf34388136a66b6585dca198895ca58b
    dd7848464fa805a1a681a1d4055981c065ce6a865bcf6356cebb5b4945bd5144

Reference links only; no manufacturer diagrams or literature are redistributed.
