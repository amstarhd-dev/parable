"""Uncertainty propagation around the existing complex-phasor identification."""
import csv
import json
from pathlib import Path
import numpy as np
from identify import load, identify, MASS_KG, STIFFNESS_N_M

def read_record(path):
    data=load(path)
    with Path(path).open() as handle:
        rows=list(csv.DictReader(handle))
    runs={r['run_id'].strip() for r in rows}
    if len(runs)!=1 or not all(runs):
        raise ValueError('Require a single nonempty run_id per recording')
    sigmas=np.array([[float(r[k]) for r in rows] for k in ['sigma_V','sigma_A','sigma_m_s']])
    if not np.isfinite(sigmas).all() or np.any(sigmas<=0):
        raise ValueError('Positive per-quadrature standard uncertainties required')
    return data,sigmas,runs.pop()

def predict(params,s,m,u):
    r,l,b,c=params
    zm=(MASS_KG+m)*s+c+STIFFNESS_N_M/s
    i=u/(r+s*l+b*b/zm)
    return i,b*i/zm

def perturb(data,sigmas,rng):
    s,m,*channels=data
    return (s,m,*[x+std*(rng.normal(size=x.size)+1j*rng.normal(size=x.size))
                  for x,std in zip(channels,sigmas)])

def evaluate(train_path,test_path,draws=500):
    train,st,train_id=read_record(train_path)
    test,sh,test_id=read_record(test_path)
    if train_id==test_id or all(np.array_equal(a,b) for a,b in zip(train,test)):
        raise ValueError('Independent holdout run required')
    rng=np.random.default_rng(51)
    params=identify(train)
    samples=[]; errors=[]
    for _ in range(draws):
        try:
            sample=identify(perturb(train,st,rng))
        except ValueError:
            continue
        s,m,u,i,v=perturb(test,sh,rng)
        pi,pv=predict(sample,s,m,u)
        samples.append(sample)
        errors.append(np.array([pi-i,pv-v]))
    if len(samples)<max(30,.95*draws):
        raise ValueError('Unstable identification under measurement uncertainty')
    e=np.array(errors)
    s,m,u,i,v=test
    predicted=predict(params,s,m,u)
    raw=np.array(predicted)-np.array([i,v])
    nominal=np.stack((raw.real,raw.imag),axis=-1)
    spread=np.stack((e.real.std(axis=0,ddof=1),e.imag.std(axis=0,ddof=1)),axis=-1)
    # Conservative four-quadrature simultaneous normal screen at each frequency.
    passed=np.all(np.abs(nominal)<=2.50*spread,axis=(0,2))
    freqs=s.imag/(2*np.pi)
    report=[]
    for j,f in enumerate(freqs):
        report.append(dict(Hz=float(f),passes=bool(passed[j]),
                           error_re_im_A=nominal[0,j].tolist(),
                           error_re_im_m_s=nominal[1,j].tolist(),
                           sigma_re_im_A=spread[0,j].tolist(),
                           sigma_re_im_m_s=spread[1,j].tolist()))
    # Do not infer continuous bandwidth across arbitrary gaps in a sweep.
    return dict(train_id=train_id,holdout_id=test_id,draws=draws,accepted_draws=len(samples),
                R_L_Bl_c=list(params),intervals_95_percent=np.percentile(samples,[2.5,97.5],axis=0).T.tolist(),
                passed_tested_Hz=sorted(set(float(f) for f in freqs if np.all(passed[freqs==f]))),
                residuals=report)

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('train'); p.add_argument('holdout')
    args=p.parse_args()
    print(json.dumps(evaluate(args.train,args.holdout),indent=2))
