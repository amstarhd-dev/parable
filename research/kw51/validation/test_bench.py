import json
import math
import sys
import unittest
from pathlib import Path
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root/'actuator'))
from bench import response, sine_acceleration_ceiling, v650_rigid

class BenchTests(unittest.TestCase):
    def test_reciprocity_and_power(self):
        # Arbitrary, synthetic calibration fixture. These are NOT V650 estimates.
        for hz in [5, 37, 311, 4000]:
            r = response(hz, 1, 3, .001, 7, .5, 750, 2, load_impedance=4)
            i, v = r['current'], r['velocity']
            self.assertAlmostEqual(i.conjugate().real, 3*abs(i)**2 + 6*abs(v)**2)
            self.assertAlmostEqual(abs(1-i*(3+2j*math.pi*hz*.001)-r['back_emf']), 0)
            self.assertAlmostEqual(abs(r['load_force']-4*v), 0)

    def test_v650_rigid_loading(self):
        # Synthetic electrical and loss coefficients at the documented mass and stiffness.
        params = dict(resistance=3, inductance=.001, force_factor=7, damping=2)
        hz = math.sqrt(15800 / 2.24) / (2 * math.pi)
        free = v650_rigid(hz, 1, **params)
        loaded = v650_rigid(hz, 1, load_impedance=4, **params)
        self.assertAlmostEqual(abs(free['mechanical_impedance'] - 2), 0)
        self.assertAlmostEqual(abs(loaded['mechanical_impedance'] - 6), 0)
        self.assertGreater(abs(loaded['current']), abs(free['current']))
        self.assertLess(abs(loaded['velocity']), abs(free['velocity']))

    def test_free_and_blocked_limits(self):
        args = (123, 1, 3, .001, 7, .5, 750, 2)
        self.assertEqual(response(*args)['load_force'], 0)
        r=response(*args, load_impedance=1e12)
        self.assertLess(abs(r['velocity']),1e-10)
        self.assertLess(abs(r['terminal_impedance']-(3+2j*math.pi*123*.001)),1e-9)

    def test_datasheet_internal_consistency(self):
        p=json.loads((root/'actuator/parameters.json').read_text())['page_1']
        for key in ('HPA-K','PA1000L'):
            a=p[key]
            self.assertLess(abs(p['moving_mass_kg']*a['peak_acceleration_g']*9.80665/a['sine_peak_N']-1), .003)
        cap=lambda hz: sine_acceleration_ceiling(hz,.0254,1.5,980.665)
        self.assertAlmostEqual(cap(5), (2*math.pi*5)**2*.0127)
        self.assertAlmostEqual(cap(50), 2*math.pi*50*1.5)
        self.assertAlmostEqual(cap(500), 980.665)

if __name__ == '__main__':
    unittest.main()
