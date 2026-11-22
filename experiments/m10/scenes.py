"""Procedural M10 developer scenes with analytic labels. No hydrodynamic truth.

The arrays are snapshots of prescribed smooth kinematic patterns, not solutions
of continuity, gravity, chemistry or cooling. Their labels specify fixture
geometry and persistence, not cold cores, source abundances or star formation.
"""

import numpy as np


KINDS = (
    "nested", "sheet_only", "disconnected_crossing", "shear", "throughflow",
    "filament", "knot", "density_peak", "transient",
)
DEVELOPMENT_SEEDS = dict(zip(KINDS, range(7100,7100+len(KINDS))))


def _rotation(rng):
    q, r = np.linalg.qr(rng.normal(size=(3,3)))
    q *= np.sign(np.diag(r))
    if np.linalg.det(q)<0:
        q[:,0] *= -1
    return q


def _object(identifier, center, frame, widths, rank, amplitude, rate,
            parent_id=None, persist=True):
    return dict(id=identifier, center=np.asarray(center), frame=np.asarray(frame),
                widths=np.asarray(widths), axis_count=rank, amplitude=amplitude,
                rate=rate, parent_id=parent_id, persist=persist)


def _sample_object(grid, item, displacement, t):
    local = (grid-item["center"]-displacement)@item["frame"]
    widths = item["widths"]
    scaled = local/widths
    rr = np.sum(scaled**2,axis=-1)
    window = np.exp(-.5*rr)
    density = item["amplitude"] * window
    grad = np.zeros(3)
    rank = item["axis_count"]
    if rank:
        grad[-rank:] = item["rate"]
    taper = 1. if item["persist"] else np.exp(-(t/.17)**4)
    vel = ((-taper * local * grad)*window[...,None]) @ item["frame"].T
    return density, vel, rr<=1


def create_scene(kind, seed, n=40):
    """Create ordered (x,y,z) fixtures over [-1,1] with time as first array axis.

    `density` is the first epoch; `density_frames` and `velocity` share times.
    Observed bulk drift is common; `pattern_velocity` is the known synthetic
    frame speed, not an outcome. Use `truth` for scoring only.
    """
    if kind not in KINDS:
        raise ValueError(f"unknown M10 fixture {kind!r}")
    if n<24:
        raise ValueError("requires at least 24 cells per axis")
    rng = np.random.default_rng(seed)
    axis = np.linspace(-1.,1.,n)
    grid = np.stack(np.meshgrid(*[axis]*3,indexing="ij"),axis=-1)
    times = np.array([0.,.35,.7])
    center = rng.uniform(-.16,.16,3)
    frame = _rotation(rng)
    drift = rng.uniform(-.11,.11,3)
    sizes = rng.uniform(.91,1.09,3)
    contrast = rng.uniform(.85,1.15)
    rates = rng.uniform(.85,1.15,3)
    assets, notes = [], []

    def add(name, widths, rank, amplitude, rate, *, parent=None,
            loc=center, axes=frame, persistent=True):
        assets.append(_object(name,loc,axes,np.asarray(widths)*sizes,rank,
                             amplitude*contrast,rate,parent,persistent))

    if kind in ("nested","sheet_only"):
        add("sheet",(.52,.48,.14),1,2.,1.4*rates[0])
    if kind=="nested":
        # Each smaller component adds independent convergent axes. A filament
        # component supplies its transverse pair; the sheet remains present.
        add("filament",(.34,.14,.105),2,1.7,1.5*rates[1],parent="sheet")
        add("knot",(.105,.095,.083),3,2.1,2.1*rates[2],parent="filament")
    if kind=="filament":
        add("filament",(.51,.17,.15),2,3.,1.65*rates[1])
    if kind=="knot":
        add("knot",(.16,.15,.14),3,3.8,2.0*rates[2])
    if kind=="disconnected_crossing":
        # Rotate both projected tracks together around the sightline. Swap
        # their long axes by 90° and separate physically by 0.65 z-units.
        ang = rng.uniform(0.,2*np.pi)
        c,s = np.cos(ang),np.sin(ang)
        rot = np.array([[c,-s,0.],[s,c,0.],[0.,0.,1.]])
        rot90 = np.array([[0.,-1.,0.],[1.,0.,0.],[0.,0.,1.]])
        add("track_a",(.49,.14,.115),2,2.9,1.6*rates[1],loc=center+[0,0,.325],axes=rot)
        add("track_b",(.49,.14,.115),2,2.9,1.6*rates[1],loc=center-[0,0,.325],axes=rot@rot90)
        notes.append("Two rank-2 targets intersect in projection along +z but are disconnected in 3D; no compact knot.")
    if kind in ("density_peak","throughflow","shear","transient"):
        if kind=="density_peak":
            # A compact density peak on a ridge with no persistent peculiar flow.
            add("passive_ridge",(.54,.17,.13),0,2.2,0.)
            add("passive_peak",(.13,.12,.11),0,4.2,0.)
        elif kind=="throughflow":
            add("passive_peak",(.21,.17,.12),0,3.4,0.)
        elif kind=="shear":
            add("passive_ridge",(.52,.18,.12),0,2.8,0.)
        else:
            add("fleeting_convergence",(.18,.16,.14),3,3.2,2.0*rates[2],persistent=False)
            notes.append("Compact inflow at first epoch only; no persistent target.")

    # Low-amplitude coherent nuisance perturbations, identical phase evolution
    # across each scene; no seeds depend on detector outputs.
    mode = rng.uniform(2.,9.,(4,3))
    phases = rng.uniform(0.,2*np.pi,4)
    density_frames, velocity_frames, objects, exclusions = [], [], [], []
    for ti,t in enumerate(times):
        displacement = t*drift
        pat = grid-displacement-center
        noise = np.stack([np.sin(pat@wave+phase) for wave,phase in zip(mode,phases)],axis=-1)
        density = 1+.045*noise[...,0]
        velocity = drift + .008*noise[...,1:].copy()
        for item in assets:
            delta, peculiar, mask = _sample_object(grid,item,displacement,t)
            density += delta
            velocity += peculiar
            if ti==0:
                record=dict(id=item["id"], parent_id=item["parent_id"],
                            axis_count=item["axis_count"], center=item["center"].tolist(),
                            halfwidths=item["widths"].tolist(), orientation=item["frame"].tolist(),
                            mask=mask.copy(), detect=bool(item["axis_count"] and item["persist"]))
                (objects if record["detect"] else exclusions).append(record)
        if kind=="throughflow":
            # Relative throughflow survives bulk subtraction; one face enters
            # and the opposite face exits, even where the density is high.
            velocity += .58*frame[:,2]
        elif kind=="shear":
            local = pat@frame
            velocity += (1.8*local[...,1,None])*frame[:,0]
        density_frames.append(density)
        velocity_frames.append(velocity)
    density_frames, velocity_frames = np.asarray(density_frames), np.asarray(velocity_frames)
    return dict(positions=axis, density=density_frames[0],density_frames=density_frames,
                velocity=velocity_frames,times=times,pattern_velocity=drift,
                truth=dict(kind=kind,objects=objects, excluded=exclusions,
                           notes=notes,seed=int(seed)))


def dev_scenes(n=40):
    """Only disclosed development fixtures; held-out seeds are external."""
    return [create_scene(kind,seed,n) for kind,seed in DEVELOPMENT_SEEDS.items()]
