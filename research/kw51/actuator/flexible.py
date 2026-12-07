"""Small-signal fixed-body bench model. Phasors use exp(+j omega t)."""
import math
import numpy as np

def winding_resistance(r_ref, alpha, delta_kelvin):
    r = r_ref * (1 + alpha * delta_kelvin)
    if not np.isfinite([r_ref,alpha,delta_kelvin,r]).all() or min(r_ref,r)<=0:
        raise ValueError("Invalid winding resistance or temperature")
    return r

def solve(hz, volts, *, coil_mass, table_mass, suspension_k, suspension_c,
          flex_k, flex_c, bl, blocked_impedance, load=0j, source=0j):
    """Supply measured blocked Z(f), Bl(field,T), and fixture impedance at this f."""
    positive=[hz,coil_mass,table_mass,suspension_k,flex_k,bl]
    if min(positive)<=0 or min(suspension_c,flex_c)<0:
        raise ValueError("Expected positive mass, stiffness, coupling and passive damping")
    if not np.isfinite([*positive,suspension_c,flex_c,volts,blocked_impedance,load,source]).all():
        raise ValueError("Nonfinite input")
    if blocked_impedance.real<=0 or min(load.real,source.real)<0:
        raise ValueError("Expected passive impedances")
    s=2j*math.pi*hz
    suspension=suspension_c+suspension_k/s
    link=flex_c+flex_k/s
    coil=coil_mass*s+suspension
    table=table_mass*s+load
    mechanical=np.array([[coil+link,-link],[-link,table+link]])
    mobility=np.linalg.solve(mechanical,[1,0])
    zin=blocked_impedance+bl**2*mobility[0]
    current=volts/(source+zin)
    vc,vt=mobility*(bl*current)
    return dict(current=current,terminal_voltage=volts-source*current,zin=zin,
                mechanical_mobility=mobility[0],coil_velocity=vc,velocity=vt,
                displacement=vt/s,acceleration=s*vt,back_emf=bl*vc,
                force=bl*current,load_force=load*vt,
                body_reaction=suspension*vc-bl*current)


def identify_flex_pair(hz, added_mass, bare_ratio, loaded_ratio, total_mass):
    """Invert two coil/table velocity ratios at one frequency, with a rigid added mass.

    Ratios are complex vc/vt. The bare table carries no external impedance.
    Returns raw complex table mass so phase or fixture errors remain visible.
    """
    if not np.isfinite([hz, added_mass, bare_ratio, loaded_ratio, total_mass]).all():
        raise ValueError("Expected finite frequency, masses and ratios")
    if min(hz, added_mass, total_mass) <= 0 or bare_ratio == loaded_ratio:
        raise ValueError("Positive frequency, masses and a resolved ratio shift required")
    omega = 2 * math.pi * hz
    shift = loaded_ratio - bare_ratio
    link = 1j * omega * added_mass / shift
    table_mass = added_mass * (bare_ratio - 1) / shift
    return dict(table_mass=table_mass, coil_mass=total_mass-table_mass,
                flex_k=-omega*link.imag, flex_c=link.real)
