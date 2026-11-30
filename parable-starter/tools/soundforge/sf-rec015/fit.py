"""Fit loaded stage observations without using independent output or DI cases."""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares


def read(path):
    return np.genfromtxt(path,delimiter=',',names=True,dtype=None,encoding='utf8')


def phasor(data,name):
    return data[name+'_re']+1j*data[name+'_im']


def analog(r):
    return 2j*r['rate_hz']*np.tan(np.pi*r['f0_hz']/r['rate_hz'])


def score(model,target):
    rel=model/target
    return dict(relative_rms=float(np.sqrt(np.mean(abs(rel-1)**2))),
                max_dB=float(max(abs(20*np.log10(abs(rel))))),
                max_deg=float(max(abs(np.angle(rel,deg=True)))))


def positive(model,start,reference):
    def err(z):
        residual=model(np.exp(z))/reference-1
        return np.r_[residual.real,residual.imag]
    fit=np.exp(least_squares(err,np.log(start),gtol=1e-11,ftol=1e-11,xtol=1e-11).x)
    return fit.tolist(),score(model(fit),reference)


def fit_device(port):
    def power(volts,amps):
        # Relative log fit keeps the low-current knee visible without tiny
        # roundoff at zero dominating the result.
        slope,offset=np.linalg.lstsq(np.c_[volts,np.ones(len(volts))],
                                    np.log(amps),rcond=None)[0]
        return float(np.exp(offset)),float(1/slope)

    stages=[]
    for stage in (4,3,2,1):
        vb,vc,ve=(port[k+str(stage)] for k in ('B','C','E'))
        i=port[f'Q{stage}_forward_A']
        keep=i>5e-8
        isat,thermal=power((vb-ve)[keep],i[keep])
        re=float(np.dot(i,ve)/np.dot(i,i))
        stages.append(dict(stage=stage,Is_A=isat,nV_V=thermal,effective_emitter_ohm=re,
                           max_loaded_emitter_residual_V=float(max(abs(ve-re*i))),
                           base_min_V=float(min(vb)),base_max_V=float(max(vb)),
                           collector_min_V=float(min(vc)),collector_max_V=float(max(vc)),
                           forward_min_A=float(min(i)),forward_max_A=float(max(i))))
    vs=np.concatenate([port[f'D{q}']-port[f'C{q}'] for q in (3,2)])
    current=np.concatenate([port[f'D{q}_A'] for q in (3,2)])
    keep=abs(current)>2e-7
    x=vs[keep]
    y=current[keep]
    fit=least_squares(lambda u:np.log(2*np.exp(u[0])*np.sinh(abs(x)/np.exp(u[1])))-np.log(abs(y)),
                      np.log([2.5e-9,.045])).x
    isat,nv=np.exp(fit)
    return stages,dict(Is_A=float(isat),nV_V=float(nv),max_abs_A=float(max(abs(current))),
                       max_abs_V=float(max(abs(vs))),max_fit_residual_A=float(max(abs(2*isat*np.sinh(vs/nv)-current))))


def tone_response(s,t,p):
    rlo,rhi,rpot,clo,chi,rin,cap=p
    w=1-t
    rw=rpot*t*w
    yc=s*cap/(1+s*cap*(rin+rw))
    g=1/rpot
    x=1/rlo
    z=s*chi
    d=x+g+s*clo+yc*w*w
    e=-g+yc*w*t
    g=1/rhi+g+z+yc*t*t
    det=d*g-e*e
    low=(g*x-e*z)/det
    high=(d*z-e*x)/det
    return (w*low+t*high)*(1-rw*yc)


def loaded(linear):
    ports={}
    r=linear[linear['group']=='sustain']
    s=analog(r)
    sustain=r['sustain']
    # Recover outgoing current from the per-stage collector KCL relative
    # to the rail. This measures a load, not a small-signal gain surrogate.
    def outgoing(q):
        c=phasor(r,f'C{q}')
        b=phasor(r,f'B{q}')
        i=phasor(r,f'Q{q}_forward_A')-1.25*phasor(r,f'Q{q}_reverse_A')
        d=phasor(r,f'D{q}_A') if q in (2,3) else 0
        return (-c/10000-(c-b)*(1/470000+s*470e-12)-i+d)/c

    # Recover charge scale independently of the constant-input-resistance
    # approximation. Original cap and branch voltages are separately probed.
    i4=outgoing(4)*phasor(r,'C4')
    rb=1000+1e5*sustain
    i5=i4-phasor(r,'sustain_wiper')/rb
    measured=[float(np.median(z.real)) for z in (
        i4/(s*phasor(r,'interstage4_cap_V')),
        i5/(s*phasor(r,'interstage3_cap_V')))]
    ports['input_charge']=dict(C4_F=measured[0],C5_F=measured[1])

    def sustain_load(x):
        C1,C2,Rin=x
        Ru=1e5*(1-sustain)
        Rb=1000+1e5*sustain
        inner=10000+Rin+1/(s*C2)
        return 1/(Ru+1/(s*C1)+1/(1/Rb+1/inner))

    p,e=positive(sustain_load,[1e-6,100e-9,18000.],outgoing(4))
    ports['sustain_load']=dict(C4_F=p[0],C5_F=p[1],Q3_input_ohm=p[2],fit=e)
    p,e=positive(lambda x:1/(10000+x[0]+1/(s*x[1])),
                 [15000.,100e-9],outgoing(3))
    ports['Q3_load']=dict(Q2_input_ohm=p[0],C13_F=p[1],fit=e)
    r=linear[linear['group']=='tone']
    s=analog(r)
    t=r['tone']
    reference=phasor(r,'tone_V')/phasor(r,'C2')
    # Resistances and principal capacitors set the tone topology. The measured
    # loaded turnover identifies the two input branch parameters.
    p,e=positive(lambda u:tone_response(s,t,[39000,22000,100000,10e-9,4e-9,*u]),
                 [70000.,100e-9],reference)
    ports['tone']=dict(Q1_input_ohm=p[0],C3_F=p[1],fit=e)
    r=linear[(linear['group']=='volume')&(linear['volume']>0)]
    s=analog(r)
    v=r['volume']
    bottom=100000*v/(1+.1*v)
    resistance=100000*(1-v)+bottom
    p,e=positive(lambda u:bottom/(resistance+1/(s*u[0])),[100e-9],
                 phasor(r,'jack_V')/phasor(r,'C1'))
    ports['volume']=dict(C2_F=p[0],fit=e)
    return ports


def emit(data):
    def number(v):return format(v,'.13g')
    def row(name,v):
        return 'inline constexpr double '+name+'[]{'+','.join(number(x) for x in v)+'};'
    d=data['device']
    fields=('Is_A','nV_V','effective_emitter_ohm','bias_base_V','bias_collector_V','bias_forward_A')
    lines=['// Generated from the frozen V3 measurements by fit.py.','#pragma once','namespace muff15fit {']
    for key in fields:lines.append(row(key,[q[key] for q in d]))
    ports=data['loaded']
    for name,keys in (('sustain_load',('C4_F','C5_F','Q3_input_ohm')),
                      ('Q3_load',('Q2_input_ohm','C13_F')),('input_charge',('C4_F','C5_F')),('tone',('Q1_input_ohm','C3_F')),
                      ('volume',('C2_F',))):
        lines.append(row(name,[ports[name][key] for key in keys]))
    lines.append(row('diode',[data['diode'][key] for key in ('Is_A','nV_V')]))
    return '\n'.join(lines+['}',''])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('lab',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    linear=read(a.lab/'linear.csv.gz')
    port=read(a.lab/'port.csv.gz')
    stages,diodes=fit_device(port)
    for q in stages:
        n=q['stage']
        q.update(bias_base_V=float(np.median(linear[f'B{n}_bias'])),
                 bias_collector_V=float(np.median(linear[f'C{n}_bias'])),
                 bias_forward_A=float(np.median(linear[f'Q{n}_forward_A_bias'])))
    fit=dict(device=stages,diode=diodes,loaded=loaded(linear))
    a.output.mkdir(exist_ok=True)
    (a.output/'fit.json').write_text(json.dumps(fit,indent=2)+'\n')
    (a.output/'identified.h').write_text(emit(fit))


if __name__=='__main__':
    main()
