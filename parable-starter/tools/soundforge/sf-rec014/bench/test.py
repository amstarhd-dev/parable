"""Exercise REC013's mocked protocol plus both exact REC014 prior-image allowlists."""

import hashlib
import sys
from pathlib import Path

PIN='3ccea2e7822246153f44d2076d705063d92ea25690d7271c8aea2c51d912d501'


def run(test,kit,prior,older):
    src=test.read_bytes()
    if hashlib.sha256(src).hexdigest()!=PIN:
        raise ValueError('Wrong pinned transport test suite')
    body=src.decode().replace('exact PR110 RAT comparison','exact PR116 TS808 behavioral')
    main="if __name__ == '__main__':"
    if body.count(main)!=1:
        raise ValueError('Missing predecessor test entry')
    body=body.replace(main,"""class BenchBudget(unittest.TestCase):
    def test_experimental_ceiling(self):
        with patch('builtins.print'):
            runner.budget_gate(96000)
            runner.budget_gate(158400)
            for peak in (0,158401):
                with self.assertRaises(transport.shared.Stop):
                    runner.budget_gate(peak)

    def test_exact_pr114_fallback(self):
        prior=Path(OLDER_IMAGE).read_bytes()
        prior+=b'\\xff'*(transport.FLASH_SIZE-len(prior))
        self.assertEqual(transport.allowed_prior(prior,META['allowed_prior_apps']),
                         'exact PR114 TS808 comparison')

"""+main)
    sys.path.insert(0,str(kit))
    sys.argv=[str(test),str(prior)]
    env=sys.modules['__main__'].__dict__
    env['OLDER_IMAGE']=str(older)
    exec(compile(body,str(test),'exec'),env)


if __name__=='__main__':
    run(*(Path(p).resolve() for p in sys.argv[1:]))
