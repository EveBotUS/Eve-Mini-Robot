"""Second-pass interface analysis.
 * For each joint bolt: scan along its axis at thread radius to find which parts it passes through
   (actuator flange vs external bracket/link) and the exact mating plane (joint-local t).
 * Radial envelope profile r_max(t) of each JoyIn class (body only).
 * External fasteners (outside joints) that end inside / against a joint body (e.g. 10 N·m housing screws).
Usage: python iface2.py <assembly.stp> <iface.json> <out.json>
"""
import sys, json, re
import numpy as np
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.TopAbs import TopAbs_IN, TopAbs_ON
from OCP.gp import gp_Pnt
from common import *

FAST = r'(H6M|M\d|HEXAGON|CROSS_REC|SCREW|M1_6|M2X|M2_5|M3X|M38|M4X)'
doc, st = load_doc(sys.argv[1])
J = json.load(open(sys.argv[2]))
leaves, joints = [], []


def cb(lref, ldef, loc, path):
    prod = path[-1][0]
    if 'JOINT_JOYIN' in prod:
        joints.append(path)
    if st.IsAssembly_s(ldef):
        return
    if prod == 'COMPOUND':
        return
    if prod in ('SOLID', ''):
        prod = path[-2][0]; path = path[:-1]
    shp = st.GetShape_s(ldef).Moved(loc)
    bb = bbox(shp)
    if bb is None:
        return
    owner = None
    for ji in range(len(joints) - 1, -1, -1):
        if path[:len(joints[ji])] == joints[ji]:
            owner = ji; break
    leaves.append(dict(path=path, prod=prod, shape=shp, bbox=bb, joint=owner))


for r in roots(st):
    walk(st, r, cb=cb)
assert len(joints) == len(J)
allbb = np.array([l['bbox'] for l in leaves])
print('leaves', len(leaves), flush=True)


_cls = {}
def inside(l, pts):
    k = id(l)
    if k not in _cls:
        _cls[k] = BRepClass3d_SolidClassifier(l['shape'])
    c = _cls[k]
    out = []
    for p in pts:
        c.Perform(gp_Pnt(*p), 0.02)
        out.append(c.State() == TopAbs_IN)
    return out


def scan_bolt(ji, b, o, a):
    head, tip, u = np.array(b['head']), np.array(b['tip']), np.array(b['dir'])
    dn = int(b['size'][1])
    p1, p2 = perp_basis(u)
    ring = [p1, -p1, p2, -p2]
    rr = dn / 2 + 0.45
    s_vals = np.arange(-1.0, np.linalg.norm(tip - head) + 3.0, 0.2)
    lo = np.minimum(head, tip + 3 * u) - rr - 1; hi = np.maximum(head, tip + 3 * u) + rr + 1
    cand = np.nonzero(np.all((allbb[:, :3] <= hi) & (allbb[:, 3:] >= lo), axis=1))[0]
    spans = []
    for i in cand:
        l = leaves[i]
        if re.match(FAST, l['prod']):
            continue
        hit = []
        for s in s_vals:
            c = head + s * u
            pts = [c + rr * q for q in ring]
            if sum(inside(l, pts)) >= 2:
                hit.append(s)
        if hit:
            pts0 = head + hit[0] * u; pts1 = head + hit[-1] * u
            spans.append(dict(prod=l['prod'], joint_owned=(l['joint'] == ji),
                              asm=' / '.join(p[0] for p in l['path'][1:-1]),
                              t0=float((pts0 - o) @ a), t1=float((pts1 - o) @ a)))
    return spans


res = []
for ji, rec in enumerate(J):
    o, a = np.array(rec['axis_o']), np.array(rec['axis_d'])
    out = dict(idx=ji, prod=rec['prod'], asm=rec['asm'], bolts=[])
    seen = set()
    for b in rec['bolts']:
        key = (b['prod'], round(b['head_t_r'][1], 1))
        if key in seen:
            continue
        seen.add(key)
        sp = scan_bolt(ji, b, o, a)
        out['bolts'].append(dict(prod=b['prod'], size=b['size'], r=b['head_t_r'][1], head_t=b['head_t_r'][0],
                                 tip_t=b['tip_t_r'][0], spans=sp))
    # radial profile of joint body
    mine = [l for l in leaves if l['joint'] == ji and not re.match(FAST + r'|0001_1|JM\d\d|BOARD|P3\d|XT30|FREE', l['prod'])]
    V = np.vstack([vertices(l['shape']) for l in mine])
    t = (V - o) @ a; r = np.linalg.norm((V - o) - np.outer(t, a), axis=1)
    edges = np.arange(np.floor(t.min()), np.ceil(t.max()) + 1, 2.0)
    prof = []
    for k in range(len(edges) - 1):
        m = (t >= edges[k]) & (t < edges[k + 1])
        prof.append([float(edges[k]), float(r[m].max()) if m.any() else None])
    out['profile'] = prof
    # external fasteners touching the joint body
    jb = np.min([l['bbox'][:3] for l in mine], axis=0) - 2, np.max([l['bbox'][3:] for l in mine], axis=0) + 2
    ext = []
    for i in np.nonzero(np.all((allbb[:, :3] <= jb[1]) & (allbb[:, 3:] >= jb[0]), axis=1))[0]:
        l = leaves[i]
        if l['joint'] is not None or not re.match(FAST, l['prod']):
            continue
        bc = cylinders(l['shape'])
        if not bc:
            continue
        bd = max(bc, key=lambda c: c['area'])['d']; bd /= np.linalg.norm(bd)
        vol, cen = volume_props(l['shape'])
        bv = vertices(l['shape']); s = (bv - cen) @ bd
        if abs(s.min()) < abs(s.max()):
            head, tip = cen + s.min() * bd, cen + s.max() * bd
        else:
            head, tip = cen + s.max() * bd, cen + s.min() * bd
        rel = lambda p: (float((p - o) @ a), float(np.linalg.norm((p - o) - ((p - o) @ a) * a)))
        th, rh = rel(head); tt, rt = rel(tip)
        # keep those whose tip is within the joint body radius envelope
        if rt <= rec['r_body'] + 1.5 and rec['t_body'][0] - 1.5 <= tt <= rec['t_body'][1] + 1.5:
            ext.append(dict(prod=l['prod'], asm=' / '.join(p[0] for p in l['path'][1:-1]),
                            par=float(abs(bd @ a)), head_t=th, head_r=rh, tip_t=tt, tip_r=rt))
    out['external_fasteners'] = ext
    res.append(out)
    print(f"== {ji} {rec['prod']} | {rec['asm']}", flush=True)
    for b in out['bolts'][:: max(1, len(out['bolts']) // 4)]:
        print(f"   {b['prod']} r={b['r']:.2f}  " + '; '.join(
            f"{s['prod']}{'(J)' if s['joint_owned'] else ''}[{s['t0']:.2f},{s['t1']:.2f}]" for s in b['spans']))
    for e in ext:
        print(f"   EXT {e['prod']:<20} par={e['par']:.2f} head(t,r)=({e['head_t']:.2f},{e['head_r']:.2f}) tip=({e['tip_t']:.2f},{e['tip_r']:.2f}) in {e['asm']}")

json.dump(res, open(sys.argv[3], 'w'), indent=1)
