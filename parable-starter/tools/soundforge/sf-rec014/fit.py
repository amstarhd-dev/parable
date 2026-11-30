"""Identify cross-stage transfer functions and the healthy loaded diode characteristic."""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares


def table(path):
    return np.genfromtxt(path,names=True,delimiter=',',encoding='utf8',dtype=None)


def complex_node(r,node):
    return r[node+'_re']+1j*r[node+'_im']


def observation(r,a,b):
    return complex_node(r,b)/complex_node(r,a)


def metrics(estimate,reference):
    ratio=estimate/reference
    return dict(relative_rms=float(np.sqrt(np.mean(abs(ratio-1)**2))),
                max_dB=float(max(abs(20*np.log10(abs(ratio))))),
                max_deg=float(max(abs(np.angle(ratio,deg=True)))))


def fit(fn,start,observed):
    def residual(u):
        err=fn(np.exp(u))/observed-1
        return np.r_[err.real,err.imag]
    p=least_squares(residual,np.log(start),xtol=1e-12,ftol=1e-12,gtol=1e-12,max_nfev=500).x
    identified=np.exp(p)
    return identified.tolist(),metrics(fn(identified),observed)


def freq(row):
    # Undo the oracle's bilinear mapping before fitting its analogue-domain transfer.
    fs=row['rate_hz']
    return 2j*fs*np.tan(np.pi*row['f0_hz']/fs)


def pot(x,shape):
    return np.expm1(np.log(shape)*x)/(shape-1)


def feedback(s,d,g1,p1,g2,p2,R,shape,C,a0,wt):
    r=R*pot(d,shape)
    a=1+r*(g1*s/(s+p1)+g2*s/(s+p2))/(1+s*r*C)
    return a/(1+a*(1/a0+s/wt))


def linear(r):
    s=freq(r)
    inputs=observation(r,'input_V','conditioned_V')
    x,xerr=fit(lambda p:p[0]*s/(s+p[1])*p[2]/(s+p[2]),[1,45,1e6],inputs)
    quiet=(r['input_component_peak_V']<.0004)
    q=r[quiet]
    si=freq(q)
    f,ferr=fit(lambda p:feedback(si,q['distortion'],*p),
               [1/560,380,1/47,9700,1e5,20,1e-10,2e5,2*np.pi*1e6],
               observation(q,'conditioned_V','demand_V'))
    # Complex gain identifies products R*g and R*C. Fix the resistance
    # coordinate to the frozen 100k control scale before generating coefficients.
    scale=100000/f[4]
    f=[f[0]/scale,f[1],f[2]/scale,f[3],100000.,f[5],f[6]/scale,f[7],f[8]]
    frow=r[(r['distortion']>.449)&(r['distortion']<.451)]
    s=freq(frow)
    # First fit the tone load at the measured filter anchors and finite gate loading;
    # separately fit the jack cascade to avoid optimizing the same stage twice.
    def colored(p):
        series=p[0]+p[1]*pot(frow['filter'],p[2])
        return 1/(1+series*(s*p[3]+(s*p[4])/(1+s*p[5])))
    col,colerr=fit(colored,[1500,100000,20,3.3e-9,22e-9,.022],
                   observation(frow,'clip_V','filter_V'))
    # The ratio only identifies R*C and R*Cgate. Anchor the absolute
    # passive load to the independently specified 1.5k minimum.
    scale=1500/col[0]
    col=[1500.,col[1]*scale,col[2],col[3]/scale,col[4]/scale,col[5]]
    def jack(p):
        l=frow['volume']
        bottom=p[2]*l/(1+p[3]*l)
        resistance=p[0]+p[2]*(1-l)+bottom
        return bottom/resistance * s*p[1]/(1+s*p[1])*s*resistance*p[4]/(1+s*resistance*p[4])
    jov,joerr=fit(jack,[10000,.022,100000,.1,10e-6],
                  observation(frow,'filter_V','jack_V'))
    # The jack equation has a scaling ambiguity. Normalize resistances to 100k
    # at full rotation and scale C inversely to preserve the identified response.
    src,tgate,rv,side,c=jov
    scale=100000/rv
    jov=[src*scale,tgate,100000.,side,c/scale]
    return dict(input=x,input_error=xerr,feedback=f,feedback_error=ferr,
                color=col,color_error=colerr,jack=jov,jack_error=joerr)


def port(r):
    v=r['clip_V']
    i=r['diode_A']
    sel=(abs(v)>.46)&(abs(i)>70e-6)
    v,i=v[sel],i[sel]
    def fitted(params):
        isat,vt=np.exp(params)
        return np.log(2*isat*np.sinh(abs(v)/vt))-np.log(abs(i))
    a=least_squares(fitted,np.log([2.5e-9,.0453]),ftol=1e-13,gtol=1e-13,xtol=1e-13).x
    isat,vt=np.exp(a)
    absolute=abs(i-2*isat*np.sinh(v/vt))
    # Identify coupling time constant from -d(source headroom)/dt over each
    # contiguous current trace. Source companion resistance includes half a tick.
    estimates=[]
    rail=r['rate_hz'][0]
    for drive in np.unique(r['distortion']):
        for color in np.unique(r['filter']):
            q=r[(r['distortion']==drive)&(r['filter']==color)]
            if len(q)<3: continue
            current=q['source_A']
            ds=q['opamp_V']-q['clip_V']
            dt=np.diff(q['seconds'])
            good=(dt>0)&(abs(current[1:]+current[:-1])>1e-4)
            # Estimate the known (nearly 1kΩ) finite-rate source resistor
            # and a smooth primitive for coupling (in volts).
            y=np.diff(ds)
            design=np.c_[np.diff(current),.5*dt*(current[1:]+current[:-1])]
            # Large differences represent undersampled slope, use port only
            # for the robust diode fit. Electrical nominal below is preserved.
            trial=np.linalg.lstsq(design[good],y[good],rcond=None)[0]
            estimates.append(trial.tolist())
    med=np.median(estimates,axis=0)
    return dict(source_ohm=float(med[0]),coupling_F=float(1/med[1]),Is_A=float(isat),nV_V=float(vt),port_abs_max_A=float(max(absolute)),
                port_abs_rms_A=float(np.sqrt(np.mean(absolute**2))),port_rows=int(len(v)),
                coupling_regression_R_invC=estimates,port_rate=int(rail))


def header(fits):
    def arr(name,x):
        return 'inline constexpr double '+name+'[]{'+','.join(format(v,'.13g') for v in x)+'};'
    lines=['// Generated from frozen LabRAT measurements by fit.py.','#pragma once','namespace rat14fit {']
    for name in ('input','feedback','color','jack'):lines.append(arr(name,fits[name]))
    for name in ('Is_A','nV_V','source_ohm','coupling_F'):
        lines.append(f'inline constexpr double {name}={fits[name]:.13g};')
    return '\n'.join(lines+['}',''])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('training',type=Path)
    p.add_argument('out',type=Path)
    args=p.parse_args()
    args.out.mkdir(exist_ok=True)
    result=dict(**linear(table(args.training/'linear.csv')),**port(table(args.training/'port.csv')))
    (args.out/'fit.json').write_text(json.dumps(result,indent=2)+'\n')
    (args.out/'identified.h').write_text(header(result))


if __name__=='__main__':
    main()
