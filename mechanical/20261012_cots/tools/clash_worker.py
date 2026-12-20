"""Compute the common volume of two BRep files. usage: clash_worker.py <a.brep> <b.brep> <out.json>"""
import sys, json
from OCP.BRepTools import BRepTools
from OCP.BRep import BRep_Builder
from OCP.TopoDS import TopoDS_Shape
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib


def rd(p):
    s = TopoDS_Shape(); BRepTools.Read_s(s, p, BRep_Builder()); return s


a, b = rd(sys.argv[1]), rd(sys.argv[2])
com = BRepAlgoAPI_Common(a, b); com.Build()
res = dict(v=0.0, bb=None)
if com.IsDone():
    g = GProp_GProps(); BRepGProp.VolumeProperties_s(com.Shape(), g); res['v'] = abs(g.Mass())
    if res['v'] > 0:
        bx = Bnd_Box(); BRepBndLib.Add_s(com.Shape(), bx)
        if not bx.IsVoid():
            res['bb'] = list(bx.Get())
json.dump(res, open(sys.argv[3], 'w'))
