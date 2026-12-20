"""Load a STEP assembly via XCAF, dump the instance tree with world transforms and bboxes.
Usage: python tree.py <step> <out.json>
"""
import sys, json, time
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.TDF import TDF_Label
from OCP.TDF import TDF_LabelSequence
from OCP.TDataStd import TDataStd_Name
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.TopLoc import TopLoc_Location
from OCP.gp import gp_Trsf
from OCP.IFSelect import IFSelect_RetDone

t0 = time.time()
doc = TDocStd_Document(TCollection_ExtendedString("doc"))
r = STEPCAFControl_Reader()
r.SetNameMode(True); r.SetColorMode(False); r.SetLayerMode(False)
assert r.ReadFile(sys.argv[1]) == IFSelect_RetDone
print("read", time.time() - t0, flush=True)
r.Transfer(doc)
print("transfer", time.time() - t0, flush=True)
st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())

def name(lab):
    a = TDataStd_Name()
    if lab.FindAttribute(TDataStd_Name.GetID_s(), a):
        return a.Get().ToExtString()
    return ""

def trsf_list(t: gp_Trsf):
    return [[t.Value(i, j) for j in range(1, 5)] for i in range(1, 4)]

out = []
def walk(lab, loc: TopLoc_Location, path, depth):
    ref = TDF_Label()
    if st.IsReference_s(lab):
        st.GetReferredShape_s(lab, ref)
        loc = loc.Multiplied(st.GetLocation_s(lab))
        inst = name(lab)
        lab2 = ref
    else:
        inst = ""
        lab2 = lab
    pname = name(lab2)
    shp = st.GetShape_s(lab2).Moved(loc)
    b = Bnd_Box()
    try:
        BRepBndLib.Add_s(shp, b, False)
        bb = list(b.Get()) if not b.IsVoid() else None
    except Exception:
        bb = None
    node = dict(path=path + [pname], inst=inst, product=pname, depth=depth,
                asm=bool(st.IsAssembly_s(lab2)), trsf=trsf_list(loc.Transformation()), bbox=bb)
    out.append(node)
    if st.IsAssembly_s(lab2):
        seq = TDF_LabelSequence()
        st.GetComponents_s(lab2, seq, False)
        for i in range(1, seq.Length() + 1):
            walk(seq.Value(i), loc, path + [pname], depth + 1)

roots = TDF_LabelSequence()
st.GetFreeShapes(roots)
for i in range(1, roots.Length() + 1):
    walk(roots.Value(i), TopLoc_Location(), [], 0)
json.dump(out, open(sys.argv[2], "w"), indent=0)
print("done nodes", len(out), time.time() - t0)
