"""Evaluate the split architecture's actual midpoint reconstruction."""
import cmath
import math

def db(amplitude):
    return 20*math.log10(max(1e-15,abs(amplitude)))

print('input_Hz,bridge_base_dB,bridge_base_deg,bridge_image_Hz,bridge_image_dBc,tpt_96_to_192_frequency_ratio')
for bin in (53,127,379,741,1245,2053,3931):
    frequency=bin*48000/8192
    omega=2*math.pi*frequency/96000
    # Remove the ideal half-sample phase from the actual quadratic.
    midpoint=(.375+.75*cmath.exp(-1j*omega)-.125*cmath.exp(-2j*omega))*cmath.exp(.5j*omega)
    fundamental=(1+midpoint)/2
    image=(1-midpoint)/2
    warped_ratio=math.tan(omega/2)/(2*math.tan(omega/4))
    print(f'{frequency:.9g},{db(fundamental):.9g},{math.degrees(cmath.phase(fundamental)):.9g},'
          f'{96000-frequency:.9g},{db(image/fundamental):.9g},{warped_ratio:.9g}')
