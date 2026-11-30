"""Isolated Q1 preparation at 96 kHz with the same voltage and current maps."""
import argparse
from pathlib import Path

from stage import one

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('staged',type=Path)
a=p.parse_args()
s=(a.staged/'behavior.cpp').read_text()
s=one(s,'    std::array<double,K> g{};',
      '    const double rate=Q==3&&Economy ? companion*.5 : companion;\n    std::array<double,K> g{};')
s=one(s,'1/(companion*cap.farads)','1/(rate*cap.farads)')
(a.staged/'q1_study.cpp').write_text(s)
