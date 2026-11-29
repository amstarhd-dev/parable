"""Retarget the complete PR104 test corpus to the circuit candidate."""
import argparse
from pathlib import Path

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('inherited', type=Path, help='Generated PR104 screen.cpp')
    p.add_argument('destination', type=Path)
    a = p.parse_args()
    s = a.inherited.read_text()
    s = s.replace('soundforge::KlonFir fir, trace;', 'soundforge::KlonFir fir, trace, referenceFir;')
    s = s.replace('base.processStructured(volts,network)', 'base.processFir(volts,network,referenceFir)')
    s = s.replace('compact.processFir(', 'compact.processCircuit(')
    s = s.replace('profile.processFirProfile(', 'profile.processCircuitProfile(')
    s = s.replace('Instrumented FIR output differs', 'Instrumented circuit output differs')
    s = s.replace('    fir.reset();', '    fir.reset();\n    referenceFir.reset();')
    a.destination.write_text(s)
