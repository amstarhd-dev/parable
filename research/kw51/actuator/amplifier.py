"""Continuous sine rating check, not a limiter or a model of protection dynamics."""
from math import isfinite
def hpak_sine_check(frequency_hz, input_v_rms, load_ohm):
    """Candidate nominal pin voltage and current, plus applicability of the rating."""
    z=complex(load_ohm)
    if not all(map(isfinite,(frequency_hz,input_v_rms,z.real,z.imag))):
        raise ValueError("Finite inputs required")
    if frequency_hz <= 0 or input_v_rms < 0 or z.real < 0 or abs(z)==0:
        raise ValueError("Expected positive frequency and nonzero passive load")
    volts=100*input_v_rms
    amps=volts/z
    va=volts*abs(amps)
    flags=[]
    if not 20<=frequency_hz<=5000:
        flags.append("outside documented full-power bandwidth")
    if volts>100 or abs(amps)>50 or va>5000:
        flags.append("outside continuous sine ratings")
    return volts,amps,va,flags
