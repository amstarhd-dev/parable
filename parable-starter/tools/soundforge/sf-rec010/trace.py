"""Adapt the pinned PR108 linked ARM trace to the two PR108-derived paths."""
import argparse
from pathlib import Path
import subprocess
import sys

from stage import one


def generate(path):
    s=path.read_text()
    s=one(s,"'resampler_instructions': (RAT+'7processEf',RECOVERED+'7processEf',",
          "'resampler_instructions': (RECOVERED+'12processTunedEf',RECOVERED+'7processEf',")
    s=one(s,"'_ZN7parable3dsp12_GLOBAL__N_111interpolateEPKfS3_'),",
          "'_ZN7parable3dsp12_GLOBAL__N_111interpolateEPKfS3_',"
          " '_ZN7parable3dsp12_GLOBAL__N_113mixedDecimateEPKfS3_b'),")
    s=one(s,"RECOVERED+'11coupledClipEd'),", "RECOVERED+'11coupledClipEd',RECOVERED+'9tunedClipEd'),")
    s=one(s,"if symbol.name.startswith(RECOVERED+'4tickILb0'):",
          "if symbol.name.startswith((RECOVERED+'4tickILb0',RECOVERED+'9tickTunedILb0')):")
    s=one(s,'def measure(self,definition,g,peak,candidate):','def measure(self,g,peak,candidate):')
    a=s.index('        self.cpu.mem_write(CIRCUIT,definition)')
    b=s.index('        data=[',a)
    s=s[:a]+'''        # configure() establishes all selected storage before the timed loop.
        controls=(48000,g,.5,.7)
        self.call(RECOVERED+'9configureEfNS0_11RatControlsE',(EFFECT,),controls)
        if self.cpu.reg_read(UC_ARM_REG_R0)!=1:
            raise RuntimeError('Target prepare failed')
        proc=RECOVERED+('12processTunedEf' if candidate else '7processEf')
'''+s[b:]
    a=s.index("    p.add_argument('circuit'")
    b=s.index('    image=Image',a)
    s=s[:a]+'    args=p.parse_args()\n'+s[b:]
    return s.replace('image.measure(circuit,g,peak,','image.measure(g,peak,')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('prior',type=Path)
    p.add_argument('elf',type=Path)
    a=p.parse_args()
    out=a.elf.parent.parent/'trace_generated.py'
    out.write_text(generate(a.prior))
    subprocess.run([sys.executable,str(out),str(a.elf)],check=True)
