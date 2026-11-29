"""Software-only tests of RAT diagnostic scheduling and its exact input bundle."""
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

import run_rat as runner


class RatRunnerTest(unittest.TestCase):
    def capture(self, samples=94, pairs=45120):
        nonce = 'd'*32
        row = ('RAT_ROW nonce={} mode=diag index={{i}} gain_index={{g}} engine={{e}} '
               'blocks=3000 peak=90000 mean=86000 deadline=480000 hits=0 nonfinite=0 '
               'frame_errors=0 resets=0 clamps=0 containment=0 rails=0 slew=0 in_peak_uV=1 '
               'in_rms_uV=1 out_peak_ppm=1 out_rms_ppm=1\n').format(nonce)
        data=[]
        for i in range(18):
            data.append(row.format(i=i,g=i%9//3,e=1+i//9))
            if i>=9:
                data.append('RAT_PROFILE nonce={} index={} sampled={} pairs={}\n'
                            .format(nonce,i,samples,pairs))
        data.append('RAT_END nonce={} rows=18 fatal=0\n'.format(nonce))
        port = Mock()
        port.line.side_effect = data
        with tempfile.TemporaryDirectory() as d:
            o=Path(d)
            runner.diag(port,nonce,io.StringIO(),o,True)
            self.assertEqual(len((o/'comparison.csv').read_text().splitlines()),19)
            self.assertEqual(len((o/'attribution.csv').read_text().splitlines()),10)

    def test_complete_capture(self):
        self.capture()

    def test_bad_attribution(self):
        for params in ({'samples':93},{'pairs':45119}):
            with self.subTest(params=params), self.assertRaises(runner.shared.Stop):
                self.capture(**params)

    def test_gate_permits_bypass_only(self):
        port, log = Mock(), io.StringIO()
        with patch.object(runner,'live') as live, patch.object(runner.select,'select',return_value=([1],[],[])), \
                patch.object(sys,'stdin',io.StringIO('q\n')):
            runner.monitor(port,'d'*32,log,Path('.'),False)
        live.assert_called_once_with(port,'d'*32,log,1,3)

    def test_manifest_with_exact_pr106_allowlist(self):
        raw=(runner.ROOT/'manifest.json').read_bytes()
        expected=hashlib.sha256(raw).hexdigest()
        m, image=runner.load(expected)
        self.assertIn(expected,(runner.ROOT/'RUN_RAT.command').read_text())
        self.assertLessEqual(len(image),131072)
        self.assertIn({'name':'exact PR106 Klon circuit app','bytes':125960,
                       'sha256':'8d4c790c31dc0d2ead492a61c5b66b3fff839293709aafca7ba841595402da30'}, m['allowed_prior_apps'])
        self.assertEqual(json.loads(raw),m)
        with self.assertRaises(runner.shared.Stop):
            runner.load('0'*64)


if __name__=='__main__':
    unittest.main()
