"""Eve Mini COTS mechanical build.

1. Loads the Zeroth Bridge / Eve Mini 3.0 STEP (XCAF, keeps names/colours).
2. Replaces every JoyIn joint module with its RobStride replacement plus a
   stator-ring and rotor-disc interface adapter, coaxial with the original
   joint axis and with the adapter's link-side face on the original output face
   (so the original links/brackets keep their position).
3. Interference check: envelope of new actuator+adapters vs surrounding
   structure (intrusion volume, per joint), and the same for the original
   body envelope as a baseline.
4. Writes: new STEP assembly, adapter STEP/DXF/PNG drawings, JSON + CSV reports,
   structural part list for the BOM.

Usage: python build_cots.py <orig.stp> <robstride_dir> <out_dir> <variant>
variant: B (RS00/RS10P/RS03, recommended) or A (RS00/RS06/RS03)
"""
import sys, os, json, math, csv, time, collections
from OCP.STEPCAFControl import STEPCAFControl_Reader, STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_Reader, STEPControl_Writer, STEPControl_AsIs
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString, TCollection_AsciiString
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ColorSurf
from OCP.TDF import TDF_LabelSequence, TDF_Label, TDF_Tool
from OCP.TDataStd import TDataStd_Name
from OCP.TopLoc import TopLoc_Location
from OCP.gp import gp_Trsf, gp_Ax3, gp_Ax2, gp_Ax1, gp_Pnt, gp_Dir, gp_Vec
from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Common, BRepAlgoAPI_Fuse
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_SOLID
from OCP.Quantity import Quantity_Color, Quantity_TOC_RGB
from OCP.IFSelect import IFSelect_RetDone
from OCP.Interface import Interface_Static

ORIG, RSDIR, OUT, VARIANT = sys.argv[1:5]
os.makedirs(OUT, exist_ok=True)
ADIR = os.path.join(OUT, "adapters"); os.makedirs(ADIR, exist_ok=True)
RDIR = os.path.join(OUT, "reports"); os.makedirs(RDIR, exist_ok=True)

# ----------------------------------------------------------------- data
# Original JoyIn module frames (prototype coordinates, measured from CAD)
ORIG_FRAMES = {
    "10NM": dict(axis=(0, 0, 1), centre=(-12.98, 3.92, 79.6), out=(0, 0, 1), body_d=40.0, body_l=43.4),
    "25NM": dict(axis=(0, 1, 0), centre=(1.59, -24.4, 57.0), out=(0, -1, 0), body_d=57.0, body_l=50.9),
    "55NM": dict(axis=(0, 1, 0), centre=(-8.05, -25.6, 57.0), out=(0, -1, 0), body_d=57.0, body_l=57.7),
}
# RobStride models: output face z (min z, output faces -Z), envelope radius, length, mass
RS = {
    "RS00": dict(step="CAN2.0/RS00/RS00-20261117.stp", z0=-6.0, r=28.5, L=52.1, mass=0.330),
    "RS10P": dict(step="CAN2.0/10P/RS10P-20261030.stp", z0=-14.5, r=28.5, L=60.6, mass=0.460),
    "RS06": dict(step="CAN2.0/RS06/RS06-20261030.stp", z0=-1.5, r=43.5, L=50.5, mass=0.615),
    "RS03": dict(step="CAN2.0/RS03/RS03-20261030.stp", z0=0.0, r=51.0, L=56.6, mass=0.928),
}
ORIG_MASS = {"10NM": 0.1682, "25NM": 0.365, "55NM": 0.450}  # BRIDGE paper Table 3
CHOICE = {"B": {"10NM": "RS00", "25NM": "RS10P", "55NM": "RS03"},
          "A": {"10NM": "RS00", "25NM": "RS06", "55NM": "RS03"}}[VARIANT]

# Adapter definitions. Each pattern: n, pcd, hole Ø, kind, angles (deg) or (phase, step)
# kind: 'clr' = clearance + counterbore on link side (screw into RobStride thread)
#       'tap' = tapped through (replicates original module interface)
def ring(n, pcd, d, kind, phase=0.0, step=None, angles=None, thread="", cb=None):
    if angles is None:
        step = step or 360.0 / n
        angles = [phase + i * step for i in range(n)]
    return dict(n=len(angles), pcd=pcd, d=d, kind=kind, angles=angles, thread=thread, cb=cb)

ADAPTERS = {
    # class A: RS00 -> original 10 N·m interface
    ("10NM", "RS00"): dict(
        t=5.0,
        stator=dict(od=62.0, id=37.0, pats=[
            ring(6, 53.0, 3.4, "clr", 30, 60, thread="M3 SHCS into RS00 housing", cb=(6.0, 3.2)),
            ring(8, 42.0, 2.5, "tap", angles=[35, 55, 125, 145, 215, 235, 305, 325], thread="M3x0.5 thru (orig. 10Nm housing pattern)")]),
        rotor=dict(od=35.0, id=8.0, pats=[
            ring(6, 27.0, 3.4, "clr", 30, 60, thread="M3 low-head (DIN 7984) into RS00 output", cb=(5.8, 2.4)),
            ring(3, 19.0, 2.5, "tap", angles=[130, 250, 10], thread="M3x0.5 thru (orig. output pattern, re-clocked +14deg)"),
            ring(3, 19.0, 3.0, "pin", angles=[50, 170, 290], thread="dia 3 H7 dowel (orig. output pattern, re-clocked +14deg)")])),
    # class B: RS10P -> original 25 N·m interface (same Ø57 frame)
    ("25NM", "RS10P"): dict(
        t=5.0,
        stator=dict(od=64.0, id=40.0, pats=[
            ring(12, 53.0, 4.5, "clr", 15, 30, thread="M4 low-head (DIN 7984) into RS10P flange - confirm vs RS10P drawing", cb=(7.5, 3.0)),
            ring(12, 52.0, 2.5, "tap", 0, 30, thread="M3x0.5 thru (orig. 25Nm housing pattern, re-clocked 15deg)")]),
        rotor=dict(od=37.0, id=8.0, pats=[
            ring(6, 27.0, 4.5, "clr", 0, 60, thread="M4 low-head into RS10P output", cb=(7.5, 3.0)),
            ring(6, 24.0, 2.5, "tap", 30, 60, thread="M3x0.5 thru (orig. output, re-clocked 25deg)")])),
    ("25NM", "RS06"): dict(
        t=5.0,
        stator=dict(od=92.0, id=40.0, pats=[
            ring(8, 82.0, 3.4, "clr", 22.5, 45, thread="M3 SHCS into RS06 housing", cb=(6.0, 3.2)),
            ring(12, 52.0, 2.5, "tap", 15, 30, thread="M3x0.5 thru (orig. 25Nm housing pattern)")]),
        rotor=dict(od=37.0, id=8.0, pats=[
            ring(6, 24.0, 4.5, "clr", 30, 60, thread="M4 low-head into RS06 output", cb=(7.5, 3.0)),
            ring(6, 30.0, 2.5, "tap", 0, 60, thread="M3x0.5 thru (orig. 24 PCD moved to 30 PCD - link redrill)")])),
    # class C: RS03 -> original 55 N·m interface
    ("55NM", "RS03"): dict(
        t=6.0,
        stator=dict(od=110.0, id=48.0, pats=[
            ring(8, 98.0, 4.5, "clr", 22.5, 45, thread="M4 SHCS into RS03 housing ears", cb=(7.5, 4.2)),
            ring(12, 53.0, 2.5, "tap", 15, 30, thread="M3x0.5 thru (orig. 55Nm housing pattern)")]),
        rotor=dict(od=46.0, id=10.0, pats=[
            ring(6, 30.0, 4.5, "clr", 0, 60, thread="M4 SHCS into RS03 output", cb=(7.5, 4.2)),
            ring(6, 40.0, 2.5, "tap", 30, 60, thread="M3x0.5 thru - NEW output circle (orig. 8x PCD24 cannot coexist with RS03 6x M4 PCD30): re-drill output link")])),
}

JOINT_NAMES = []  # filled from positions


def joint_name(cls, g):
    x, y, z = g
    side = "left" if y > 0 else "right"
    if cls == "10NM":
        if abs(y) < 80: return f"{side}_shoulder_pitch"
        if z > 200: return f"{side}_shoulder_roll"
        if z > 150: return f"{side}_shoulder_yaw"
        return f"{side}_elbow_pitch"
    if cls == "55NM":
        return f"{side}_hip_pitch" if z > -100 else f"{side}_knee_pitch"
    if abs(y) < 5: return "waist_yaw"
    if z > -100: return f"{side}_hip_roll"
    if z > -200: return f"{side}_hip_yaw"
    if z > -320: return f"{side}_ankle_pitch"
    return f"{side}_ankle_roll"


# ----------------------------------------------------------------- geometry helpers
def cyl(r, h, z0=0.0):
    return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(0, 0, z0), gp_Dir(0, 0, 1)), r, h).Shape()


def cut(a, b):
    op = BRepAlgoAPI_Cut(a, b); op.Build(); return op.Shape()


def moved(shape, trsf):
    return BRepBuilderAPI_Transform(shape, trsf, True).Shape()


def make_adapter(part, t):
    """Adapter in joint frame: link-side face at z=0, RobStride side at z=-t."""
    s = cyl(part["od"] / 2, t, -t)
    s = cut(s, cyl(part["id"] / 2, t + 2, -t - 1))
    for p in part["pats"]:
        for a in p["angles"]:
            x = p["pcd"] / 2 * math.cos(math.radians(a)); y = p["pcd"] / 2 * math.sin(math.radians(a))
            tr = gp_Trsf(); tr.SetTranslation(gp_Vec(x, y, 0))
            s = cut(s, moved(cyl(p["d"] / 2, t + 2, -t - 1), tr))
            if p.get("cb"):
                cbd, cbh = p["cb"]
                s = cut(s, moved(cyl(cbd / 2, cbh + 1, -cbh), tr))  # counterbore on link side (z=0 face)
    return s


def min_hole_gap(part):
    pts = []
    for p in part["pats"]:
        rr = (p["cb"][0] if p.get("cb") else p["d"]) / 2
        for a in p["angles"]:
            pts.append((p["pcd"] / 2 * math.cos(math.radians(a)), p["pcd"] / 2 * math.sin(math.radians(a)), rr))
    g = 1e9
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            d = math.hypot(pts[i][0] - pts[j][0], pts[i][1] - pts[j][1]) - pts[i][2] - pts[j][2]
            g = min(g, d)
    edge_in = min(p["pcd"] / 2 - (p["cb"][0] if p.get("cb") else p["d"]) / 2 - part["id"] / 2 for p in part["pats"])
    edge_out = min(part["od"] / 2 - p["pcd"] / 2 - (p["cb"][0] if p.get("cb") else p["d"]) / 2 for p in part["pats"])
    return round(g, 2), round(edge_in, 2), round(edge_out, 2)


def volume(s):
    g = GProp_GProps(); BRepGProp.VolumeProperties_s(s, g); return g.Mass()


def bbox(s):
    b = Bnd_Box(); BRepBndLib.Add_s(s, b, True); return b


def frame_trsf(cls):
    """Joint frame J (origin on original output face centre, +Z outward) -> prototype frame."""
    f = ORIG_FRAMES[cls]
    n = gp_Dir(*f["out"])
    xd = gp_Dir(1, 0, 0) if abs(f["out"][0]) < 0.9 else gp_Dir(0, 1, 0)
    t = gp_Trsf(); t.SetDisplacement(gp_Ax3(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1), gp_Dir(1, 0, 0)),
                                     gp_Ax3(gp_Pnt(*f["centre"]), n, xd))
    return t


def rs_to_joint(rsname, t):
    """RobStride local frame -> J: flip so output (-Z local) faces +Z_J, output face at z=-t."""
    rot = gp_Trsf(); rot.SetRotation(gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(1, 0, 0)), math.pi)
    tr = gp_Trsf(); tr.SetTranslation(gp_Vec(0, 0, RS[rsname]["z0"] - t))
    return tr.Multiplied(rot)


# ----------------------------------------------------------------- load
t0 = time.time()
Interface_Static.SetCVal_s("write.step.schema", "AP214IS")
doc = TDocStd_Document(TCollection_ExtendedString("XmlOcaf"))
rd = STEPCAFControl_Reader(); rd.SetNameMode(True); rd.SetColorMode(True)
assert rd.ReadFile(ORIG) == IFSelect_RetDone
rd.Transfer(doc)
st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
ct = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
print("loaded original", round(time.time() - t0), "s", flush=True)

rs_shapes = {}
for name in set(CHOICE.values()):
    r = STEPControl_Reader(); r.ReadFile(os.path.join(RSDIR, RS[name]["step"])); r.TransferRoots()
    rs_shapes[name] = r.OneShape()
print("loaded RobStride", list(rs_shapes), flush=True)


def name_of(lab):
    a = TDataStd_Name()
    return a.Get().ToExtString() if lab.FindAttribute(TDataStd_Name.GetID_s(), a) else "?"


def entry(lab):
    s = TCollection_AsciiString(); TDF_Tool.Entry_s(lab, s); return s.ToCString()


def cls_of(name):
    u = name.upper()
    if not u.startswith("JOINT_JOYIN_"): return None
    for c in ("10NM", "25NM", "55NM"):
        if c in u: return c


# walk: collect joint component labels (unique), joint global instances, structure solids
joint_comps = {}   # entry -> (label, cls)
instances = []     # (cls, global trsf of joint proto)
struct = []        # (name, path, global solid shape)
partcount = collections.Counter(); partinfo = {}


def walk(lab, loc, path, in_joint):
    if st.IsReference_s(lab):
        ref = TDF_Label(); st.GetReferredShape_s(lab, ref)
        loc = loc.Multiplied(st.GetLocation_s(lab)); proto = ref
    else:
        proto = lab
    pname = name_of(proto); c = cls_of(pname)
    if c and not in_joint:
        joint_comps.setdefault(entry(lab), (lab, c))
        instances.append((c, loc.Transformation(), "/".join(path)))
        return
    if st.IsAssembly_s(proto):
        kids = TDF_LabelSequence(); st.GetComponents_s(proto, kids, False)
        for i in range(1, kids.Length() + 1):
            walk(kids.Value(i), loc, path + [pname], in_joint)
    else:
        top = path[1] if len(path) > 1 else pname
        partcount[(top, pname)] += 1
        if pname not in partinfo:
            shp = st.GetShape_s(proto); b = bbox(shp)
            if not b.IsVoid():
                x0, y0, z0, x1, y1, z1 = b.Get()
                dims = sorted([x1 - x0, y1 - y0, z1 - z0], reverse=True)
            else:
                dims = [0, 0, 0]
            try: v = volume(shp) / 1000
            except Exception: v = 0
            partinfo[pname] = dict(dims=[round(d, 1) for d in dims], vol_cm3=round(v, 2), path="/".join(path[1:4]))
        g = st.GetShape_s(proto).Moved(loc)
        struct.append((pname, "/".join(path[1:]), g))


roots = TDF_LabelSequence(); st.GetFreeShapes(roots)
for i in range(1, roots.Length() + 1):
    walk(roots.Value(i), TopLoc_Location(), [], False)
print("joint instances", len(instances), "unique joint components", len(joint_comps), "leaf parts", len(struct), flush=True)

# ----------------------------------------------------------------- build adapters + replacement shapes (prototype frame)
built = {}  # cls -> dict(rs_label, stator_label, rotor_label, trsfs)
adapter_report = []
for cls, rsname in CHOICE.items():
    A = ADAPTERS[(cls, rsname)]; t = A["t"]
    J2P = frame_trsf(cls)
    stator = make_adapter(A["stator"], t); rotor = make_adapter(A["rotor"], t)
    tag = f"{cls}_{rsname}"
    for part, shp in (("stator", stator), ("rotor", rotor)):
        w = STEPControl_Writer(); w.Transfer(shp, STEPControl_AsIs)
        w.Write(os.path.join(ADIR, f"ADP-{tag}-{part}.step"))
        gap = min_hole_gap(A[part])
        adapter_report.append(dict(adapter=f"ADP-{tag}-{part}", cls=cls, robstride=rsname, t=t, od=A[part]["od"], id=A[part]["id"],
                                   volume_cm3=round(volume(shp) / 1000, 2),
                                   mass_g_6061=round(volume(shp) / 1000 * 2.70, 1),
                                   min_hole_gap=gap[0], min_ligament_in=gap[1], min_ligament_out=gap[2],
                                   patterns=A[part]["pats"]))
    lab_rs = st.AddShape(rs_shapes[rsname], False)
    TDataStd_Name.Set_s(lab_rs, TCollection_ExtendedString(f"COTS_{rsname}_ROBSTRIDE"))
    lab_st = st.AddShape(stator, False); TDataStd_Name.Set_s(lab_st, TCollection_ExtendedString(f"ADP-{tag}-STATOR"))
    lab_ro = st.AddShape(rotor, False); TDataStd_Name.Set_s(lab_ro, TCollection_ExtendedString(f"ADP-{tag}-ROTOR"))
    ct.SetColor(lab_rs, Quantity_Color(0.15, 0.15, 0.17, Quantity_TOC_RGB), XCAFDoc_ColorSurf)
    ct.SetColor(lab_st, Quantity_Color(0.20, 0.55, 0.90, Quantity_TOC_RGB), XCAFDoc_ColorSurf)
    ct.SetColor(lab_ro, Quantity_Color(0.95, 0.55, 0.10, Quantity_TOC_RGB), XCAFDoc_ColorSurf)
    built[cls] = dict(rs=lab_rs, st=lab_st, ro=lab_ro, P_rs=J2P.Multiplied(rs_to_joint(rsname, t)), P_ad=J2P, t=t, rsname=rsname)

# ----------------------------------------------------------------- interference check (global)
def envelope_J(cls, new=True):
    if not new:
        f = ORIG_FRAMES[cls]
        return cyl(f["body_d"] / 2, f["body_l"], -f["body_l"])
    b = built[cls]; A = ADAPTERS[(cls, b["rsname"])]; r = RS[b["rsname"]]
    rs_env = cyl(r["r"], r["L"], -b["t"] - r["L"])
    ad_env = cyl(max(A["stator"]["od"], A["rotor"]["od"]) / 2, b["t"], -b["t"])
    f = BRepAlgoAPI_Fuse(rs_env, ad_env); f.Build(); return f.Shape()


struct_solids = []
for pname, path, g in struct:
    if any(k in path.upper() for k in ("PCBA", "SOC_ASM", "MCU", "BOARD")):  # PCB parts: not structure
        continue
    ex = TopExp_Explorer(g, TopAbs_SOLID)
    while ex.More():
        so = ex.Current(); bb = bbox(so)
        if not bb.IsVoid():
            struct_solids.append((pname, path, so, bb))
        ex.Next()
print("structure solids", len(struct_solids), flush=True)

results = []
for cls, G, ipath in instances:
    Gt = G  # gp_Trsf prototype->global
    b = built[cls]
    row = dict(cls=cls, robstride=b["rsname"])
    gpos = gp_Pnt(*ORIG_FRAMES[cls]["centre"]).Transformed(Gt)
    row["joint"] = joint_name(cls, (gpos.X(), gpos.Y(), gpos.Z()))
    row["output_face_centre_global_mm"] = [round(gpos.X(), 1), round(gpos.Y(), 1), round(gpos.Z(), 1)]
    for key, newflag in (("orig", False), ("new", True)):
        env = moved(envelope_J(cls, newflag), Gt.Multiplied(b["P_ad"]))
        eb = bbox(env); hits = []
        for pname, path, so, sb in struct_solids:
            if eb.IsOut(sb): continue
            try:
                op = BRepAlgoAPI_Common(env, so); op.Build()
                v = volume(op.Shape()) / 1000 if op.IsDone() else 0
            except Exception:
                v = 0
            if v > 0.05:
                segs = path.split("/")
                pn = pname if pname.upper() not in ("SOLID", "COMPOUND", "SHELL") else segs[-1]
                hits.append((round(v, 2), pn, segs[0], "/".join(segs[-3:])))
        hits.sort(reverse=True)
        row[f"intrusion_{key}_cm3"] = round(sum(h[0] for h in hits), 2)
        row[f"hits_{key}"] = hits[:6]
    results.append(row)
    print(row["joint"], cls, row["robstride"], "orig", row["intrusion_orig_cm3"], "new", row["intrusion_new_cm3"], flush=True)

# ----------------------------------------------------------------- light layout STEP (actuators + adapters only, global)
from OCP.TopoDS import TopoDS_Compound
from OCP.BRep import BRep_Builder
bld = BRep_Builder(); comp = TopoDS_Compound(); bld.MakeCompound(comp)
for cls, G, ipath in instances:
    b = built[cls]
    bld.Add(comp, rs_shapes[b["rsname"]].Moved(TopLoc_Location(G.Multiplied(b["P_rs"]))))
    for k in ("st", "ro"):
        bld.Add(comp, st.GetShape_s(b[k]).Moved(TopLoc_Location(G.Multiplied(b["P_ad"]))))
lw = STEPControl_Writer(); lw.Transfer(comp, STEPControl_AsIs); lw.Write(os.path.join(OUT, f"eve_mini_cots_{VARIANT}_actuator_layout.stp"))

# ----------------------------------------------------------------- swap in XCAF and write STEP
for e, (lab, cls) in joint_comps.items():
    parent = lab.Father()
    L = st.GetLocation_s(lab).Transformation()
    st.RemoveComponent(lab)
    b = built[cls]
    st.AddComponent(parent, b["rs"], TopLoc_Location(L.Multiplied(b["P_rs"])))
    st.AddComponent(parent, b["st"], TopLoc_Location(L.Multiplied(b["P_ad"])))
    st.AddComponent(parent, b["ro"], TopLoc_Location(L.Multiplied(b["P_ad"])))
st.UpdateAssemblies()
outstep = os.path.join(OUT, f"eve_mini_cots_{VARIANT}.stp")
w = STEPCAFControl_Writer(); w.SetNameMode(True); w.SetColorMode(True)
w.Transfer(doc, STEPControl_AsIs); w.Write(outstep)
print("wrote", outstep, round(time.time() - t0), "s", flush=True)

# ----------------------------------------------------------------- reports
mass_old = sum(ORIG_MASS[c] for c, _, _ in instances)
mass_new = sum(RS[built[c]["rsname"]]["mass"] for c, _, _ in instances)
mass_ad = sum(next(a["mass_g_6061"] for a in adapter_report if a["cls"] == c and a["adapter"].endswith("stator")) +
              next(a["mass_g_6061"] for a in adapter_report if a["cls"] == c and a["adapter"].endswith("rotor"))
              for c, _, _ in instances) / 1000
summary = dict(variant=VARIANT, choice=CHOICE, joints=len(instances),
               actuator_mass_orig_kg=round(mass_old, 3), actuator_mass_new_kg=round(mass_new, 3),
               adapter_mass_kg=round(mass_ad, 3), delta_mass_kg=round(mass_new + mass_ad - mass_old, 3))
json.dump(dict(summary=summary, joints=results, adapters=adapter_report), open(os.path.join(RDIR, f"cots_{VARIANT}_report.json"), "w"), indent=1)
with open(os.path.join(RDIR, f"cots_{VARIANT}_interference.csv"), "w", newline="") as f:
    wr = csv.writer(f)
    wr.writerow(["joint", "class", "robstride", "output_face_centre_global_mm", "intrusion_orig_cm3", "intrusion_new_cm3", "top_collisions_new (cm3, part, subassembly)"])
    for r in sorted(results, key=lambda r: r["joint"]):
        wr.writerow([r["joint"], r["cls"], r["robstride"], r["output_face_centre_global_mm"], r["intrusion_orig_cm3"], r["intrusion_new_cm3"],
                     "; ".join(f"{h[0]} {h[1]} ({h[3]})" for h in r["hits_new"])])
with open(os.path.join(RDIR, "structure_parts.csv"), "w", newline="") as f:
    wr = csv.writer(f); wr.writerow(["subassembly", "part", "qty", "bbox_L", "bbox_W", "bbox_H", "volume_cm3", "path"])
    for (top, p), q in sorted(partcount.items()):
        i = partinfo.get(p, dict(dims=[0, 0, 0], vol_cm3=0, path=""))
        wr.writerow([top, p, q, *i["dims"], i["vol_cm3"], i["path"]])
print(json.dumps(summary, indent=1))
