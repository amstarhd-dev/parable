"""Replay the pinned PR #114 mocked transport suite against the new archive."""
import hashlib
import sys
from pathlib import Path

def run(test, kit, previous):
    src = test.read_bytes()
    if hashlib.sha256(src).hexdigest() != TEST_SHA:
        raise ValueError('Wrong PR114 transport tests')
    body = src.decode().replace('exact PR110 RAT comparison','exact PR114 TS808 comparison')
    body = body.replace("if __name__ == '__main__':", """class Budget(unittest.TestCase):
    def test_experimental_ceiling(self):
        with patch('builtins.print'):
            runner.budget_gate(96000)
            runner.budget_gate(158400)
            for peak in (0,158401):
                with self.assertRaises(transport.shared.Stop):
                    runner.budget_gate(peak)

if __name__ == '__main__':""")
    sys.path.insert(0,str(kit))
    sys.argv = [str(test),str(previous)]
    exec(compile(body,str(test),'exec'),sys.modules['__main__'].__dict__)


if __name__ == '__main__':
    TEST_SHA = '3ccea2e7822246153f44d2076d705063d92ea25690d7271c8aea2c51d912d501'
    run(*(Path(x).resolve() for x in sys.argv[1:]))
