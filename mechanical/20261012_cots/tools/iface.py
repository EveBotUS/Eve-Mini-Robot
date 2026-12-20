"""Extract the mechanical interface of every JoyIn joint in the full assembly.
For each joint: world axis, axial envelope, radial envelope, mounting bolt sets and the
external parts each bolt clamps / threads into.
Usage: python iface.py <assembly.stp> <out.json>
"""
import sys, json, re
import numpy as np
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.TopAbs import TopAbs_IN, TopAbs_ON
from OCP.gp import gp_Pnt
from common import *

doc, st = load_doc(sys.argv[1])

leaves = []        # dict(path, prod, inst, shape, bbox, joint)
joints = []        # dict(prod, inst, path, loc)


def cb(lref, ldef, loc, path):
    prod = path[-1][0]
    jidx = None
    for k, (p, _) in enumerate(path):
        if 'JOINT_JOYIN' in p:
            jidx = k
    if 'JOINT_JOYIN' in prod and (not joints or joints[-1]['path'] != path):
        joints.append(dict(prod=prod, inst=path[-1][1], path=path, M=trsf_matrix(loc)))
    if not st.IsAssembly_s(ldef):
        if prod in ('SOLID', 'COMPOUND', ''):
            if prod == 'COMPOUND':
                return  # cosmetic thread curves
            prod = path[-2][0]
            path = path[:-1]
        shp = st.GetShape_s(ldef).Moved(loc)
        bb = bbox(shp)
        if bb is None:
            return
        # joint ownership: the most recent joint whose path is a prefix
        owner = None
        if jidx is not None:
            jp = path[:jidx + 1]
            for ji in range(len(joints) - 1, -1, -1):
                if joints[ji]['path'] == jp:
                    owner = ji; break
        leaves.append(dict(path=path, prod=prod, inst=path[-1][1], shape=shp, bbox=bb, joint=owner))


for r in roots(st):
    walk(st, r, cb=cb)
print('leaves', len(leaves), 'joints', len(joints), flush=True)

allbb = np.array([l['bbox'] for l in leaves])


def parts_at(pt, exclude_joint=None, exclude_bolts=True):
    hits = []
    m = np.all((allbb[:, :3] - 0.05 <= pt) & (allbb[:, 3:] + 0.05 >= pt), axis=1)
    for i in np.nonzero(m)[0]:
        l = leaves[i]
        if exclude_bolts and re.match(r'(H6M|M\d|HEXAGON|CROSS_REC|SCREW)', l['prod']):
            continue
        c = BRepClass3d_SolidClassifier(l['shape'], gp_Pnt(*pt), 0.05)
        if c.State() in (TopAbs_IN, TopAbs_ON):
            hits.append(dict(prod=l['prod'], inst=l['inst'], own_joint=l['joint'],
                             asm=' / '.join(p[0] for p in l['path'][1:-1])))
    return hits


out = []
for ji, J in enumerate(joints):
    mine = [l for l in leaves if l['joint'] == ji]
    cyl = []
    for l in mine:
        if re.match(r'(H6M|M\d|HEXAGON|CROSS_REC|SCREW|0001_1)', l['prod']):
            continue
        cyl += cylinders(l['shape'])
    # dominant axis direction among radius 12..45 cylinders, weighted by area
    cand = [c for c in cyl if 12 <= c['r'] <= 45]
    best, bestw = None, -1
    for c in cand:
        w = sum(o['area'] for o in cand if abs(abs(np.dot(o['d'], c['d'])) - 1) < 1e-3)
        if w > bestw:
            best, bestw = c, w
    a = best['d'] / np.linalg.norm(best['d'])
    # axis location: area-weighted mean of the parallel cylinder axes projected to a plane
    par = [c for c in cand if abs(abs(np.dot(c['d'], a)) - 1) < 1e-3]
    o = best['p']
    P = []
    for c in par:
        v = c['p'] - o; P.append((c['p'] - np.dot(v, a) * a, c['area']))
    o = sum(p * w for p, w in P) / sum(w for _, w in P)
    spread = max(np.linalg.norm(p - o) for p, _ in P)
    # envelope
    V = np.vstack([vertices(l['shape']) for l in mine])
    Vb = np.vstack([vertices(l['shape']) for l in mine if not re.match(r'(H6M|M\d|HEXAGON|CROSS_REC|SCREW|0001_1|JM\d\d|BOARD|P3\d|XT30|FREE)', l['prod'])])
    tb = (Vb - o) @ a
    t = (V - o) @ a
    rad = np.linalg.norm((V - o) - np.outer(t, a), axis=1)
    # main body radius from largest cylinder radius
    rmax_cyl = max(c['r'] for c in par)
    bolts = []
    for l in mine:
        if not l['prod'].startswith('H6M'):
            continue
        bc = cylinders(l['shape'])
        bd = max(bc, key=lambda c: c['area'])['d']; bd = bd / np.linalg.norm(bd)
        vol, cen = volume_props(l['shape'])
        bv = vertices(l['shape'])
        s = (bv - cen) @ bd
        s0, s1 = s.min(), s.max()
        # head end is the end closer to the centroid
        if abs(s0) < abs(s1):
            head, tip = cen + s0 * bd, cen + s1 * bd; u = bd
        else:
            head, tip = cen + s1 * bd, cen + s0 * bd; u = -bd
        m = re.match(r'H6M(\d)X(\d+)', l['prod'])
        dn, ln = int(m.group(1)), int(m.group(2)) / 100 if len(m.group(2)) > 2 else int(m.group(2))
        # point inside threaded member (1 mm before tip) and clamped member (just under head)
        p_thread = tip - 1.0 * u
        p_clamp = head + (dn + 0.6) * u
        rel = lambda p: (float((p - o) @ a), float(np.linalg.norm((p - o) - ((p - o) @ a) * a)))
        bolts.append(dict(prod=l['prod'], size=f"M{dn}", axis_par=float(abs(bd @ a)),
                          head=head.tolist(), tip=tip.tolist(), dir=u.tolist(),
                          head_t_r=rel(head), tip_t_r=rel(tip),
                          thread_into=parts_at(p_thread), clamps=parts_at(p_clamp)))
    rec = dict(idx=ji, prod=J['prod'], inst=J['inst'], asm=' / '.join(p[0] for p in J['path'][1:-1]),
               M=J['M'].tolist(), axis_o=o.tolist(), axis_d=a.tolist(), axis_spread=float(spread),
               t_range=[float(t.min()), float(t.max())], t_body=[float(tb.min()), float(tb.max())], r_max_vertices=float(rad.max()), r_body=float(rmax_cyl),
               bolts=bolts)
    out.append(rec)
    print(ji, J['prod'], J['inst'], '| asm', rec['asm'], flush=True)
    print('   axis o', np.round(o, 2), 'd', np.round(a, 3), 'spread', round(spread, 3),
          't', np.round([t.min(), t.max()], 2), 'tbody', np.round([tb.min(), tb.max()], 2), 'Rbody', round(rmax_cyl, 2), 'Rvert', round(rad.max(), 2))
    for b in bolts:
        ti = sorted({h['prod'] for h in b['thread_into']}); cl = sorted({h['prod'] for h in b['clamps']})
        print(f"   {b['prod']:<22} par={b['axis_par']:.2f} head(t,r)=({b['head_t_r'][0]:7.2f},{b['head_t_r'][1]:6.2f}) "
              f"tip(t,r)=({b['tip_t_r'][0]:7.2f},{b['tip_t_r'][1]:6.2f}) thread->{ti} clamp->{cl}")

json.dump(out, open(sys.argv[2], 'w'), indent=1)
print('wrote', sys.argv[2])
