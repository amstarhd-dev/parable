"""Reduced KW51 structural model using SI units and exp(+jωt)."""
import numpy as np
from scipy.linalg import eigh

# Rounded medians of the 14 tracked global modes, Hz and % critical damping.
# Maes and Lombaert, Zenodo 3745914, trackedmodes.mat, modes.f and modes.xi.
GLOBAL_HZ = [0.511, 1.230, 1.886, 2.446, 2.572, 2.930, 3.553,
             3.909, 4.096, 4.307, 4.859, 5.336, 6.336, 6.876]
GLOBAL_DAMPING_PERCENT = [.149, .059, .725, .056, 1.566, .339, .250,
                          .682, .233, .381, 1.007, .625, .455, 1.065]


def member_modes(refinement=24, *, gauge_fraction=.57):
    """Local vertical bending FE modes of the Section 6 transverse beam."""
    length, area, inertia, shear_factor = 11.75, .05244, .000901, 2.08
    young, density, poisson = 200e9, 7850, .3
    stations = np.r_[0, 1.75 + .75*np.arange(12), length]
    nodes = np.r_[np.concatenate([np.linspace(a, b, refinement, endpoint=False)
                                   for a, b in zip(stations[:-1], stations[1:])]), length]
    size = 2*len(nodes)
    stiffness = np.zeros((size, size))
    mass = np.zeros_like(stiffness)
    for i, spacing in enumerate(np.diff(nodes)):
        curvature = np.array([0, -1, 0, 1])/spacing
        shear = np.array([-1/spacing, -.5, 1/spacing, -.5])
        dofs = slice(2*i, 2*i+4)
        stiffness[dofs, dofs] += spacing*(
            young*inertia*np.outer(curvature, curvature) +
            young/(2*(1+poisson))*area/shear_factor*np.outer(shear, shear))
        mass[dofs, dofs] += density*spacing/6*np.kron(
            [[2, 1], [1, 2]], np.diag([area, inertia]))

    # Pin the local member relative to the moving deck. Pinned ends fix
    # transverse displacement while allowing rotation.
    keep = np.delete(np.arange(size), [0, size-2])
    values, vectors = eigh(stiffness[np.ix_(keep, keep)], mass[np.ix_(keep, keep)],
                           subset_by_value=(0, (2*np.pi*8000)**2))
    modes = np.zeros((size, len(values)))
    modes[keep] = vectors
    drive = .31*length
    gauge = gauge_fraction*length
    grid = .00635
    if not grid/2 < gauge < length-grid/2:
        raise ValueError("The full gauge grid must lie on the member")
    displacement = np.array([np.interp(drive, nodes, mode) for mode in modes[::2].T])
    strain = np.array([-.25*(np.interp(gauge+grid/2, nodes, mode) -
                             np.interp(gauge-grid/2, nodes, mode))/grid
                       for mode in modes[1::2].T])
    return np.sqrt(values), displacement, strain


def response(s, modes, member_damping=.006):
    """Collocated deck receptance and axial surface strain per delivered newton."""
    flexibility = np.zeros_like(s, dtype=complex)
    strain_per_newton = np.zeros_like(flexibility)
    for omega, drive, gauge in zip(*modes, strict=True):
        modal = 1/(s*s + 2*member_damping*omega*s + omega**2)
        flexibility += drive**2*modal
        strain_per_newton += drive*gauge*modal
    # Represent global motion at both supports as common vertical translation.
    # Use a provisional driving-point effective mass per mode. Common translation
    # contributes to deck mobility without producing curvature in the local beam.
    for hz, percent in zip(GLOBAL_HZ, GLOBAL_DAMPING_PERCENT, strict=True):
        omega = 2*np.pi*hz
        flexibility += 1/(230000*(s*s + 2*percent/100*omega*s + omega**2))
    return flexibility, strain_per_newton
