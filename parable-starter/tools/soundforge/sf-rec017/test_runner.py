"""Exercise the pinned mock transport and the exact REC016 prior image."""
import hashlib
import sys
from pathlib import Path

PIN='3ccea2e7822246153f44d2076d705063d92ea25690d7271c8aea2c51d912d501'

def run(source, kit, *images):
    raw=source.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PIN:raise ValueError('Unexpected test source')
    source_text=raw.decode().replace('exact PR110 RAT comparison','exact PR122 REC016 Big Muff')
    source_text=source_text.replace('plain_blocks=2906','plain_blocks=3000')
    source_text=''.join(line for line in source_text.splitlines(keepends=True)
                        if not line.lstrip().startswith("yield wire('TS808_PROFILE'"))
    source_text=source_text.replace('test_diagnostic_and_profile_order','test_diagnostic_order')
    marker="if __name__ == '__main__':"
    if source_text.count(marker)!=1:raise ValueError('Missing test entry')
    additional="""class Additional(unittest.TestCase):
    def test_live_gate(self):
        with patch('builtins.print'):
            runner.budget_gate(96000)
            runner.budget_gate(158400)
            for value in (0,158401):
                with self.assertRaises(transport.shared.Stop):
                    runner.budget_gate(value)

    def test_incomplete_unprofiled_count(self):
        with tempfile.TemporaryDirectory() as tmp, patch('builtins.print'):
            p=Port(row.replace('plain_blocks=3000','plain_blocks=2999') for row in diagnostic())
            with self.assertRaisesRegex(transport.shared.Stop,'Incorrect block count'):
                runner.diag(p,NONCE,io.StringIO(),Path(tmp))

    def test_exact_prior_images(self):
        self.assertEqual(len(PRIOR_IMAGES),len(META['allowed_prior_apps']))
        for path,meta in zip(PRIOR_IMAGES,META['allowed_prior_apps']):
            b=Path(path).read_bytes()
            b+=b'\\xff'*(transport.FLASH_SIZE-len(b))
            self.assertEqual(transport.allowed_prior(b,META['allowed_prior_apps']),meta['name'])

"""
    sys.path.insert(0,str(kit))
    sys.argv=[str(source),str(images[0])]
    env=sys.modules['__main__'].__dict__
    env['PRIOR_IMAGES']=[str(x) for x in images]
    exec(compile(source_text.replace(marker,additional+marker),str(source),'exec'),env)

if __name__=='__main__':
    run(*(Path(x).resolve() for x in sys.argv[1:]))
