"""Stage PR81's historical FP32 clip for a host-only comparison at 4x/193."""
import argparse
import hashlib
from pathlib import Path

PINS = {'parable_rat.cpp':'8fcf30b985100b309c276b9e6674e365721b8a7bd26caf63acaf362ddd756fd6',
        'parable_rat.h':'c76068bf7e46e5b7b4bbb350570a24645040fc851e0743c3dc857514b87a1909',
        'rat_circuit_math.h':'753b159feba8f9db9c9d367c7e67fadae4a3aae9af752273c5f3a4e00abe89c1'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('historical_cpp',type=Path)
    p.add_argument('historical_header',type=Path)
    p.add_argument('math',type=Path)
    p.add_argument('out',type=Path)
    a=p.parse_args()
    a.out.mkdir()
    for name,source in zip(PINS,(a.historical_cpp,a.historical_header,a.math)):
        content=source.read_bytes()
        if hashlib.sha256(content).hexdigest()!=PINS[name]:
            raise ValueError('Wrong source: '+name)
        text=content.decode().replace('parable::dsp','parable::precision_probe')
        text=text.replace('"parable_rat.h"','"historical_rat.h"')
        (a.out/('historical_rat.h' if name=='parable_rat.h' else name)).write_text(text)
