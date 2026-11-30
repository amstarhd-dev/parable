"""Replay mocked protocol cases and check the complete prior app allowlist."""

import hashlib
import sys
from pathlib import Path

PIN='3ccea2e7822246153f44d2076d705063d92ea25690d7271c8aea2c51d912d501'


def run(test,kit,previous,before,early):
    src=test.read_bytes()
    if hashlib.sha256(src).hexdigest()!=PIN:raise ValueError('Wrong transport test suite')
    body=src.decode().replace('exact PR110 RAT comparison','exact PR118 behavioral LabRAT')
    marker="if __name__ == '__main__':"
    if body.count(marker)!=1:raise ValueError('Missing test entry')
    body=body.replace(marker,"""class AdditionalBenchTests(unittest.TestCase):
    def test_firmware_budget(self):
        with patch('builtins.print'):
            runner.budget_gate(96000)
            runner.budget_gate(158400)
            for peak in (0,158401):
                with self.assertRaises(transport.shared.Stop):
                    runner.budget_gate(peak)

    def test_known_older_apps(self):
        for path,name in (
                (PR116_IMAGE,'exact PR116 TS808 behavioral'),
                (PR114_IMAGE,'exact PR114 TS808 comparison')):
            b=Path(path).read_bytes()
            b+=b'\\xff'*(transport.FLASH_SIZE-len(b))
            self.assertEqual(transport.allowed_prior(b,META['allowed_prior_apps']),name)

"""+marker)
    sys.path.insert(0,str(kit))
    sys.argv=[str(test),str(previous)]
    env=sys.modules['__main__'].__dict__
    env.update(PR116_IMAGE=str(before),PR114_IMAGE=str(early))
    exec(compile(body,str(test),'exec'),env)


if __name__=='__main__':
    run(*(Path(p).resolve() for p in sys.argv[1:]))
