"""Linear bench reference, SI, harmonic convention exp(+j omega t)."""
import math
import cmath
import json
from pathlib import Path


_RATINGS = json.loads(Path(__file__).with_name("parameters.json").read_text())["page_1"]


def v650_rigid(hz, voltage, *, resistance, inductance, force_factor, damping,
               load_impedance=0j, source_impedance=0j):
    """Fixed-body baseline. Caller supplies operating-point coil and loss parameters."""
    return response(hz, voltage, resistance, inductance, force_factor,
                    _RATINGS["moving_mass_kg"], _RATINGS["stiffness_N_per_m"],
                    damping, load_impedance, source_impedance)


def response(hz, voltage, resistance, inductance, force_factor, mass, stiffness,
             damping, load_impedance=0j, source_impedance=0j):
    """Bench load impedance is F/v. Caller supplies all electrical parameters."""
    values = (hz, voltage, resistance, inductance, force_factor, mass, stiffness,
              damping, load_impedance, source_impedance)
    if not all(cmath.isfinite(x) for x in values):
        raise ValueError("Expected finite phasors and parameters")
    if complex(source_impedance).real < 0:
        raise ValueError("Expected passive source impedance")
    if hz <= 0 or min(resistance, force_factor, mass, stiffness) <= 0:
        raise ValueError("Positive frequency, R, force factor, mass and stiffness required")
    if inductance < 0 or damping < 0 or complex(load_impedance).real < 0:
        raise ValueError("Expected passive bench parameters")
    s = 2j * math.pi * hz
    mechanical = mass*s + damping + stiffness/s + load_impedance
    if abs(mechanical) == 0:
        raise ValueError("Undamped mechanical singularity")
    terminal_impedance = resistance + inductance*s + force_factor**2/mechanical
    current = voltage/(source_impedance + terminal_impedance)
    velocity = force_factor*current/mechanical
    return dict(mechanical_impedance=mechanical, terminal_impedance=terminal_impedance, current=current,
                velocity=velocity, displacement=velocity/s, acceleration=s*velocity,
                electromagnetic_force=force_factor*current,
                load_force=load_impedance*velocity, back_emf=force_factor*velocity)


def sine_acceleration_ceiling(hz, stroke_pp, peak_velocity, peak_acceleration):
    """Kinematic upper bound only, in m/s² peak for a sinusoid."""
    w = 2*math.pi*hz
    return min(w*w*stroke_pp/2, w*peak_velocity, peak_acceleration)
