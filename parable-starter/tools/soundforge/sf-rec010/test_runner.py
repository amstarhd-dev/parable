"""Software-only checks against the packaged PR108-derived launcher."""
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

import run_rat as k


class Comparison(unittest.TestCase):
    def capture(self,fast_ok,broken=False):
        nonce='a'*32
        ids=list(range(36)) if fast_ok else list(range(9))+list(range(18,27))
        lines=[]
        row=('RAT_ROW nonce={} mode=diag index={{i}} gain_index={{g}} engine={{e}} '
             'blocks=3000 peak=90000 mean=86000 deadline=480000 hits=0 nonfinite=0 '
             'frame_errors=0 resets=0 clamps=0 containment=0 rails=0 slew=0 '
             'in_peak_uV=1 in_rms_uV=1 out_peak_ppm=1 out_rms_ppm=1\n').format(nonce)
        for i in ids:
            lines.append(row.format(i=i,g=i%9//3,e=1+i//9))
            if i>=18:
                lines.append('RAT_PROFILE nonce={} index={} sampled=94 pairs=45120 '
                             'up_mean=10 preamp_mean=20 clip_mean=30 down_mean=40 other_mean=50 '
                             'sampled_total_mean={} invalid=0\n'.format(nonce,i,160 if broken else 151))
        lines.append('RAT_END nonce={} rows={} fatal=0\n'.format(nonce,len(ids)))
        port=Mock()
        port.line.side_effect=lines
        with tempfile.TemporaryDirectory() as path:
            out=Path(path)
            k.diag(port,nonce,io.StringIO(),out,fast_ok)
            self.assertEqual(len((out/'comparison.csv').read_text().splitlines()),1+len(ids))
            self.assertEqual(len((out/'attribution.csv').read_text().splitlines()),19 if fast_ok else 10)

    def test_full(self):
        self.capture(True)

    def test_hold_runs_baseline_and_corrected_profile(self):
        self.capture(False)

    def test_wrong_attribution(self):
        with self.assertRaises(k.shared.Stop):
            self.capture(True,broken=True)

    def test_identity(self):
        raw=(k.ROOT/'manifest.json').read_bytes()
        sha=hashlib.sha256(raw).hexdigest()
        m,image=k.load(sha)
        self.assertEqual(m,json.loads(raw))
        self.assertEqual(len(image),m['bin_bytes'])
        self.assertIn(sha,(k.ROOT/'RUN_RAT.command').read_text())
        self.assertIn({'name':'exact PR108 recovered RAT','bytes':124252,
                       'sha256':'bb2ea1a64520846771b57bbba1f9c78745b7db014a541b1990aae87a519620f9'},
                      m['allowed_prior_apps'])
        with self.assertRaises(k.shared.Stop):
            k.load('0'*64)


if __name__=='__main__':
    unittest.main()
