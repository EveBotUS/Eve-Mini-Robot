import sys, json, numpy as np
from OCP.STEPControl import STEPControl_Reader
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE
from OCP.TopoDS import TopoDS
from OCP.BRep import BRep_Tool
from OCP.TopLoc import TopLoc_Location
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.patches import Rectangle
layout, tree, out = sys.argv[1:4]
r = STEPControl_Reader(); r.ReadFile(layout); r.TransferRoots(); s = r.OneShape()
BRepMesh_IncrementalMesh(s, 1.5, False, 0.6, True)
tris = []
ex = TopExp_Explorer(s, TopAbs_FACE)
while ex.More():
    f = TopoDS.Face_s(ex.Current()); loc = TopLoc_Location()
    t = BRep_Tool.Triangulation_s(f, loc)
    if t is not None:
        tr = loc.Transformation()
        P = np.array([[*t.Node(i).Transformed(tr).Coord()] for i in range(1, t.NbNodes() + 1)])
        for k in range(1, t.NbTriangles() + 1):
            a, b, c = t.Triangle(k).Get(); tris.append(P[[a - 1, b - 1, c - 1]])
    ex.Next()
T = np.array(tris); print("tris", len(T))
rows = json.load(open(tree))
J = [x for x in rows if x["name"].upper().startswith("JOINT_")]
body = [x for x in rows if x["depth"] == 1]
fig, axs = plt.subplots(1, 2, figsize=(14, 12))
for ax, (i, j, ttl) in zip(axs, [(1, 2, "FRONT (Y–Z)"), (0, 2, "SIDE (X–Z)")]):
    for x in body:
        b = x["bbox"]; ax.add_patch(Rectangle((b[i], b[j]), b[i + 3] - b[i], b[j + 3] - b[j], fill=False, ec="#adb5bd", lw=0.8, ls=":"))
    ax.add_collection(PolyCollection(T[:, :, [i, j]], fc="#1f3864", ec="none", alpha=0.10))
    for x in J:
        b = x["bbox"]; ax.add_patch(Rectangle((b[i], b[j]), b[i + 3] - b[i], b[j + 3] - b[j], fill=False, ec="#e8590c", lw=1.3))
    ax.set_aspect("equal"); ax.autoscale_view(); ax.set_title(ttl); ax.grid(alpha=0.2)
axs[0].text(0.01, 0.01, "orange = original JoyIn module envelopes; navy = RobStride RS00/RS10P/RS03 + adapters (variant B); dotted = subassembly bounds",
            transform=axs[0].transAxes, fontsize=8)
fig.suptitle("Eve Mini — COTS actuator placement check (variant B)", fontsize=14)
fig.savefig(out, dpi=110, bbox_inches="tight")
