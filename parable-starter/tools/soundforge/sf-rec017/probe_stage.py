"""Add read-only node taps to a separate analysis copy of the staged DSP."""
from pathlib import Path
import sys

from stage import one

source, output = map(Path, sys.argv[1:])
s = source.read_text()
s = one(s, 'namespace parable::dsp {', '''namespace parable::dsp {
void rec017Tap(unsigned node, float sample);''')
s = one(s, '    const float tone=second_.advanceSample(clipped,recovery_.z[0]);\n'
           '    return recovery_.advanceSample(tone);', '''    rec017Tap(0,wiper);
    rec017Tap(1,clipped);
    const float tone=second_.advanceSample(clipped,recovery_.z[0]);
    rec017Tap(2,tone);
    const float recovery=recovery_.advanceSample(tone);
    rec017Tap(3,recovery);
    rec017Tap(4,second_.z[0]);
    return recovery;''')
s = one(s, '            split_.tone.push(tone);', '''            split_.tone.push(tone);
            rec017Tap(0,w);
            rec017Tap(1,clipped);
            rec017Tap(2,tone);
            rec017Tap(4,second_.z[0]);''')
s = one(s, '        return recovery_.advanceSample(halfDown(split_.tone.read()));',
           '''        const float recovery=recovery_.advanceSample(halfDown(split_.tone.read()));
        rec017Tap(3,recovery);
        return recovery;''')
output.write_text(s)
