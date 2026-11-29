"""Run against run_klon.py extracted from the comparison ZIP."""
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

import run_klon as k


class ComparisonTest(unittest.TestCase):
    def do_run(self, fast_ok, mutation=None):
        nonce = 'a' * 32
        row = ('KLON_ROW nonce={} mode=diag index={{i}} gain_index={{g}} engine={{e}} '
               'blocks=3000 peak=90000 mean=86000 deadline=480000 hits=0 nonfinite=0 '
               'frame_errors=0 resets=0 clamps=0 containment=0 rails=0 in_peak_uV=1 '
               'in_rms_uV=1 out_peak_ppm=1 out_rms_ppm=1\n').format(nonce)
        ids = list(range(36)) if fast_ok else list(range(9)) + list(range(18, 27))
        lines = []
        for i in ids:
            lines.append(row.format(i=i,g=i%9//3,e=1+i//9))
            if i >= 18:
                lines.append('KLON_PROFILE nonce={} index={} sampled=94 pairs=40608\n'.format(nonce,i))
        lines.append('KLON_END nonce={} rows={} fatal=0\n'.format(nonce,len(ids)))
        if mutation:
            mutation(lines)
        port = Mock()
        port.line.side_effect = lines
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            k.diag(port, nonce, io.StringIO(), out, fast_ok)
            self.assertEqual(len((out/'comparison.csv').read_text().splitlines()), len(ids)+1)
            self.assertEqual(len((out/'attribution.csv').read_text().splitlines()), 19 if fast_ok else 10)

    def test_full_schedule(self):
        self.do_run(True)

    def test_optimizer_gate_still_collects_attribution(self):
        self.do_run(False)

    def test_profile_count(self):
        def wrong(lines):
            idx = next(i for i,s in enumerate(lines) if s.startswith('KLON_PROFILE'))
            lines[idx] = lines[idx].replace('sampled=94','sampled=93')
        with self.assertRaises(k.shared.Stop):
            self.do_run(True, wrong)

    def test_known_exact_pr100_image_is_allowlisted(self):
        import json
        m = json.loads((k.ROOT/'manifest.json').read_text())
        self.assertIn({'name':'exact SF-REC-005 comparison app (PR100)', 'bytes':117296,
                       'sha256':'950656e88123e7e9e4b8cb8eded0feb6081e8a97276accf93c664f890a131a19'},
                      m['allowed_prior_apps'])


if __name__ == '__main__':
    unittest.main()
