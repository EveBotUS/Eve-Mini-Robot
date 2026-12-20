"""Shared helpers: load XCAF doc, enumerate leaf parts with world shapes, geometry utils."""
import math, time
import numpy as np
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.TDF import TDF_LabelSequence, TDF_Label
from OCP.TDataStd import TDataStd_Name
from OCP.TopLoc import TopLoc_Location
from OCP.IFSelect import IFSelect_RetDone
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE, TopAbs_VERTEX, TopAbs_SOLID
from OCP.TopoDS import TopoDS
from OCP.BRep import BRep_Tool
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.GeomAbs import GeomAbs_Cylinder
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp


def load_doc(path, colors=False):
    t0 = time.time()
    doc = TDocStd_Document(TCollection_ExtendedString("doc"))
    r = STEPCAFControl_Reader()
    r.SetNameMode(True); r.SetColorMode(colors); r.SetLayerMode(False)
    assert r.ReadFile(path) == IFSelect_RetDone
    r.Transfer(doc)
    print(f"loaded {path} in {time.time()-t0:.0f}s", flush=True)
    return doc, XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())


def name(lab):
    a = TDataStd_Name()
    if lab.FindAttribute(TDataStd_Name.GetID_s(), a):
        return a.Get().ToExtString()
    return ""


def walk(st, lab, loc=None, path=(), cb=None):
    """Depth-first over instances. cb(lab_ref, lab_def, loc, path) -> return False to stop descent."""
    if loc is None:
        loc = TopLoc_Location()
    if st.IsReference_s(lab):
        ref = TDF_Label(); st.GetReferredShape_s(lab, ref)
        loc = loc.Multiplied(st.GetLocation_s(lab))
        ldef = ref
    else:
        ldef = lab
    p = path + ((name(ldef), name(lab)),)
    go = cb(lab, ldef, loc, p)
    if go is False:
        return
    if st.IsAssembly_s(ldef):
        seq = TDF_LabelSequence(); st.GetComponents_s(ldef, seq, False)
        for i in range(1, seq.Length() + 1):
            walk(st, seq.Value(i), loc, p, cb)


def roots(st):
    seq = TDF_LabelSequence(); st.GetFreeShapes(seq)
    return [seq.Value(i) for i in range(1, seq.Length() + 1)]


def bbox(shape):
    b = Bnd_Box(); BRepBndLib.Add_s(shape, b, False)
    return None if b.IsVoid() else np.array(b.Get())


def vertices(shape):
    pts = []
    e = TopExp_Explorer(shape, TopAbs_VERTEX)
    while e.More():
        p = BRep_Tool.Pnt_s(TopoDS.Vertex_s(e.Current())); pts.append((p.X(), p.Y(), p.Z())); e.Next()
    return np.array(pts) if pts else np.zeros((0, 3))


def cylinders(shape):
    out = []
    e = TopExp_Explorer(shape, TopAbs_FACE)
    while e.More():
        f = TopoDS.Face_s(e.Current())
        s = BRepAdaptor_Surface(f)
        if s.GetType() == GeomAbs_Cylinder:
            c = s.Cylinder(); ax = c.Axis()
            g = GProp_GProps(); BRepGProp.SurfaceProperties_s(f, g)
            out.append(dict(r=c.Radius(), d=np.array([ax.Direction().X(), ax.Direction().Y(), ax.Direction().Z()]),
                            p=np.array([ax.Location().X(), ax.Location().Y(), ax.Location().Z()]), area=g.Mass()))
        e.Next()
    return out


def volume_props(shape):
    g = GProp_GProps(); BRepGProp.VolumeProperties_s(shape, g)
    c = g.CentreOfMass()
    return g.Mass(), np.array([c.X(), c.Y(), c.Z()])


def trsf_matrix(loc):
    t = loc.Transformation()
    M = np.eye(4)
    for i in range(3):
        for j in range(4):
            M[i, j] = t.Value(i + 1, j + 1)
    return M


def perp_basis(a):
    a = a / np.linalg.norm(a)
    h = np.array([1.0, 0, 0]) if abs(a[0]) < 0.9 else np.array([0, 1.0, 0])
    u = np.cross(a, h); u /= np.linalg.norm(u)
    v = np.cross(a, u)
    return u, v
