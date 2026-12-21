"""Load the Eve Mini STEP with XCAF, walk the assembly tree, and dump
- every component instance: path, name, global bbox
- prototypes of joint actuators exported as BREP for later analysis
Usage: python scan_step.py <step> <outdir>
"""
import sys, json, os, time
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.TDF import TDF_LabelSequence, TDF_Label
from OCP.TDataStd import TDataStd_Name
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.TopLoc import TopLoc_Location
from OCP.BRepTools import BRepTools
from OCP.IFSelect import IFSelect_RetDone

step, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
t = time.time()
doc = TDocStd_Document(TCollection_ExtendedString("XmlOcaf"))
r = STEPCAFControl_Reader()
r.SetNameMode(True)
r.SetColorMode(False)
r.SetLayerMode(False)
st = r.ReadFile(step)
assert st == IFSelect_RetDone, st
r.Transfer(doc)
print("loaded", time.time() - t, flush=True)
st_tool = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())


def name_of(lab):
    a = TDataStd_Name()
    if lab.FindAttribute(TDataStd_Name.GetID_s(), a):
        return a.Get().ToExtString()
    return "?"


def bbox(shape):
    b = Bnd_Box()
    BRepBndLib.Add_s(shape, b, True)
    if b.IsVoid():
        return None
    return [round(v, 3) for v in b.Get()]


rows = []
exported = set()
KEYS = ("JOINT_", "BATTERY", "H900A1", "PCBA_ASM", "SOC_ASM", "MCU", "FOOT", "HEAD_ASM",
        "000_", "FRAME_ASM", "BODY_ASM", "GEMINI", "CANHUB")


def walk(lab, loc, path, depth):
    ref = TDF_Label()
    if st_tool.IsReference_s(lab):
        st_tool.GetReferredShape_s(lab, ref)
        inst_loc = st_tool.GetLocation_s(lab)
        loc = loc.Multiplied(inst_loc)
        proto = ref
    else:
        proto = lab
    pname = name_of(proto)
    iname = name_of(lab)
    p = path + [pname]
    shp = st_tool.GetShape_s(proto)
    g = shp.Moved(loc)
    is_asm = st_tool.IsAssembly_s(proto)
    row = {"depth": depth, "name": pname, "inst": iname, "path": "/".join(p), "asm": bool(is_asm)}
    if depth <= 6 or any(k in pname.upper() for k in KEYS):
        row["bbox"] = bbox(g)
        tr = loc.Transformation()
        row["origin"] = [round(tr.TranslationPart().Coord(i), 3) for i in (1, 2, 3)]
        rows.append(row)
    up = pname.upper()
    if up.startswith("JOINT_") and pname not in exported:
        exported.add(pname)
        BRepTools.Write_s(shp, os.path.join(out, pname + ".brep"))
        row["proto_bbox"] = bbox(shp)
    if is_asm and depth < 12:
        kids = TDF_LabelSequence()
        st_tool.GetComponents_s(proto, kids, False)
        for i in range(1, kids.Length() + 1):
            walk(kids.Value(i), loc, p, depth + 1)


roots = TDF_LabelSequence()
st_tool.GetFreeShapes(roots)
for i in range(1, roots.Length() + 1):
    walk(roots.Value(i), TopLoc_Location(), [], 0)
json.dump(rows, open(os.path.join(out, "tree.json"), "w"), indent=1)
print("done", len(rows), time.time() - t)
