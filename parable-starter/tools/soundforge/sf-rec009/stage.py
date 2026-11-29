"""Copy the frozen LabRAT sources and add the standalone research candidate."""
import argparse
import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
PINS = {
    'src/parable_rat.cpp': '7506e15675576d41ef1350ad08b893651556ed77b272b8b85e0030b0a26ece4b',
    'src/rat_circuit_math.h': '753b159feba8f9db9c9d367c7e67fadae4a3aae9af752273c5f3a4e00abe89c1',
    'include/parable_rat.h': '3959350952136fedd276b0590851e022ee32b1cb081bd26729ec4481dff87979',
}


def stage(source, out):
    out.mkdir()
    for name, digest in PINS.items():
        data = (source / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise RuntimeError('Frozen LabRAT source changed: ' + name)
        (out / Path(name).name).write_bytes(data)
    header = out / 'parable_rat.h'
    h = header.read_text().replace('    double circuitSample', '    friend class RecoveredRat;\n    double circuitSample')
    header.write_text(h)
    with (out / 'parable_rat.cpp').open('a') as p:
        p.write((HERE / 'recovered.inc').read_text())
    (out / 'recovered.h').write_bytes((HERE / 'recovered.h').read_bytes())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('out', type=Path)
    a = parser.parse_args()
    stage(a.source, a.out)
