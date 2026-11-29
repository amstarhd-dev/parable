"""Inspect both frozen prepared maps. NumPy is required for this offline audit only."""
import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np

DUMP = r'''
#include "klon_graybox.h"
#include <cstdio>
int main() {
    for(float g : {0.f,.02f,.23f,.5f,.78f,.95f,1.f})
        for(float t : {0.f,.14f,.5f,.79f,1.f})
            for(float l : {0.f,.31f,.5f,.88f,1.f}) {
                soundforge::KlonGraybox a;
                if (!a.prepare(g,t,l,2)) return 1;
                for (int m=0;m<2;++m)
                    for(int i=0;i<16;++i)
                        for(float value:a.modes_[m].response[i])
                            std::fwrite(&value,sizeof(value),1,stdout);
            }
}
'''


def audit(source):
    # The audit translation units use the same scratch header. Only access
    # control changes. Never compile or ship this header in the firmware.
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        (work / 'klon_graybox.h').write_text((source / 'klon_graybox.h').read_text().replace('private:', 'public:'))
        shutil.copyfile(source / 'klon_graybox.cpp', work / 'klon_graybox.cpp')
        (work / 'dump.cpp').write_text(DUMP)
        exe = work / 'audit'
        subprocess.run(['c++', '-O3', '-std=c++17', str(work/'dump.cpp'), str(work/'klon_graybox.cpp'),
                        '-o', str(exe)], check=True)
        matrices = np.frombuffer(subprocess.check_output([str(exe)]), dtype=np.float32)
    modes = matrices.reshape(175, 2, 16, 19).astype(np.float64)
    states = modes[..., :16]
    singular = np.linalg.svd(states, compute_uv=False)
    delta = states[:, 1] - states[:, 0]
    sv_delta = np.linalg.svd(delta, compute_uv=False)
    shared = (modes[:, 0] == modes[:, 1]).all(axis=-1).sum(axis=-1)
    zeros = (modes == 0).sum(axis=(-1,-2))
    norm = np.linalg.norm(states[:, 0] @ states[:, 1] - states[:, 1] @ states[:, 0], axis=(-1,-2))
    print('maps=175 control tuples in both modes')
    print('state matrix rank at 1e-6 (normal, rail):', (singular > 1e-6).sum(axis=-1).min(axis=0),
          (singular > 1e-6).sum(axis=-1).max(axis=0))
    print('min/max smallest singular value:', singular[..., -1].min(), singular[..., -1].max())
    print('max second/first singular value of mode difference:', np.max(sv_delta[:,1]/sv_delta[:,0]))
    print('min/max exactly shared full state rows:', shared.min(), shared.max())
    print('normal/rail exact zero counts, of 304:', zeros.min(axis=0), zeros.max(axis=0))
    print('min/max Frobenius commutator:', norm.min(), norm.max())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    audit(parser.parse_args().source)
