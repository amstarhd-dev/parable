from pathlib import Path
import sys
import unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'actuator'))
from identify import identify, residuals, MASS_KG, STIFFNESS_N_M

def synthetic(f,added):
    # Deliberately invented test values; no hardware parameter inference here.
    s=2j*np.pi*np.array(f)
    u=np.ones_like(s)
    z=(MASS_KG+added)*s+3.4+STIFFNESS_N_M/s
    i=u/(2.3+.002*s+9.1**2/z)
    return s,added,u,i,9.1*i/z

class Identification(unittest.TestCase):
    def test_round_trip_with_separate_load(self):
        params=identify(synthetic([6,9,13,18,30,54,86,135],0))
        np.testing.assert_allclose(params,[2.3,.002,9.1,3.4],rtol=1e-9)
        self.assertLess(max(residuals(params,synthetic([8,14,25,100],.4))),1e-9)
    def test_unexcited(self):
        s,m,u,i,v=synthetic([10,15,20],0)
        with self.assertRaises(ValueError):
            identify((s,m,u,i,v*0))

if __name__=='__main__':
    unittest.main()
