from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'actuator'))
from amplifier import hpak_sine_check

class Ratings(unittest.TestCase):
    def test_nameplate(self):
        self.assertEqual(hpak_sine_check(400,1,2), (100,50,5000,[]))

    def test_current_and_band(self):
        self.assertTrue(hpak_sine_check(400,1,1)[3])
        self.assertTrue(hpak_sine_check(5,.2,2)[3])
        v,i,va,flags=hpak_sine_check(400,.1,2+2j)
        self.assertFalse(flags)
        self.assertEqual(i,2.5-2.5j)

if __name__=='__main__':
    unittest.main()
