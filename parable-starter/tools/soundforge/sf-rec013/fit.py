"""Identify TS808 reduced transfer coefficients from fixed training CSVs."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares


def complex_column(data, name):
    return data[name+'_re'] + 1j*data[name+'_im']


def rms(z):
    return float(np.sqrt(np.mean(abs(z)**2)))


def fit(log_start, prediction, measured, limits=None):
    def residual(p):
        z=prediction(np.exp(p))/measured-1
        return np.r_[z.real,z.imag]
    bounds=(-np.inf,np.inf) if limits is None else np.log(limits)
    result=least_squares(residual,np.log(log_start),bounds=bounds,ftol=1e-12,xtol=1e-12,
                         gtol=1e-12,max_nfev=2500)
    if not result.success:
        raise RuntimeError(result.message)
    values=np.exp(result.x)
    ratio=prediction(values)/measured
    return values.tolist(),dict(relative_rms=rms(ratio-1),
                                max_dB=float(np.max(abs(20*np.log10(abs(ratio))))),
                                max_deg=float(np.max(abs(np.angle(ratio,deg=True)))))


def hp(s,p):
    return s/(s+p)


def linear(path):
    x=np.genfromtxt(path,names=True,delimiter=',',encoding='utf8',dtype=None)
    if len(x)!=450 or np.any(x['faults']):
        raise ValueError('Unexpected or faulted linear training data')
    # Real fit against the reference's actual 768 kHz trapezoidal frequency.
    s=2j*768000*np.tan(np.pi*x['bin_hz']/768000)
    plus=complex_column(x,'plus')
    source=complex_column(x,'in')
    clip=complex_column(x,'clip')
    tone=complex_column(x,'tone')
    jack=complex_column(x,'jack')
    loaded=complex_column(x,'i_loaded')
    c=x['tone_control']
    input_params,input_err=fit([.99,95,120],lambda p:p[0]*hp(s,p[1])*hp(s,p[2]),plus/source,
                              [[.5,1,1],[1.5,1000,1000]])
    selective,select_err=fit([1/4700,4527],lambda p:p[0]*hp(s,p[1]),loaded/plus,
                            [[1e-4,2500],[4e-4,7500]])
    # Constrain the active Tone to the measured circuit family. A 220 nF
    # branch on an electrical wiper contributes the t(1-t) impedance.
    def active(p):
        dc,c5,c6,r_series,r_pot,r_fb=p
        tau=r_series+r_pot*c*(1-c)
        return (1+s*(tau+r_fb*c))/((dc+c5*s)*(1+s*tau)+(1-c)*c6*s)
    nominal=np.array([1.1,220e-6,220e-6,48.4e-6,.0044,220e-6])
    tone_params,tone_err=fit(nominal,active,tone/clip,[nominal*.7,nominal*1.4])
    levels=[]
    for l in np.unique(x['level']):
        if abs(l-.57)<.001:
            continue
        select=x['level']==l
        p,z=s[select],jack[select]/tone[select]/l
        one,e1=fit([.91,110],lambda v:v[0]*hp(p,v[1]),z,[[.5,1],[1.2,600]])
        two,e2=fit([.91,60,145],lambda v:v[0]*hp(p,v[1])*hp(p,v[2]),z,
                   [[.5,1,1],[1.2,800,800]])
        levels.append(dict(level=float(l),normalized_gain=two[0],poles_rad_s=sorted(two[1:]),
                           one_pole=e1,one_gain=one[0],one_rad_s=one[1],two_poles=e2))
    if len(levels)!=9:
        raise ValueError('Level grid missing')
    return dict(input=input_params,input_fit=input_err,selective=selective,selective_fit=select_err,
                tone=tone_params,tone_fit=tone_err,levels=levels)


def nonlinear(path):
    x=np.genfromtxt(path,names=True,delimiter=',')
    if len(x)!=3840:
        raise ValueError('Port measurements missing')
    z=x[x['open_D2']==0]
    gap=z['gap']
    current=z['i_diodes']
    w=np.maximum(np.abs(current),1e-6)
    def residual(p):
        isat,nv=np.exp(p)
        return (2*isat*np.sinh(gap/nv)-current)/w
    result=least_squares(residual,np.log([2.52e-9,.045]),ftol=1e-13,xtol=1e-13,gtol=1e-13)
    if not result.success:
        raise RuntimeError('Diode fit failed')
    scales=np.exp(result.x)
    drive_rows=[]
    for d in np.unique(z['drive']):
        a=z[z['drive']==d]
        rows=[]
        for v in np.unique(a['volts']):
            q=a[a['volts']==v]
            deriv=np.gradient(q['gap'],q['seconds'])
            rows.append(np.c_[q['gap'][1:-1],deriv[1:-1]*1e-7,
                              (q['i_loaded']-q['i_diodes'])[1:-1]])
        probes=np.vstack(rows)
        solution=np.linalg.lstsq(probes[:,:2],probes[:,2],rcond=None)[0]
        drive_rows.append((d,1/solution[0],solution[1]*1e-7,
                           rms(probes[:,:2]@solution-probes[:,2])))
    rows=np.asarray(drive_rows)
    taper=lambda p:np.exp(p[0])+np.exp(p[1])*np.expm1(np.log(20)*rows[:,0])/19
    rfit=least_squares(lambda p: np.log(taper(p)/rows[:,1]), np.log([51000,500000]),
                       ftol=1e-13,xtol=1e-13,gtol=1e-13)
    return dict(isat_A=float(scales[0]),thermal_V=float(scales[1]),
                 weighted_diode_rms=rms(result.fun),feedback_ohm=np.exp(rfit.x).tolist(),
                 amp_model_memory_F=float(np.median(rows[:,2])),
                 port_fit_rows=[dict(drive=float(d),resistance_ohm=float(r),dynamic_F=float(c),rms_A=float(e))
                                for d,r,c,e in rows])


def header(c):
    def vector(name,items):
        return 'inline constexpr double '+name+'[]{'+', '.join(f'{x:.12g}' for x in items)+'};'
    result=['// Generated from SF-010 training measurements with fit.py.',
            '#pragma once','namespace identified {']
    for k in ('input','selective','tone','feedback_ohm'):
        result.append(vector(k,c[k]))
    for name in ('isat_A','thermal_V','amp_model_memory_F'):
        result.append(f'inline constexpr double {name}={c[name]:.12g};')
    for name in ('level','one_gain','one_rad_s'):
        result.append(vector(name,[r[name] for r in c['levels']]))
    for i in range(2):
        result.append(vector('level_pole_'+str(i),[r['poles_rad_s'][i] for r in c['levels']]))
    return '\n'.join(result+['}',''])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('linear','port','out'):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    out=dict(**linear(a.linear),**nonlinear(a.port))
    a.out.mkdir(exist_ok=True)
    (a.out/'fit.json').write_text(json.dumps(out,indent=2)+'\n')
    (a.out/'identified.h').write_text(header(out))


if __name__=='__main__':
    main()
