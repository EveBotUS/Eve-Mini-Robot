"""Render joint neighbourhoods of an assembly STEP to PNG (matplotlib, shaded triangles).
Usage: python render.py <assembly.stp> <report.json> <out_dir> [joint indices comma-separated]
Each joint: two views (along the actuator axis and perpendicular), cropped to a box around the actuator.
RobStride = dark, *_COTS modified parts = orange, SHIM = yellow, others = light grey (semi-transparent)."""
import sys, os, json, math
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
from OCP.TopoDS import TopoDS
from OCP.BRep import BRep_Tool
from OCP.TopLoc import TopLoc_Location
from common import *

asm, repf, outd = sys.argv[1:4]
sel = [int(x) for x in sys.argv[4].split(',')] if len(sys.argv) > 4 else None
os.makedirs(outd, exist_ok=True)
R = json.load(open(repf))
doc, st = load_doc(asm)
parts = []


def cb(lref, ldef, loc, path):
    if st.IsAssembly_s(ldef):
        return
    prod = path[-1][0]
    if prod == 'COMPOUND':
        return
    if prod in ('SOLID', ''):
        prod = path[-2][0]
    shp = st.GetShape_s(ldef).Moved(loc)
    bb = bbox(shp)
    if bb is not None:
        parts.append((prod, shp, bb))


for r in roots(st):
    walk(st, r, cb=cb)
allbb = np.array([p[2] for p in parts])
print('parts', len(parts), flush=True)


def tris(shape):
    BRepMesh_IncrementalMesh(shape, 0.4, False, 0.5, True)
    out = []
    e = TopExp_Explorer(shape, TopAbs_FACE)
    while e.More():
        f = TopoDS.Face_s(e.Current()); loc = TopLoc_Location()
        T = BRep_Tool.Triangulation_s(f, loc)
        if T is not None:
            tr = loc.Transformation()
            P = np.array([[T.Node(i).Transformed(tr).X(), T.Node(i).Transformed(tr).Y(), T.Node(i).Transformed(tr).Z()]
                          for i in range(1, T.NbNodes() + 1)])
            for k in range(1, T.NbTriangles() + 1):
                a, b, c = T.Triangle(k).Get()
                out.append(P[[a - 1, b - 1, c - 1]])
        e.Next()
    return out


def color(prod):
    if prod.startswith('ROBSTRIDE'):
        return (0.15, 0.15, 0.18, 1.0)
    if prod.endswith('_COTS'):
        return (0.95, 0.45, 0.1, 0.9)
    if prod.startswith('SHIM'):
        return (0.95, 0.85, 0.1, 1.0)
    return (0.75, 0.78, 0.82, 0.25)


for j in R['joints']:
    if sel is not None and j['idx'] not in sel:
        continue
    M = np.array(j['M_rs']); c = M[:3, 3]; ax = np.array(j['n_in'])
    half = 75.0
    lo, hi = c - half, c + half
    m = np.all((allbb[:, :3] <= hi) & (allbb[:, 3:] >= lo), axis=1)
    polys, cols = [], []
    for i in np.nonzero(m)[0]:
        prod, shp, bb = parts[i]
        if np.max(bb[3:] - bb[:3]) < 3:
            continue
        T = tris(shp)
        # crop triangles to the box
        T = [t for t in T if np.all((t.mean(0) >= lo) & (t.mean(0) <= hi))]
        polys += T; cols += [color(prod)] * len(T)
    if not polys:
        continue
    fig = plt.figure(figsize=(14, 7))
    u, v = perp_basis(ax)
    for k, (elev, azim, title) in enumerate(((20, 30, 'iso'), (0, 0, 'side'))):
        a3 = fig.add_subplot(1, 2, k + 1, projection='3d')
        # rotate so that actuator axis is the plot's x-axis for the side view
        Rm = np.vstack([ax, u, v])
        PP = [(t - c) @ Rm.T for t in polys]
        pc = Poly3DCollection(PP, facecolors=cols, edgecolors='none', linewidths=0)
        a3.add_collection3d(pc)
        a3.set_xlim(-half, half); a3.set_ylim(-half, half); a3.set_zlim(-half, half)
        a3.set_box_aspect((1, 1, 1)); a3.view_init(elev=elev, azim=azim if k == 0 else -90)
        a3.set_title(f"J{j['idx']:02d} {j['cls']}->{j['model']} ({title}; x = actuator axis into body)")
        a3.set_axis_off()
    fn = os.path.join(outd, f"J{j['idx']:02d}_{j['cls']}_{j['model']}.png")
    plt.tight_layout(); plt.savefig(fn, dpi=110); plt.close(fig)
    print('saved', fn, len(polys), flush=True)
