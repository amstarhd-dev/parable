# Coupled bench reference

The rigid-body routine in bench.py remains the baseline. The optional extension flexible.py accepts complex blocked terminal impedance Zb(f,T), positive reciprocal force factor b at the measured field, and a passive table load ZL = delivered force / table velocity. Phasors use exp(jωt); RMS amplitudes are used for power and validation.

Let m1 be coil-side mass and m2 table-side mass, s = jω, suspension Zs = cs + ks/s, and internal link Zf = cf + kf/s. Velocities vc and vt are relative to an assumed fixed machine body. Suspension attachment to the coil-side node is a model topology assumption. For coil force F = bI,

    (s m1 + Zs + Zf) vc − Zf vt = F
    −Zf vc + (s m2 + ZL + Zf) vt = 0
    Vterminal = Zb I + b vc
    Vsource = Vterminal + Zout I

For coil driving-point mobility Ycc = vc/F, Zin = Zb + b²Ycc. Reaction on the body is Zs vc − bI. Delivered load force is ZL vt. Table displacement is vt/s and acceleration is s vt. An open mechanical port can have substantial table velocity and zero delivered load force. This is a bench boundary condition, not the massive-structure limit.

At frequencies where the coil and table move together, their masses sum and the model reduces to the rigid equation. With a fixed body, the unloaded rigid support resonance follows sqrt(ks/(m1+m2)). With a sufficiently stiff internal mode, the relative-motion frequency approaches sqrt(kf(1/m1+1/m2)) in rad/s. Solve the two-body eigenproblem when suspension coupling matters. The vendor's 3.8 kHz figure cannot determine all three of mass partition, internal stiffness and loss. A rigid added dummy mass modifies the table impedance by s·m_added. A compliant specimen adds its own poles. None of these operations identifies the V650's actual modal residue.

R(T) = Rref[1 + α(T−Tref)] describes a local linear resistance law. Supply α and Rref from measurements. Zb may be supplied frequency by frequency; R+sL is a baseline when the blocked measurements support it. The framework takes b(field,T) per operating point; no magnetic saturation curve is assumed. The data needed to separate back EMF from terminal loss are recorded in UNCERTAINTY_REGISTER.md.

## First executable milestone

Call `bench.v650_rigid(hz, voltage, resistance=Re, inductance=Le, force_factor=Bl, damping=Rms, load_impedance=ZL)` with RMS phasors. The function reads the 2.24 kg and 15,800 N/m baselines from parameters.json. The unloaded undamped estimate is 13.37 Hz. With s = j2πf, Zm = sM + Rms + K/s + ZL and Zin = Re + sLe + (Bl)²/Zm. At a fixed terminal voltage, changing ZL changes current as well as velocity. With a passive load and fixed body the mean terminal power equals Re|I|² + (Rms + Re{ZL})|v|², where Re{·} denotes the real part.

Run `python3 -m unittest discover -s research/kw51/validation -v` from the repository root, followed by `python3 research/kw51/actuator/gate_a1_checks.py -v` for the two-body extension. The rigid tests use synthetic electrical parameters. An independent time-domain comparison is in `validation/check_time_domain.py`.

## Identification and uncertainty

The original CSV and CLI continue to work. For the A1 workflow add run_id, sigma_V, sigma_A and sigma_m_s to every observation in both files. Sigmas are positive one-standard-deviation errors of each real and imaginary component in that channel's units, not relative percentages. Use one stable sign/time reference, fixed field, temperature and amplitude regime, and a different acquisition run for holdout. Measure complex terminal V/I and table velocity, including fixture mass. Restrict rigid-model training to the band in which coil and table co-motion is credible. Supply a separate calibration or covariance model for shared delays and systematic errors before using the nominal intervals as a confidence claim.

    python3 identify.py training.csv holdout.csv --uncertainty > result.json

Column-scaled real/imaginary equations reject rank loss, condition number above 10⁶, and nonpositive parameter estimates. The 10⁶ limit is a numerical policy. The uncertainty report perturbs training AND holdout observations independently, refits 500 times with a fixed seed, and reports parameter percentiles and per-frequency complex residuals of current and velocity. Over 5% rejected draws invalidate the fit. The nominal fit remains an unweighted equation fit; the simulated intervals quantify sensitivity to the supplied independent normal instrument errors. They exclude model discrepancy, errors in known mass/stiffness, systematic timing errors and errors-in-variables bias. Supply traceable, repeated measurements and compare independent load conditions before a device claim.

At each held-out frequency all four real/imaginary residual components must lie within 2.50 propagated standard deviations. This is a per-frequency normal-approximation screening rule (approximately 95% family coverage by Bonferroni), not a confidence band across the whole spectrum. Report passing tested frequencies. Without sweep density sufficient to resolve intervening peaks, interpolation is unauthorized by the evidence. No measured points currently qualify. The synthetic held-out outlier demonstrates that the workflow rejects a bad high-frequency prediction.

## Identifying the internal link independently of coil constants

For a fixed body and bare table, let r₀ = vc/vt. Repeat at the same frequency with a known rigid table mass Δm to obtain r₁. Both channels must measure axial velocity with the same sign and phase reference, at locations representing the two model coordinates. The table equation gives r₀ − 1 = s mt/Zf and r₁ − r₀ = s Δm/Zf. Therefore the link impedance is Zf = s Δm/(r₁ − r₀), table mass is mt = Δm (r₀ − 1)/(r₁ − r₀), and coil mass is 2.24 kg minus mt. The real part of Zf gives link damping; −ω Im(Zf) gives link stiffness. This inversion cancels input force, electromagnetic damping and suspension impedance under the assumed topology. A lone table or electrical resonance width combines several loss paths.

The helper identify_flex_pair returns the raw point estimates. In laboratory use, measure a sweep with sufficient ratio-shift signal above repeatability, check that the mass estimate is real and positive within uncertainty, and that link stiffness and damping are positive and stable across frequency. A rigid sensor or adapter permanently on the table contributes to the inferred bare table mass and must be accounted for. An independent third mass can test predictions.

For an undamped mode with coil/table shape φ and mass matrix M, the coil-force to table-displacement modal coefficient is φt φc/(φᵀ M φ), in kg⁻¹. The coil driving-point coefficient is φc²/(φᵀ M φ). Either follows from the eigenvectors once masses and stiffnesses are identified. Absolute voltage-to-motion coupling also requires Bl and terminal impedance. The nominal 3.8 kHz alone provides neither a residue nor a decay time.
