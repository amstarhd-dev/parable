"""Exercise the assembled kit without USB or flash I/O."""
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

KIT=Path(sys.argv.pop(1)).resolve()
PRIOR=Path(sys.argv.pop(1)).read_bytes()
PR87=Path(sys.argv.pop(1)).read_bytes()
sys.path.insert(0,str(KIT))
import runner
import transport

NONCE='a'*32
MANIFEST=(KIT/'manifest.json').read_bytes()
META=json.loads(MANIFEST)
shared=transport.shared


def wire(kind,nonce=NONCE,**fields):
    return 'LOC_'+kind+' nonce='+nonce+' '+ ' '.join('{}={}'.format(k,v) for k,v in fields.items())+'\n'


class Port:
    def __init__(self, rows):
        self.rows=iter(rows)
        self.commands=[]

    def send(self,message):
        self.commands.append(message)

    def line(self,_):
        return next(self.rows)


def receipt(peak=52000, blocks=3000, abort=0, wet=None):
    yield wire('ROW',nonce='b'*32,mode='diag',index=99)
    for i in range(9):
        yield wire('ROW',mode='diag',index=i,gain_index=i//3,engine=3 if i>=6 else 2,blocks=blocks,
                   plain_blocks=blocks,peak=peak,mean=41000,deadline=480000,hits=0,
                   nonfinite=0,frame_errors=0,aborted=abort,containment=0,in_peak_ppm=23000,
                   in_rms_ppm=11100,raw_peak_ppm=223000,raw_rms_ppm=55000)
        if abort:
            break
    yield wire('END',rows=1 if abort else 9,fatal=abort,preferred=int(peak<=96000),
               wet=int(peak<=158400) if wet is None else wet)


class Protocol(unittest.TestCase):
    def report(self,rows,peak=None,error=None):
        with tempfile.TemporaryDirectory() as tmp, patch('builtins.print'):
            port=Port(rows)
            log=io.StringIO()
            if error:
                with self.assertRaisesRegex(shared.Stop,error):
                    runner.diagnose(port,NONCE,log,Path(tmp))
            else:
                self.assertEqual(runner.diagnose(port,NONCE,log,Path(tmp)),peak)
            saved=(Path(tmp)/'timing.csv').read_text().splitlines()
            self.assertIn('raw_peak_ppm',saved[0])
            self.assertEqual(port.commands,['DIAG '+NONCE+'\n'])
            return len(saved)

    def test_nine_unprofiled_cases(self):
        self.assertEqual(self.report(receipt(),peak=52000),10)

    def test_invalid_count(self):
        self.assertEqual(self.report(receipt(blocks=2999),error='Incorrect unprofiled'),2)

    def test_abort_archived(self):
        self.assertEqual(self.report(receipt(abort=1),error='callback guard'),2)

    def test_error_if_firmware_gate_disagrees(self):
        self.report(receipt(158401,wet=1),error='mismatched firmware')

    def test_experimental_limit(self):
        self.report(receipt(158401),peak=158401)
        with patch('builtins.print'):
            for accepted in (96000,96001,158400):
                runner.budget(accepted)
            for invalid in (0,158401):
                with self.assertRaises(shared.Stop):
                    runner.budget(invalid)

    def test_live_selectors(self):
        p=Port([wire('LIVE',gain_index=1,engine=1),wire('LIVE',gain_index=2,engine=2),
                wire('LIVE',gain_index=0,engine=3),f'LOC_STOP nonce={NONCE}\n'])
        with patch('builtins.print'):
            for gain,engine in ((1,1),(2,2),(0,3)):
                runner.live(p,NONCE,io.StringIO(),gain,engine)
            runner.stop(p,NONCE,io.StringIO())
        self.assertEqual(p.commands,[f'LIVE 1 1 {NONCE}\n',f'LIVE 2 2 {NONCE}\n',
                                     f'LIVE 0 3 {NONCE}\n',f'STOP {NONCE}\n'])

    def test_identity(self):
        fields=dict(build=META['build_id'],candidate=transport.REVISION,flash_kib=128,seed3=1,
                    core=480000000,rate=48000,frames=48,counter=1,deadline=480000,
                    ready=1,fatal=0,uid='0123456789abcdef00001234',chip=0x450,stack_bytes=130000)
        with patch('transport.secrets.token_hex',return_value=NONCE):
            self.assertEqual(transport.identify(Port([wire('ID',**fields)]),META,io.StringIO())[0],NONCE)
            fields['core']=400000000
            with self.assertRaises(shared.Stop):
                transport.identify(Port([wire('ID',**fields)]),META,io.StringIO())

    def test_manifest_guard(self):
        self.assertEqual(transport.load(shared.sha(MANIFEST))[0]['build_id'],META['build_id'])
        with self.assertRaises(shared.Stop):
            transport.load('0'*64)

    def test_exact_prior_allowlist(self):
        for image,name in ((PRIOR,'exact PR124 REC017 Big Muff'),(PR87,'exact PR87 Level-Loc probe')):
            backup=image.ljust(transport.FLASH_SIZE,b'\xff')
            self.assertEqual(transport.allowed_prior(backup,META['allowed_prior_apps']),name)
            changed=bytes([backup[0]^1])+backup[1:]
            self.assertIsNone(transport.allowed_prior(changed,META['allowed_prior_apps']))
        self.assertIsNone(transport.allowed_prior(b'Daisy Bootloader'+PRIOR,META['allowed_prior_apps']))

    def flash(self,prior,corrupt=False):
        class Mac:
            def wait_dfu(self,_):
                return dict(serial=transport.SERIAL,path='fixed')
            def selectors(self,device):
                return ['fake','-S',device['serial'],'-p',device['path']]
        manifest,image=transport.load(shared.sha(MANIFEST))
        calls=[]
        def fake(args, _log, _timeout):
            calls.append(args)
            if len(calls)==1:
                Path(args[-1]).write_bytes(prior.ljust(transport.FLASH_SIZE,b'\xff'))
            if len(calls)==3:
                Path(args[-1]).write_bytes(b'bad' if corrupt else image)
            return 'Erase done.\nDownload done.\nFile downloaded successfully'
        with tempfile.TemporaryDirectory() as tmp, patch('transport.command_log',side_effect=fake), \
                patch('builtins.input',side_effect=['FLASH','']),patch('builtins.print'):
            if prior==PRIOR and not corrupt:
                transport.flash_once(Mac(),manifest,image,Path(tmp))
            else:
                with self.assertRaises(shared.Stop):
                    transport.flash_once(Mac(),manifest,image,Path(tmp))
        self.assertTrue(all('-R' not in a and not any(':leave' in v for v in a) for a in calls))
        self.assertEqual(sum('-D' in a for a in calls),int(prior==PRIOR))

    def test_one_flash_readback(self):
        self.flash(PRIOR)

    def test_failed_readback_has_no_retry(self):
        self.flash(PRIOR,True)

    def test_unidentified_flash_is_refused(self):
        self.flash(b'unknown')


if __name__=='__main__':
    unittest.main()
