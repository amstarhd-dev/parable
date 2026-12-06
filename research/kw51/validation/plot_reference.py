"""Regenerate the two diagnostic figures. Requires matplotlib and NumPy."""
from pathlib import Path
import sys
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'actuator'))
from bench import response, sine_acceleration_ceiling

f = np.geomspace(5,4000,301)
p = json.loads((root/'actuator/parameters.json').read_text())['page_1']
fig, ax = plt.subplots(figsize=(7,4), layout='constrained')
for model in ['HPA-K','PA1000L']:
    limit=p[model]
    a=[sine_acceleration_ceiling(h,p['stroke_peak_to_peak_m'],limit['peak_velocity_m_s'],
                                 limit['peak_acceleration_g']*9.80665)/9.80665 for h in f]
    ax.loglog(f,a,label=model)
ax.set(xlabel='Frequency (Hz)',ylabel='Peak acceleration ceiling (g)',title='V650 • sinusoidal kinematic limits')
ax.legend(); ax.grid(alpha=.2,which='both')
fig.savefig(root/'validation/kinematic-limits.png',dpi=150)
fig, axes=plt.subplots(3,2,figsize=(8,8),layout='constrained')
for load in [0,4]:
    r=[response(h,1,3,.001,7,.5,750,2,load_impedance=load) for h in f]
    for ax,(field,label) in zip(axes.flat,[
        ('terminal_impedance','Impedance (Ω)'),('electromagnetic_force','Coil force (N)'),
        ('displacement','Displacement (m)'),('velocity','Velocity (m/s)'),
        ('acceleration','Acceleration (m/s²)'),('phase','Velocity phase (degrees)')]):
        if field=='phase':
            ax.semilogx(f,np.angle([v['velocity'] for v in r],deg=True))
        else:
            ax.loglog(f,np.abs([v[field] for v in r]),label=f'{load} N·s/m load')
        ax.set(ylabel=label,xlabel='Frequency (Hz)')
        ax.grid(alpha=.2)
axes.flat[0].legend(fontsize=8)
fig.suptitle('Synthetic 1 V bench fixture • solver characterization only')
fig.savefig(root/'validation/synthetic-bench.png',dpi=150)
