"""Independent time-domain check for the artificial bench fixture."""
import sys
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'actuator'))
from bench import response

def compare():
    # Explicit current, displacement and velocity ODE; voltage is 1 V peak.
    hz, resistance, inductance, factor, mass, stiffness, damping, load = 37, 3, .001, 7, .5, 750, 2, 4
    w = 2*np.pi*hz
    def derivative(t, state):
        i,x,v=state
        return [(np.cos(w*t)-resistance*i-factor*v)/inductance,
                v,(factor*i-(damping+load)*v-stiffness*x)/mass]
    times = np.arange(64*128)/(hz*128)
    simulation=solve_ivp(derivative, (0,times[-1]), [0,0,0], t_eval=times,
                         method='DOP853', rtol=1e-9, atol=1e-12)
    if not simulation.success:
        raise RuntimeError(simulation.message)
    n=16*128
    estimate = 2*np.mean(simulation.y[:,-n:]*np.exp(-1j*w*times[-n:]),axis=1)
    phasors=response(hz,1,resistance,inductance,factor,mass,stiffness,damping,load)
    reference=np.array([phasors[k] for k in ['current','displacement','velocity']])
    errors=np.abs(estimate/reference-1)
    print('Relative complex error for I, x, v:',errors)
    assert np.all(errors < 1e-6)

if __name__=='__main__':
    compare()
