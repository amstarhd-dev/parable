"""Plot the measured feedback, port, memory and alias evidence."""

import argparse
import io
import json
from pathlib import Path
from zipfile import ZipFile

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from fit import complex_node, feedback, freq, table


def zipped(z, file):
    name=next(n for n in z.namelist() if n.endswith('/'+file))
    return np.genfromtxt(io.BytesIO(z.read(name)),delimiter=',',names=True,
                         dtype=None,encoding='utf8')


def diagram(archive,fits,data,target):
    with ZipFile(archive) as z:
        linear=zipped(z,'linear.csv')
        port=zipped(z,'port.csv')
        memory=zipped(z,'memory.csv')
    known=json.loads(fits.read_text())
    a=table(data/'a-alias.csv')
    b=table(data/'b-alias.csv')
    fig,axes=plt.subplots(2,2,figsize=(11,6.6),layout='constrained')
    f=axes[0,0]
    for d,color in zip((0,.5,1),('#486581','#087e8b','#bc4b33')):
        r=linear[(linear['distortion']==d)&(linear['input_component_peak_V']<.0004)]
        r=np.sort(r,order='f0_hz')
        transfer=complex_node(r,'demand_V')/complex_node(r,'conditioned_V')
        model=feedback(freq(r),d,*known['feedback'])
        f.semilogx(r['f0_hz'],20*np.log10(abs(model)),color=color,label=f'Distortion {d:g}')
        f.semilogx(r['f0_hz'],20*np.log10(abs(transfer)),'.',ms=3,color=color)
    f.set(title='Measured preamp sweep and fitted response',xlabel='Frequency (Hz)',ylabel='Demand / conditioned input (dB)')
    f.legend(frameon=False)

    f=axes[0,1]
    r=port[::11]
    f.scatter(r['clip_V'],r['diode_A']*1000,s=4,color='#486581',alpha=.45,label='Loaded measurements')
    v=np.linspace(-.652,.652,500)
    f.plot(v,2000*known['Is_A']*np.sinh(v/known['nV_V']),color='#bc4b33',lw=1.3,label='Fitted characteristic')
    f.set(title='Loaded diode port',xlabel='Clip-node voltage (V)',ylabel='Diode current (mA)')
    f.legend(frameon=False)

    f=axes[1,0]
    r=memory[np.isclose(memory['distortion'],.93)&np.isclose(memory['filter'],.17)]
    for j,color in enumerate(('#486581','#bc4b33')):
        q=r[(r['conditioned']==j)&(r['seconds']>=.146)&(r['seconds']<=.173)]
        f.plot(1000*(q['seconds']-.153),q['jack_V'],lw=1,color=color,
               label=('Unconditioned','After hot burst')[j])
    f.set(title='A previous burst changes the next attack',xlabel='Time from weak burst start (ms)',ylabel='Jack (V)')
    f.legend(frameon=False)

    f=axes[1,1]
    def case(v):
        s=v[(v['reference']=='approved')&np.isclose(v['distortion'],.35)&
            (v['filter']==0)&np.isclose(v['volts'],.4)]
        return np.sort(s,order='hz')
    x=case(a)
    y=case(b)
    f.semilogx(x['hz'],x['ref_alias_dBFS'],'o-',color='#486581',label='Approved reference')
    f.semilogx(y['hz'],y['candidate_alias_dBFS'],'s--',color='#087e8b',label='Behavioral 4×')
    f.semilogx(x['hz'],x['candidate_alias_dBFS'],'^-',color='#bc4b33',label='Behavioral 2×')
    f.step([x['hz'][0],4400,x['hz'][-1]],[-60,-45,-45],where='post',
           ls=':',color='0.35',label='Absolute ceiling')
    f.set(title='Nonharmonic RMS, 0.4 V, bright Filter',xlabel='Stimulus frequency (Hz)',ylabel='Residual (dBFS)')
    f.legend(frameon=False,fontsize=8)
    for f in axes.flat:
        f.grid(alpha=.2)
        f.spines[['right','top']].set_visible(False)
    fig.savefig(target,dpi=140)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('archive','fits','data','target'):p.add_argument(name,type=Path)
    a=p.parse_args()
    diagram(a.archive,a.fits,a.data,a.target)
