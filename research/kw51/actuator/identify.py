"""Identify a low-level shaker on a bench from synchronized terminal phasors."""
import argparse
import csv
from pathlib import Path
import numpy as np

MASS_KG = 2.24
STIFFNESS_N_M = 15800

def fit_real(matrix, target):
    a = np.vstack((matrix.real, matrix.imag))
    y = np.r_[target.real,target.imag]
    scales = np.linalg.norm(a,axis=0)
    if not np.all(scales>0):
        raise ValueError('Unexcited parameter')
    a = a/scales
    x,_,rank,singular = np.linalg.lstsq(a,y,rcond=None)
    if rank != a.shape[1] or singular[0]/singular[-1]>1e6:
        raise ValueError('Poor identification conditioning')
    return x/scales

def load(path):
    with open(path,newline='') as stream:
        rows=list(csv.DictReader(stream))
    def col(key):
        return np.array([float(row[key]) for row in rows])
    f=col('Hz')
    m=col('added_kg')
    def phasor(name):
        return col(name+'_re')+1j*col(name+'_im')
    u,i,v = [phasor(key) for key in ['volts','amps','m_s']]
    if len(f)<3 or np.any(f<=0) or np.any(m<0) or not all(np.isfinite(c).all() for c in (f,m,u,i,v)):
        raise ValueError('Expected three or more finite bench observations')
    return 2j*np.pi*f,m,u,i,v

def identify(observations):
    s,m,u,i,v = observations
    # U = R I + L sI + Bl v.  All unknown coefficients are real.
    R,L,Bl = fit_real(np.column_stack((i,s*i,v)),u)
    # Rigid added mass co-moves with the armature; no additional damping.
    inertial_elastic=(s*(MASS_KG+m)+STIFFNESS_N_M/s)*v
    c,=fit_real(v[:,None],Bl*i-inertial_elastic)
    if min(R,L,Bl,c)<=0:
        raise ValueError('Non-passive fit or inconsistent velocity polarity')
    return R,L,Bl,c

def residuals(params, observations):
    s,m,u,i,v=observations
    R,L,Bl,c=params
    mech=s*(MASS_KG+m)+c+STIFFNESS_N_M/s
    expected_i=u/(R+L*s+Bl**2/mech)
    expected_v=Bl*expected_i/mech
    def relative(pred,measured):
        norm=np.linalg.norm(measured)
        if norm==0:
            raise ValueError('Validation record has zero response')
        return np.linalg.norm(pred-measured)/norm
    return relative(expected_i,i),relative(expected_v,v)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('training',type=Path)
    parser.add_argument('holdout',type=Path)
    parser.add_argument('--uncertainty',action='store_true',
                        help='Propagate per-quadrature instrument uncertainty and report holdout errors')
    args=parser.parse_args()
    if args.uncertainty:
        import json
        from uncertainty_fit import evaluate
        print(json.dumps(evaluate(args.training,args.holdout),indent=2))
        raise SystemExit(0)
    if args.training.resolve()==args.holdout.resolve():
        parser.error('Use a separate held-back measurement file')
    params=identify(load(args.training))
    print(dict(zip(('R_ohm','L_H','Bl_N_per_A','c_Ns_per_m'),map(float,params))))
    print('Holdout normalized complex RMS error, current and velocity:',
          *residuals(params,load(args.holdout)))
