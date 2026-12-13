"""Reduced 3D KW51 frame for offline acoustic studies, SI units."""
import sys
from pathlib import Path
import numpy as np
from scipy.linalg import block_diag, eigh
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'strain_gauge'))
from array2018 import PLACES, section_strain

# A, Iy, Iz, torsion constant, shear correction denominators
GIRDER = (.07688,.00144,.0101,.000101,2.93,1.91)
ARCH = (.2097,.0379,.0543,.0661,2.04,2.84)
DIAGONAL = (.02089,.000384,.000376,.000596,2.35,2.30)
BRACE = (.03289,.00288,.00288,.00577,2,2)
CROSS = (.05244,.000901,.00563,.0000276,2.65,2.08)
# Each of two equivalent longitudinal strips carries six ribs and half the plate.
STRIP = (6*.01339+5.875*.015,.008,.0025,.0019,2.2,2.7)


def beam(a,b,section,extra):
    area,iy,iz,j,fy,fz = section
    length = np.linalg.norm(b-a)
    x = (b-a)/length
    ref = [0,0,1] if abs(x[2]) < .98 else [1,0,0]
    z = np.cross(x,ref)
    z /= np.linalg.norm(z)
    y = np.cross(z,x)
    rotation = np.array([x,y,z])
    transform = block_diag(*([rotation]*4))
    young = 200e9
    shear = young/2.6
    k = np.zeros((12,12))
    pair = np.array([[1,-1],[-1,1]])
    for dof, rigidity in [(0,young*area),(3,shear*j)]:
        ids = [dof,dof+6]
        k[np.ix_(ids,ids)] = rigidity/length*pair
    for ids,inertia,factor,sign in [([1,5,7,11],iz,fy,1),([2,4,8,10],iy,fz,-1)]:
        phi = 12*young*inertia*factor/(shear*area*length**2)
        r = sign*6*length
        c = (4+phi)*length**2
        d = (2-phi)*length**2
        k[np.ix_(ids,ids)] = young*inertia/(length**3*(1+phi))*np.array(
            [[12,r,-12,r],[r,c,-r,d],[-12,-r,12,-r],[r,d,-r,c]])
    mass = np.diag([(7850*area+extra)]*3+[7850*(iy+iz),7850*iy,7850*iz])
    m = length/6*np.kron([[2,1],[1,2]],mass)
    return transform.T@k@transform, transform.T@m@transform, k@transform


def solve():
    nodes = []
    edges = []
    def node(x,y,z):
        nodes.append(np.array([x,y,z]))
        return len(nodes)-1

    def connect(a,b,section,extra=0,key=None):
        edges.append((a,b,section,extra,key))

    lower = np.array([11.258,22.758,34.558,46.358,58.158,69.958,81.758,93.558,105.058])
    upper = np.array([17.158,28.658,40.458,52.258,64.058,75.858,87.658,99.158])
    half = np.cumsum([0,2.313,1.878,3.534,3.533,3.833,3.834,3.833]+[3.933,3.934,3.933]*3)
    cross = np.round(np.r_[half,116.316-half[-2::-1]],4)
    braces = [20.991,44.391,71.925,95.325]
    stations = [p[2] for p in PLACES[:8]]
    grid = np.unique(np.round(np.r_[cross,(cross[1:]+cross[:-1])/2,lower,upper,
                                   stations,braces,.658,115.658],4))
    deck = {}
    arches = {}
    fixed = []
    for side,y in [('A',0.),('C',11.75)]:
        for x in grid:
            deck[side,x] = node(x,y,.2719)
            if x in (.658,115.658):
                fixed.extend(6*deck[side,x]+np.arange(3))
            if x in (0.,116.316):
                arches[side,x] = deck[side,x]
            else:
                arches[side,x] = node(x,y,-.0056679878*x*x+.659277672*x+.341695)
        for x,end in zip(grid,grid[1:]):
            connect(deck[side,x],deck[side,end],GIRDER,key=(side,x))
            connect(arches[side,x],arches[side,end],ARCH)
        for i,top in enumerate(upper):
            for bottom in (lower[i],lower[i+1]):
                a,b = deck[side,bottom],arches[side,top]
                distance = np.linalg.norm(nodes[b]-nodes[a])
                offset = [3.195,3.102][i-5] if i in (5,6) else 3.15
                fractions = np.linspace(0,1,9)
                fractions[1] = offset/distance
                fractions = np.sort(fractions)
                prev = a
                for index,t in enumerate(fractions[1:]):
                    nxt = b if t==1 else node(*(nodes[a]*(1-t)+nodes[b]*t))
                    key = None
                    if side=='A' and i in (5,6) and bottom==lower[i] and index==1:
                        key = ('A20' if i==5 else 'A23',None)
                    connect(prev,nxt,DIAGONAL,key=key)
                    prev = nxt
    for x in braces:
        connect(arches['A',x],arches['C',x],BRACE)
    for x in cross:
        row = [deck['A',x],node(x,3.6425,.2719),node(x,8.1075,.2719),deck['C',x]]
        for left,right in zip(row,row[1:]):
            connect(left,right,CROSS)
        if x:
            for j in (1,2):
                connect(previous[j],row[j],STRIP,extra=1700*.66*5.875)
        if x==58.158:
            drive = 6*row[1]+2
        previous = row

    n = len(nodes)*6
    k = np.zeros((n,n))
    m = np.zeros_like(k)
    sections = {}
    for a,b,section,extra,key in edges:
        ids = np.r_[6*a+np.arange(6),6*b+np.arange(6)]
        ke,me,local = beam(nodes[a],nodes[b],section,extra)
        k[np.ix_(ids,ids)] += ke
        m[np.ix_(ids,ids)] += me
        if key is not None:
            sections[key] = ids,local[[0,4,5]]
    keep = np.delete(np.arange(n),fixed)
    k = k[np.ix_(keep,keep)]
    m = m[np.ix_(keep,keep)]
    print('Nodes, elements, free DOFs',len(nodes),len(edges),len(keep),flush=True)
    values,vectors = eigh(k,m,driver='gvd')
    assert values[0]>0
    modes = np.zeros((n,len(values)))
    modes[keep] = vectors
    forces = {key: -(op@modes[ids]).T for key,(ids,op) in sections.items()}
    output = section_strain(forces)
    participation = modes[drive]
    static = np.linalg.solve(k,(keep==drive).astype(float))
    modal_static = vectors@(participation/values)
    error = np.linalg.norm(static-modal_static)/np.linalg.norm(static)
    print('Static relative error',error,flush=True)
    assert error < 1e-4
    return np.sqrt(values),participation,output


if __name__=='__main__':
    w,p,g = solve()
    print('First modes',w[:20]/(2*np.pi),'modes under 4 kHz',sum(w<8000*np.pi))
    np.savez('span.npz',omega=w,drive=p,gauge=g)
