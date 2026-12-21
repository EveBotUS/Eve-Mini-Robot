"""Analyse an actuator shape (BREP or STEP): main axis, tight envelope, and
axial bolt-hole patterns at each end face.
Usage: python holes.py file [file...]  -> prints JSON lines
"""
import sys, json, math, collections
from OCP.BRep import BRep_Builder, BRep_Tool
from OCP.BRepTools import BRepTools
from OCP.TopoDS import TopoDS_Shape, TopoDS
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.GeomAbs import GeomAbs_Cylinder
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.STEPControl import STEPControl_Reader
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp


def load(p):
    if p.lower().endswith(".brep"):
        s = TopoDS_Shape()
        BRepTools.Read_s(s, p, BRep_Builder())
        return s
    r = STEPControl_Reader()
    r.ReadFile(p)
    r.TransferRoots()
    return r.OneShape()


def cyls(shape):
    out = []
    ex = TopExp_Explorer(shape, TopAbs_FACE)
    while ex.More():
        f = TopoDS.Face_s(ex.Current())
        a = BRepAdaptor_Surface(f)
        if a.GetType() == GeomAbs_Cylinder:
            c = a.Cylinder()
            ax = c.Axis()
            d = ax.Direction(); l = ax.Location()
            # angular extent
            u0, u1 = a.FirstUParameter(), a.LastUParameter()
            v0, v1 = a.FirstVParameter(), a.LastVParameter()
            out.append(dict(r=c.Radius(), d=(d.X(), d.Y(), d.Z()), p=(l.X(), l.Y(), l.Z()),
                            ang=u1 - u0, h=v1 - v0))
        ex.Next()
    return out


def norm(v):
    n = math.sqrt(sum(x * x for x in v)); return tuple(x / n for x in v)


def dot(a, b): return sum(x * y for x, y in zip(a, b))


def sub(a, b): return tuple(x - y for x, y in zip(a, b))


def analyse(path):
    s = load(path)
    cs = cyls(s)
    # main axis: direction carrying the most "big-radius area" (r*ang*h)
    votes = collections.Counter()
    for c in cs:
        if c["r"] > 15:
            d = norm(c["d"]); k = max(range(3), key=lambda i: abs(d[i]))
            votes[k] += c["r"] * c["ang"] * abs(c["h"])
    k = votes.most_common(1)[0][0]
    axis = [0, 0, 0]; axis[k] = 1; axis = tuple(axis)
    # axis location: weighted mean of big cylinders' locations (perp components)
    big = [c for c in cs if c["r"] > 15 and abs(abs(dot(norm(c["d"]), axis)) - 1) < 1e-3]
    big.sort(key=lambda c: -c["r"] * c["ang"])
    o = big[0]["p"]
    b = Bnd_Box(); BRepBndLib.AddOptimal_s(s, b, False, False)
    bb = b.Get()
    lo, hi = bb[k], bb[k + 3]
    # radial envelope
    perp = [i for i in range(3) if i != k]
    rmax = max(c["r"] for c in big if math.hypot(*(sub(c["p"], o)[i] for i in perp)) < 1.0)
    # holes: small cylinders parallel to axis
    holes = {}
    for c in cs:
        if 0.7 <= c["r"] <= 3.5 and abs(abs(dot(norm(c["d"]), axis)) - 1) < 1e-3 and c["ang"] > 1.5:
            v = sub(c["p"], o)
            rr = math.hypot(*(v[i] for i in perp))
            if rr < 3: continue
            key = (round(v[perp[0]], 1), round(v[perp[1]], 1), round(2 * c["r"], 2))
            z = c["p"][k] - o[k]
            holes.setdefault(key, []).append(z)
    holes = [(k2[2], round(2 * math.hypot(k2[0], k2[1]), 1)) for k2 in holes]
    pats = collections.Counter(holes)
    od_lim = 2 * rmax + 20
    biggest_r = sorted({round(c['r']*2,1) for c in big}, reverse=True)[:6]
    g = GProp_GProps(); BRepGProp.VolumeProperties_s(s, g)
    return dict(file=path.split("/")[-1].split("\\")[-1], axis="XYZ"[k], length=round(hi - lo, 1),
                bbox=[round(x, 1) for x in bb], od_est=round(2 * rmax, 1), big_cyl_d=biggest_r,
                volume_cm3=round(g.Mass() / 1000, 1),
                hole_patterns=[dict(hole_d=h, pcd=p, n=n) for (h, p), n in sorted(pats.items(), key=lambda x: (-x[1], x[0])) if n >= 3 and p < od_lim])


for p in sys.argv[1:]:
    try:
        print(json.dumps(analyse(p)), flush=True)
    except Exception as e:
        print(json.dumps(dict(file=p, err=repr(e))), flush=True)
