# Bench calibration input

Use synchronized sinusoidal phasors from a free armature or a known, rigid dummy mass on a laboratory fixture. Record field setting, coil temperature, instrument calibration, polarity, phase timing and test amplitude. Velocity is positive in the force direction. Terminal voltage excludes amplifier drop. Use the same peak or RMS convention for all complex values. This small-signal fit applies below flexible armature behavior; check residuals across frequency and amplitude before assigning a valid band.

CSV header for both independent runs:

    Hz,added_kg,volts_re,volts_im,amps_re,amps_im,m_s_re,m_s_im

Run python3 -B research/kw51/actuator/identify.py training.csv holdout.csv. The voltage equation estimates real R, L and reciprocal Bl. A separate mechanical fit estimates suspension damping with the specified armature mass and stiffness. Retain individual force-balance residuals and measurement uncertainties in subsequent characterization. The tool reports normalized complex RMS error on withheld terminal-current and velocity observations, rejects rank-deficient or passive-sign-inconsistent fits and permits separate loads. A well-conditioned fit can still be biased by velocity phase error, temperature drift, moving cable mass or a compliant attachment. Real measurements and uncertainty intervals remain outstanding.

The published FPS 70 V/5.5 Ω entry in BU 3104 p. 3 describes the DC field supply. It does not identify the moving drive coil. Source: https://www.bksv.com/-/media/literature/Product-Data/bu3104.ashx .
