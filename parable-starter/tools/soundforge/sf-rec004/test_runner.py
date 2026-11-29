import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock

import run_klon as klon


class RunnerTest(unittest.TestCase):
    def test_allowlist(self):
        image = b'example known application'
        padded = image + b'\xff' * (klon.FLASH_SIZE - len(image))
        entry = {'bytes':len(image), 'sha256':klon.shared.sha(image), 'name':'bench'}
        self.assertEqual(klon.allowed_prior(padded, [entry]), 'bench')
        self.assertEqual(klon.allowed_prior(b'\xff'*klon.FLASH_SIZE, []), 'erased')
        self.assertIsNone(klon.allowed_prior(padded, []))
        self.assertIsNone(klon.allowed_prior(padded[:-16] + b'Daisy Bootloader', [entry]))

    def test_write_then_readback_and_wrong_board_stops(self):
        flash = b'test fixture candidate'
        erased = b'\xff' * klon.FLASH_SIZE
        selected = {'path':'1-1', 'serial':klon.SERIAL}
        for mode in ('ok', 'wrong-board', 'wrong-readback', 'unfamiliar'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as directory:
                out = Path(directory)
                (out/'klon_live.bin').write_bytes(flash)
                host = Mock()
                host.wait_dfu.return_value = selected
                if mode == 'wrong-board':
                    host.wait_dfu.side_effect = [selected, {'path':'1-2','serial':klon.SERIAL}]
                host.selectors.return_value = ['dfu-util']
                operations = []

                def run(args, target, timeout):
                    operation = target.name
                    operations.append(operation)
                    if operation == 'preflight-dfu.log':
                        Path(args[-1]).write_bytes(erased if mode != 'unfamiliar' else b'x'*len(erased))
                    if operation == 'verify-dfu.log':
                        Path(args[-1]).write_bytes(flash if mode != 'wrong-readback' else b'bad')
                    return 'Erase  done.\nDownload\tdone.\nFile downloaded successfully\n'

                m = {'allowed_prior_apps':[], 'bin_sha256':klon.shared.sha(flash)}
                with patch.object(klon, 'ROOT', out), patch.object(klon, 'command_log', run), \
                        patch('builtins.input', side_effect=['FLASH','']):
                    if mode == 'ok':
                        klon.flash_once(host, m, flash, out)
                        self.assertEqual(operations, ['preflight-dfu.log','write-dfu.log','verify-dfu.log'])
                    else:
                        with self.assertRaises(klon.shared.Stop):
                            klon.flash_once(host, m, flash, out)
                        self.assertEqual(operations.count('write-dfu.log'), int(mode == 'wrong-readback'))

    def test_diagnostics_require_nine_ordered_rows(self):
        nonce = 'd' * 32
        row = ('KLON_ROW nonce={} mode=diag index={{}} gain_index={{}} blocks=3000 peak=90000 '
               'mean=86000 deadline=480000 hits=0 nonfinite=0 frame_errors=0 resets=0 clamps=0 '
               'containment=0 rails=0 in_peak_uV=1 in_rms_uV=1 out_peak_ppm=1 out_rms_ppm=1\n').format(nonce)
        port = Mock()
        data = [row.format(i,i//3) for i in range(9)]
        end = 'KLON_END nonce={} rows=9 fatal=0\n'.format(nonce)
        port.line.side_effect = data + [end]
        logs = io.StringIO()
        klon.diag(port, nonce, logs)
        self.assertEqual(logs.getvalue(), ''.join(data) + end)
        port.line.side_effect = data[:-1]+[end]
        with self.assertRaises(klon.shared.Stop):
            klon.diag(port, nonce, io.StringIO())
        port.line.side_effect = [data[0].replace('hits=0','hits=1')]
        with self.assertRaises(klon.shared.Stop):
            klon.diag(port, nonce, io.StringIO())


if __name__ == '__main__':
    unittest.main()
