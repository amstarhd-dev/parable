"""Mac transport and 9-case protocol tests. No USB calls."""

import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import runner
import transport

KNOWN = Path(sys.argv.pop(1)).read_bytes()
MANIFEST = (transport.ROOT/'manifest.json').read_bytes()
META = json.loads(MANIFEST)
NONCE = 'a'*32


def wire(label, **fields):
    return label + ' ' + ' '.join('{}={}'.format(k,v) for k,v in dict(nonce=NONCE,**fields).items()) + '\n'


class Port:
    def __init__(self, responses):
        self.responses = iter(responses)
        self.commands = []

    def send(self, message):
        self.commands.append(message)

    def line(self, deadline):
        return next(self.responses)


def diagnostic(abort=False):
    for i in range(9):
        yield wire('TS808_ROW',mode='diag',index=i,gain_index=i//3,engine=2,
                   blocks=3000,peak=220000,mean=210000,deadline=480000,aborted=int(abort),
                   hits=0,nonfinite=0,frame_errors=0,resets=0,clamps=0,containment=0,
                   plain_blocks=2906,plain_peak=215000,plain_mean=209000)
        yield wire('TS808_PROFILE',index=i,sampled=94,pairs=4512,sampled_total_mean=218000,kernel_mean=215000,foreground=0)
        if abort:
            yield wire('TS808_END',rows=1,fatal=1)
            return
    yield wire('TS808_END',rows=9,fatal=0)


class Protocol(unittest.TestCase):
    def test_exact_allowlist(self):
        prior = KNOWN + b'\xff'*(transport.FLASH_SIZE-len(KNOWN))
        self.assertEqual(transport.allowed_prior(prior,META['allowed_prior_apps']), 'exact PR110 RAT comparison')
        self.assertIsNone(transport.allowed_prior(b'\xff'*transport.FLASH_SIZE,META['allowed_prior_apps']))
        self.assertIsNone(transport.allowed_prior(b'Daisy Bootloader'+prior[16:],META['allowed_prior_apps']))
        self.assertIsNone(transport.allowed_prior(bytes([prior[0]^1])+prior[1:],META['allowed_prior_apps']))

    def test_manifest_guard(self):
        m,image = transport.load(transport.shared.sha(MANIFEST))
        self.assertEqual(m['bin_sha256'],transport.shared.sha(image))
        with self.assertRaises(transport.shared.Stop):
            transport.load('0'*64)

    def simulate_flash(self,known):
        class Mac:
            def wait_dfu(self, timeout):
                return dict(serial=transport.SERIAL,path='fixed')
            def selectors(self,device):
                return ['fake','-S',device['serial'],'-p',device['path']]

        _,image=transport.load(transport.shared.sha(MANIFEST))
        backup=KNOWN+b'\xff'*(transport.FLASH_SIZE-len(KNOWN))
        calls=[]
        def command(args,log,_):
            calls.append(args)
            if len(calls)==1:
                Path(args[-1]).write_bytes(backup if known else b'\xff'*transport.FLASH_SIZE)
            if len(calls)==3:
                Path(args[-1]).write_bytes(image)
            return 'Erase done.\nDownload done.\nFile downloaded successfully'
        with tempfile.TemporaryDirectory() as tmp, patch('transport.command_log',side_effect=command), \
                patch('builtins.input',side_effect=['FLASH','']):
            if known:
                transport.flash_once(Mac(),META,image,Path(tmp))
            else:
                with self.assertRaises(transport.shared.Stop):
                    transport.flash_once(Mac(),META,image,Path(tmp))
        self.assertEqual(sum('-D' in a for a in calls),int(known))
        self.assertTrue(all('-R' not in a and not any(':leave' in b for b in a) for a in calls))

    def test_verified_write_and_readback(self):
        self.simulate_flash(True)

    def test_refuse_unidentified_device(self):
        self.simulate_flash(False)

    def test_diagnostic_and_profile_order(self):
        with tempfile.TemporaryDirectory() as tmp, patch('builtins.print'):
            p=Port(diagnostic())
            self.assertEqual(runner.diag(p,NONCE,io.StringIO(),Path(tmp)),215000)
            self.assertEqual(len((Path(tmp)/'comparison.csv').read_text().splitlines()),10)
            self.assertEqual(p.commands,['DIAG '+NONCE+'\n'])

    def test_abort_is_archived(self):
        with tempfile.TemporaryDirectory() as tmp, patch('builtins.print'):
            with self.assertRaises(transport.shared.Stop):
                runner.diag(Port(diagnostic(True)),NONCE,io.StringIO(),Path(tmp))
            self.assertEqual(len((Path(tmp)/'comparison.csv').read_text().splitlines()),2)

    def test_live_switch_and_stop(self):
        p=Port([wire('TS808_LIVE',gain_index=2,engine=2),wire('TS808_STOP')])
        with patch('builtins.print'):
            runner.live(p,NONCE,io.StringIO(),2,2)
            runner.stop(p,NONCE,io.StringIO())
        self.assertEqual(p.commands,['LIVE 2 2 '+NONCE+'\n','STOP '+NONCE+'\n'])

    def test_rejects_aliased_manifest_identity(self):
        fields=dict(build=META['build_id'],candidate=transport.REVISION,flash_kib=128,seed3=1,
                    core=480000000,rate=48000,frames=48,counter=1,deadline=480000,
                    ready=1,fatal=0,uid='0123456789abcdef00001234',chip=0x450,stack_bytes=131072)
        with patch('transport.secrets.token_hex',return_value=NONCE):
            n,_=transport.identify(Port([wire('TS808_ID',**fields)]),META,io.StringIO())
            self.assertEqual(n,NONCE)
            fields['ready']=0
            with self.assertRaises(transport.shared.Stop):
                transport.identify(Port([wire('TS808_ID',**fields)]),META,io.StringIO())


if __name__ == '__main__':
    unittest.main()
