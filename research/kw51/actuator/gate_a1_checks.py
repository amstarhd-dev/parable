"""Reproduce the Gate A1 synthetic checks and rating plots. No equipment recording."""
import csv
import json
from pathlib import Path
import tempfile
import unittest
import numpy as np
from flexible import solve, winding_resistance
from uncertainty_fit import evaluate, MASS_KG, STIFFNESS_N_M
from amplifier import hpak_sine_check

# Deliberately arbitrary bench specimen. No coefficients represent a V650 unit.
fixture=dict(coil_mass=.4,table_mass=.6,suspension_k=900,
             suspension_c=2,flex_k=45000,flex_c=1.3,bl=9)
def sample(f,load=0j):
    return solve(f,1,**fixture,blocked_impedance=3+2j*np.pi*f*.001,load=load)

def records(path,frequencies,mass,run,fault=False):
    fields='Hz added_kg volts_re volts_im amps_re amps_im m_s_re m_s_im run_id sigma_V sigma_A sigma_m_s'.split()
    with path.open('w',newline='') as out:
        writer=csv.writer(out);writer.writerow(fields)
        for f in frequencies:
            s=2j*np.pi*f
            z=s*(MASS_KG+mass)+3.4+STIFFNESS_N_M/s
            i=1/(2.3+.002*s+9.1**2/z)
            v=9.1*i/z
            if fault and f==max(frequencies):
                v*=1.5
            writer.writerow([f,mass,1,0,i.real,i.imag,v.real,v.imag,run,.00001,.000003,.0000001])

class GateChecks(unittest.TestCase):
    def test_power_and_reaction(self):
        for f in (7,37,130,2000):
            load=4+2j*np.pi*f*.25
            r=sample(f,load);i=r['current'];v=r['velocity'];vc=r['coil_velocity']
            loss=3*abs(i)**2+2*abs(vc)**2+1.3*abs(vc-v)**2+4*abs(v)**2
            self.assertAlmostEqual(i.real,loss)
            self.assertAlmostEqual(abs(r['back_emf']-9*vc),0)
            inertia=2j*np.pi*f*(.4*vc+.6*v)
            self.assertAlmostEqual(abs(r['body_reaction']+r['load_force']+inertia),0)
            self.assertNotAlmostEqual(abs(r['velocity']),abs(sample(f)['velocity']),places=12)
    def test_flex_pair_inverse(self):
        from flexible import identify_flex_pair
        added = .25
        for hz in (23, 67, 120):
            bare = sample(hz)
            loaded = sample(hz, 2j*np.pi*hz*added)
            fit = identify_flex_pair(hz, added,
                                     bare['coil_velocity']/bare['velocity'],
                                     loaded['coil_velocity']/loaded['velocity'], 1)
            for key, value in fit.items():
                np.testing.assert_allclose(value, fixture[key], rtol=1e-10)

    def test_modes(self):
        from scipy.linalg import eigh
        k=fixture['flex_k']; ks=fixture['suspension_k']
        roots=eigh([[ks+k,-k],[-k,k]],np.diag([.4,.6]),eigvals_only=True)
        self.assertLess(roots[0],ks)
        self.assertGreater(roots[1],k*(1/.4+1/.6))
        # Undamped driving-point compliance peaks at both roots.
        for hz in np.sqrt(roots)/(2*np.pi):
            def mobility(fr):
                p=dict(fixture,suspension_c=.0001,flex_c=.0001)
                return abs(solve(fr,1,**p,blocked_impedance=3)['mechanical_mobility'])
            self.assertGreater(mobility(hz),10*mobility(hz*1.01))
    def test_temperature_ratings(self):
        self.assertAlmostEqual(winding_resistance(2,.004,25),2.2)
        with self.assertRaises(ValueError): winding_resistance(2,.004,-300)
        self.assertEqual(hpak_sine_check(40,1,2)[3],[])
        self.assertTrue(hpak_sine_check(5,1,2)[3])
        self.assertTrue(hpak_sine_check(100,1,1)[3])
    def test_holdout_and_uncertainty(self):
        with tempfile.TemporaryDirectory() as d:
            train,test=Path(d)/'train.csv',Path(d)/'test.csv'
            records(train,[6,10,15,22,44,80,140],0,'train')
            records(test,[8,18,32,77],.4,'holdout',True)
            report=evaluate(train,test,120)
            np.testing.assert_allclose(report['passed_tested_Hz'],[8,18,32])
            self.assertTrue(all(hi>lo for lo,hi in report['intervals_95_percent']))
            with self.assertRaises(ValueError): evaluate(train,train,120)

def plots():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from bench import sine_acceleration_ceiling
    target=Path(__file__).resolve().parent/'evidence'
    target.mkdir(exist_ok=True)
    f=np.geomspace(3,5500,480)
    w=2*np.pi*f
    p=json.loads(Path(__file__).with_name('parameters.json').read_text())['page_1']
    limits=p['HPA-K']
    cap=np.array([sine_acceleration_ceiling(h,p['stroke_peak_to_peak_m'],limits['peak_velocity_m_s'],limits['peak_acceleration_g']*9.80665) for h in f])
    B=[sample(h,4) for h in f]
    def mag(key): return np.abs([r[key] for r in B])
    fig,axes=plt.subplots(3,3,figsize=(14,10),layout='constrained')
    panels=[('Mechanical impedance','N·s/m',1/mag('mechanical_mobility'),None),
            ('Electrical impedance','Ω',mag('zin'),None),
            ('Current (RMS)','A',mag('current'),np.full(f.shape,50)),
            ('Coil force (peak)','N',np.sqrt(2)*mag('force'),np.full(f.shape,2200)),
            ('Table displacement (peak)','m',np.sqrt(2)*mag('displacement'),cap/w**2),
            ('Table velocity (peak)','m/s',np.sqrt(2)*mag('velocity'),cap/w),
            ('Table acceleration (peak)','m/s²',np.sqrt(2)*mag('acceleration'),cap),
            ('Nominal voltage margin','dB',20*np.log10(100/mag('terminal_voltage')),None),
            ('Nominal current margin','dB',20*np.log10(50/mag('current')),None)]
    for ax,(title,unit,y,limit) in zip(axes.flat,panels):
        ax.semilogx(f,y,color='#165f7b')
        if unit!='dB': ax.set_yscale('log')
        if limit is not None:ax.plot(f,limit,'--',color='#b44323')
        ax.axvspan(3,5,color='grey',alpha=.2);ax.axvspan(4000,5500,color='grey',alpha=.2)
        for edge in [20,3800]:ax.axvline(edge,color='grey',ls=':',lw=.9)
        ax.set(title=title,xlabel='Frequency (Hz)',ylabel=unit)
    fig.suptitle('Synthetic 1 V RMS specimen (blue) • V650/HPA-K ratings for context (dashed)\nActual V650 response unidentified throughout; verticals at 20 Hz and 3.8 kHz')
    fig.savefig(target/'A1-envelope.png',dpi=145)
    with tempfile.TemporaryDirectory() as d:
        train,test=Path(d)/'train.csv',Path(d)/'test.csv'
        records(train,[6,10,15,22,44,80,140],0,'synthetic-training')
        records(test,[8,18,32,77],.4,'synthetic-holdout',True)
        (target/'synthetic-holdout.json').write_text(json.dumps(evaluate(train,test),indent=2)+'\n')
if __name__=='__main__':
    import sys
    if '--plots' in sys.argv:plots()
    else:unittest.main()
