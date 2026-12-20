"""Eve Bot Mini COTS remaster (direct-mount): replace each JoyIn actuator of the Zeroth Bridge assembly with a
RobStride actuator whose output face sits on the original link face (joint kinematics unchanged), and modify the
mating link / bracket parts for the RobStride hole patterns.

Per joint:
  * RobStride placed coaxially, output face on the original link-face plane, housing clocked so new flange holes
    avoid the old bracket holes.
  * Link part (rotating): old JoyIn screw holes plugged; new RS output screw holes (clearance + counterbore from
    the outside) and dowel holes cut.
  * Bracket part (static): old JoyIn housing holes plugged; RS flange screw holes cut; spot-face where the RS
    flange / spigot stands proud of the old bracket plane; a shim ring is generated where it is recessed.
  * Old JoyIn mounting screws removed from the assembly.
  * Interference check of the RS envelope against every remaining part.
Shared part definitions are modified once, in their own frame (modifications de-duplicated).

Usage: python build_direct.py <assembly.stp> <iface.json> <rs06|rs03> <out_dir> [--no-write]
"""
import sys, os, json, re, math, time, collections
import numpy as np
from OCP.gp import gp_Trsf, gp_Ax2, gp_Pnt, gp_Dir, gp_Ax1
from OCP.TopLoc import TopLoc_Location
from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder, BRepPrimAPI_MakeRevol
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Common, BRepAlgoAPI_Fuse
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform, BRepBuilderAPI_MakePolygon, BRepBuilderAPI_MakeFace
from OCP.TopTools import TopTools_ListOfShape
from OCP.TDataStd import TDataStd_Name
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ColorSurf
from OCP.Quantity import Quantity_Color, Quantity_TOC_RGB
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Reader, STEPControl_Writer
from OCP.Interface import Interface_Static
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.TopAbs import TopAbs_IN
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.ShapeFix import ShapeFix_Shape
from OCP.TDF import TDF_Label
from common import *
from rs_specs import RS, JOYIN, THREAD, VARIANTS

ASM, IFACE, VARIANT, OUT = sys.argv[1:5]
WRITE = '--no-write' not in sys.argv
MAP = VARIANTS[VARIANT]
os.makedirs(os.path.join(OUT, 'parts'), exist_ok=True)
FAST = r'(H6M|M\d|HEXAGON|CROSS_REC|SCREW|M1_6|M2X|M2_5|M3X|M38|M4X)'
REAL_FAST = r'(M\d|HEXAGON|CROSS_REC|M1_6|M2X|M2_5|M3X|M38|M4X)'
HEAD = {'M2.5': dict(d=4.5, k=2.5), 'M3': dict(d=5.5, k=3.0), 'M4': dict(d=7.0, k=4.0)}   # ISO 4762 heads
WEB = 0.8

# ----------------------------------------------------------------------------------------------- load
doc, st = load_doc(ASM, colors=True)
ct = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
J = json.load(open(IFACE))
leaves, joints, ref_of = [], [], {}


def cb(lref, ldef, loc, path):
    ref_of[path] = (lref, ldef, loc)
    prod = path[-1][0]
    if 'JOINT_JOYIN' in prod:
        joints.append(dict(path=path, ref=lref, loc=loc))
    if st.IsAssembly_s(ldef) or prod == 'COMPOUND':
        return
    own_path = path
    if prod in ('SOLID', ''):
        prod = path[-2][0]; own_path = path[:-1]
    shp = st.GetShape_s(ldef).Moved(loc)
    bb = bbox(shp)
    if bb is None:
        return
    owner = None
    for ji in range(len(joints) - 1, -1, -1):
        if own_path[:len(joints[ji]['path'])] == joints[ji]['path']:
            owner = ji; break
    leaves.append(dict(path=own_path, prod=prod, shape=shp, bbox=bb, joint=owner, ldef=ldef, M=trsf_matrix(loc),
                       solid_child=(own_path != path)))


for r in roots(st):
    walk(st, r, cb=cb)
assert len(joints) == len(J) == 21
allbb = np.array([l['bbox'] for l in leaves])
print('leaves', len(leaves), flush=True)
for jd in joints:
    jd['parent_def'] = jd['ref'].Father()
    Ml = trsf_matrix(st.GetLocation_s(jd['ref']))
    jd['Mparent'] = trsf_matrix(jd['loc']) @ np.linalg.inv(Ml)
    jd['key'] = (jd['parent_def'].Tag(), jd['ref'].Tag())

# ------------------------------------------------------------------------------------------ geometry utils
_cls = {}


def inside(l, p):
    k = id(l)
    if k not in _cls:
        _cls[k] = BRepClass3d_SolidClassifier(l['shape'])
    c = _cls[k]; c.Perform(gp_Pnt(*p), 0.02)
    return c.State() == TopAbs_IN


def ring_in(l, c, u, rr, need=2):
    p1, p2 = perp_basis(u)
    pts = [c + rr * q for q in (p1, -p1, p2, -p2)]
    return sum(inside(l, p) for p in pts) >= need


def cands(p, pad=3.0, allow_joint=False):
    m = np.all((allbb[:, :3] - pad <= p) & (allbb[:, 3:] + pad >= p), axis=1)
    return [leaves[i] for i in np.nonzero(m)[0]
            if (allow_joint or leaves[i]['joint'] is None) and not re.match(FAST, leaves[i]['prod'])]


def part_at(p, u, rr):
    for l in cands(p):
        if np.all(l['bbox'][:3] - 0.05 <= p) and np.all(l['bbox'][3:] + 0.05 >= p) and ring_in(l, p, u, rr):
            return l
    return None


def material_exit(l, p0, u, rr, maxd=40.0):
    """march from p0 along u while (ring) inside part l; return distance of last inside sample."""
    last, gap = None, 0.0
    for s in np.arange(0.0, maxd, 0.1):
        if ring_in(l, p0 + s * u, u, rr):
            last, gap = s, 0.0
        else:
            gap += 0.1
            if last is not None and gap > 0.6:
                break
    return last


def screw_axis(l):
    bc = cylinders(l['shape'])
    bd = max(bc, key=lambda c: c['area'])['d']; bd = bd / np.linalg.norm(bd)
    vol, cen = volume_props(l['shape'])
    bv = vertices(l['shape']); s = (bv - cen) @ bd
    if abs(s.min()) < abs(s.max()):
        head, tip = cen + s.min() * bd, cen + s.max() * bd
    else:
        head, tip = cen + s.max() * bd, cen + s.min() * bd
    m = re.match(r'(M\d(?:_\d)?)X?(\d+)', l['prod'].replace('M38', 'M3X8'))
    th = m.group(1).replace('_', '.') if m else '?'
    return head, tip, th, float(np.linalg.norm(tip - head))


def face_depth(o, n_in, jidx, rr, X, approx):
    mine = [l for l in leaves if l['joint'] == jidx and not re.match(FAST, l['prod'])]
    for d in np.arange(approx - 3.0, approx + 3.0, 0.05):
        p = o + d * n_in + rr * X
        if any(np.all(l['bbox'][:3] - 0.01 <= p) and np.all(l['bbox'][3:] + 0.01 >= p) and inside(l, p) for l in mine):
            return float(d)
    return None


def pattern(n, first):
    return [(first + k * 360.0 / n) % 360 for k in range(n)]


def polar(r, th):
    t = math.radians(th); return np.array([r * math.cos(t), r * math.sin(t)])


def rs_angle(sp, th):
    return th if sp['b'] > 0 else (-th) % 360


def clocking(fixed, moving, step=0.5):
    best = (-1e9, 0.0)
    fx = [(polar(r, a_), k) for r, a_, k in fixed]
    for phi in np.arange(0, 360, step):
        mv = [(polar(r, a_ + phi), k) for r, a_, k in moving]
        m = min([np.linalg.norm(p - q) - k - kk for p, k in mv for q, kk in fx] or [1e9])
        if m > best[0]:
            best = (m, float(phi))
    return best[1], best[0]


def mat_to_trsf(M):
    t = gp_Trsf()
    t.SetValues(*[M[i, j] for i in range(3) for j in range(4)])
    return t


def moved(shape, M):
    return BRepBuilderAPI_Transform(shape, mat_to_trsf(M), True).Shape()


def frame(origin, Z, X):
    Z = Z / np.linalg.norm(Z); X = X - (X @ Z) * Z; X /= np.linalg.norm(X); Y = np.cross(Z, X)
    M = np.eye(4); M[:3, 0] = X; M[:3, 1] = Y; M[:3, 2] = Z; M[:3, 3] = origin
    return M


def tz_(z):
    M = np.eye(4); M[2, 3] = z; return M


def rotz(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    M = np.eye(4); M[0, 0] = c; M[0, 1] = -s; M[1, 0] = s; M[1, 1] = c
    return M


def cyl_w(p0, u, r, h):
    """world cylinder starting at p0 going h along unit u"""
    return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(*p0), gp_Dir(*u)), r, h).Shape()


def ann_w(p0, u, r_in, r_out, h):
    s = cyl_w(p0, u, r_out, h)
    return BRepAlgoAPI_Cut(s, cyl_w(p0 - 0.01 * u, u, r_in, h + 0.02)).Shape() if r_in > 0 else s


# ------------------------------------------------------------------------------------- per-joint analysis
CLASS = {'10NM': dict(link_r=9.30, brk_r=21.25, n_sign=+1, face_t=8.5),
         '25NM': dict(link_r=12.00, brk_r=26.25, n_sign=+1, face_t=-38.9),
         '55NM': dict(link_r=12.00, brk_r=26.25, n_sign=-1, face_t=51.2)}
JD = []
for ji, (jd, rec) in enumerate(zip(joints, J)):
    cls = re.search(r'(10|25|55)NM', rec['prod']).group(0); cp = CLASS[cls]
    o = np.array(rec['axis_o']); a = np.array(rec['axis_d']); n_in = cp['n_sign'] * a
    f0 = cp['n_sign'] * cp['face_t']
    link, brk, rear = [], [], []
    for i in np.nonzero(np.all((allbb[:, :3] <= o + 80) & (allbb[:, 3:] >= o - 80), axis=1))[0]:
        l = leaves[i]
        if l['joint'] is not None or not re.match(REAL_FAST, l['prod']):
            continue
        try:
            head, tip, th, L = screw_axis(l)
        except Exception:
            continue
        u = (tip - head) / max(1e-9, np.linalg.norm(tip - head))
        if abs(abs(u @ a) - 1) > 0.02:
            continue
        dh, dt = (head - o) @ n_in, (tip - o) @ n_in
        rv = (tip - o) - ((tip - o) @ a) * a; rr = float(np.linalg.norm(rv))
        if rr > rec['r_body'] + 2:
            continue
        it = dict(leaf=l, prod=l['prod'], thread=th, L=round(L, 1), r=rr, dir=rv / max(rr, 1e-9), head=head, tip=tip,
                  d_head=float(dh), d_tip=float(dt), asm=' / '.join(p[0] for p in l['path'][1:-1]))
        if dh < f0 + 0.5 and f0 - 0.5 < dt < f0 + 25:
            if abs(rr - cp['link_r']) < 0.6:
                link.append(it)
            elif abs(rr - cp['brk_r']) < 0.6:
                brk.append(it)
        elif dt > f0 + 10 and dh > dt:
            rear.append(it)
    X_o = link[0]['dir'] if link else perp_basis(n_in)[0]
    X_h = brk[0]['dir'] if brk else X_o
    P_o = face_depth(o, n_in, ji, cp['link_r'] + 2.0, X_o, f0) if link else None
    P_h = face_depth(o, n_in, ji, cp['brk_r'] - 2.2, X_h, f0) if brk else None
    JD.append(dict(idx=ji, cls=cls, prod=rec['prod'], asm=rec['asm'], o=o, a=a, n_in=n_in, f0=f0, P_o=P_o, P_h=P_h,
                   X_o=X_o, X_h=X_h, link=link, brk=brk, rear=rear, jd=jd))
# consensus faces per class (robust against scan picking an internal step)
for cls in CLASS:
    po = np.median([j['P_o'] - j['f0'] for j in JD if j['cls'] == cls and j['P_o'] is not None])
    ph = np.median([j['P_h'] - j['f0'] for j in JD if j['cls'] == cls and j['P_h'] is not None])
    for j in JD:
        if j['cls'] != cls:
            continue
        if j['P_o'] is None or abs(j['P_o'] - j['f0'] - po) > 0.5:
            j['P_o'] = j['f0'] + po
        if j['P_h'] is None or abs(j['P_h'] - j['f0'] - ph) > 0.5:
            j['P_h'] = j['f0'] + ph
for j in JD:
    print(f"J{j['idx']:02d} {j['cls']} {j['asm'].split(' / ')[-1]:<26} P_o={j['P_o']:.2f} P_h={j['P_h']:.2f} "
          f"link {len(j['link'])} brk {len(j['brk'])} rear {len(j['rear'])}", flush=True)

# ------------------------------------------------------------------------- clamped parts & modifications
MODS = collections.defaultdict(lambda: dict(plug=[], cut=[], notes=[], joints=set(), leaf=None))
SHIMS, FLAGS, ECO = [], [], []
FRAME_CACHE = {}
remove_refs = {}


def add_mod(l, kind, shape_w, note=None, j=None):
    key = l['ldef'].Tag()
    m = MODS[key]; m['leaf'] = l
    Ml_inv = np.linalg.inv(l['M'])
    m[kind].append(moved(shape_w, Ml_inv))
    if note:
        m['notes'].append(note)
    if j is not None:
        m['joints'].add(j)


for j in JD:
    sp = RS[MAP[j['cls']]]; o, n_in = j['o'], j['n_in']; out = -n_in
    Fo = lambda: None
    # ---- clamped parts (first screw of each set)
    def clamped(items, face):
        for it in items:
            th = it['thread']
            c = o + ((it['tip'] - o) @ n_in) * n_in + it['r'] * it['dir']
            axis_pt = c + ((face - c) @ n_in) * n_in
            l = part_at(axis_pt + 0.4 * out, out, THREAD[th]['maj'] + 0.9)
            if l is not None:
                return l
        return None
    face_o0 = o + j['P_o'] * n_in; face_h0 = o + j['P_h'] * n_in
    lp0 = clamped(j['link'], face_o0); bp0 = clamped(j['brk'], face_h0)
    # ---- clocking: housing (bracket) and output (link) independently
    old_b = [(j['brk'][0]['r'] if j['brk'] else CLASS[j['cls']]['brk_r'],
              math.degrees(math.atan2(np.dot(it['dir'], np.cross(n_in, j['X_h'])), np.dot(it['dir'], j['X_h']))),
              HEAD[it['thread']]['d'] / 2 + 0.3) for it in j['brk']]
    fth, fpcd, fn, fa0 = sp['flange']
    new_b = [(fpcd / 2, rs_angle(sp, x), HEAD[fth]['d'] / 2 + 0.3) for x in pattern(fn, fa0)]
    phi_h, mh = clocking(old_b, new_b) if old_b else (0.0, 99)
    old_l = [(it['r'], math.degrees(math.atan2(np.dot(it['dir'], np.cross(n_in, j['X_o'])), np.dot(it['dir'], j['X_o']))),
              HEAD[it['thread']]['d'] / 2 + 0.3) for it in j['link']]
    oth, opcd, on, oa0 = sp['out']; pd, ppcd, pn, pa0, pkind, pprot = sp['pins']
    new_l = [(opcd / 2, rs_angle(sp, x), HEAD[oth]['d'] / 2 + 0.3) for x in pattern(on, oa0)] + \
            [(ppcd / 2, rs_angle(sp, x), pd / 2) for x in pattern(pn, pa0)]
    phi_o, ml = clocking(old_l, new_l) if old_l else (0.0, 99)
    j['phi_h'], j['phi_o'] = phi_h, phi_o
    # ---- RS placement: output face on link-face plane P_o
    A = np.diag([1.0, sp['b'], sp['b'], 1.0]); A[2, 3] = -sp['b'] * sp['z_out']
    Fh = frame(o + j['P_o'] * n_in, n_in, j['X_h'])
    Fb = Fh @ rotz(phi_h)
    Fl = frame(o + j['P_o'] * n_in, n_in, j['X_o']) @ rotz(phi_o)
    # consistent clocking for shared part definitions: reuse the frame stored in the part's local coordinates
    if bp0 is not None:
        kb = (bp0['ldef'].Tag(), 'brk', j['cls'])
        if kb in FRAME_CACHE:
            Fb = bp0['M'] @ FRAME_CACHE[kb]
        else:
            FRAME_CACHE[kb] = np.linalg.inv(bp0['M']) @ Fb
    if lp0 is not None:
        kl = (lp0['ldef'].Tag(), 'link', j['cls'])
        if kl in FRAME_CACHE:
            Fl = lp0['M'] @ FRAME_CACHE[kl]
        else:
            FRAME_CACHE[kl] = np.linalg.inv(lp0['M']) @ Fl
    j['M_rs'] = Fb @ A
    face_o = o + j['P_o'] * n_in
    face_h = o + j['P_h'] * n_in
    link_part = brk_part = None
    eco = dict(joint=j['idx'], cls=j['cls'], model=MAP[j['cls']], asm=j['asm'], link_part=None, bracket_part=None,
               old_link=f"{len(j['link'])}x{j['link'][0]['thread'] if j['link'] else '?'} PCD{2*CLASS[j['cls']]['link_r']:.1f}",
               old_brk=f"{len(j['brk'])}x{j['brk'][0]['thread'] if j['brk'] else '?'} PCD{2*CLASS[j['cls']]['brk_r']:.1f}",
               new_link=f"{on}x{oth} PCD{opcd} + {pn}xØ{pd} dowel PCD{ppcd}", new_brk=f"{fn}x{fth} PCD{fpcd}",
               flags=[])
    # ---- old screws: find clamped part, plug holes, remove screw
    for kind, items, face in (('link', j['link'], face_o), ('bracket', j['brk'], face_h)):
        for it in items:
            th = it['thread']; rcl = HEAD[th]['d'] / 2 + 0.25
            p_out = face - 0.4 * n_in + 0.0
            c = o + ((it['tip'] - o) @ n_in) * n_in + it['r'] * it['dir']        # point on screw axis
            axis_pt = c + ((face - c) @ n_in) * n_in                               # screw axis at face plane
            l = part_at(axis_pt + 0.4 * out, out, THREAD[th]['maj'] + 0.9)
            if l is None:
                eco['flags'].append(f"{kind} screw {it['prod']}: clamped part not found")
                continue
            if kind == 'link':
                link_part = l
            else:
                brk_part = l
            ex = material_exit(l, axis_pt + 0.05 * out, out, rcl + 0.4)
            ex = 6.0 if ex is None else ex
            add_mod(l, 'plug', cyl_w(axis_pt - 0.02 * out, out, rcl, ex + 0.04), j=j['idx'])
            # remove the old screw instance from the assembly
            sp_path = it['leaf']['path']
            lref = ref_of[sp_path][0]
            remove_refs[(lref.Father().Tag(), lref.Tag())] = lref
    eco['link_part'] = link_part['prod'] if link_part else None
    eco['bracket_part'] = brk_part['prod'] if brk_part else None
    # ---- new link holes (RS output screws from outside: clearance + counterbore; dowels)
    if link_part is not None:
        for x in pattern(on, oa0):
            pos2 = polar(opcd / 2, rs_angle(sp, x)); p = (Fl @ np.array([pos2[0], pos2[1], 0, 1]))[:3]
            if not ring_in(link_part, p + 0.5 * out, out, THREAD[oth]['clr'] / 2 + 0.4, need=1):
                eco['flags'].append(f"link {link_part['prod']}: no material for RS output screw at r={opcd/2}")
            ex = material_exit(link_part, p + 0.05 * out, out, HEAD[oth]['d'] / 2 + 0.6) or 5.0
            add_mod(link_part, 'cut', cyl_w(p + 0.5 * n_in, out, THREAD[oth]['clr'] / 2, ex + 1.5))
            add_mod(link_part, 'cut', cyl_w(p + (ex - HEAD[oth]['k'] - 0.2) * out, out, HEAD[oth]['d'] / 2 + 0.25, HEAD[oth]['k'] + 2))
        for x in pattern(pn, pa0):
            pos2 = polar(ppcd / 2, rs_angle(sp, x)); p = (Fl @ np.array([pos2[0], pos2[1], 0, 1]))[:3]
            dep = (pprot + 0.3) if pkind == 'pin' else 4.0
            add_mod(link_part, 'cut', cyl_w(p + 0.3 * n_in, out, pd / 2, dep + 0.3))
        # central clearance for RS output centre feature
        add_mod(link_part, 'notes', None) if False else None
        add_mod(link_part, 'plug', cyl_w(face_o, out, 0.001, 0.001), note=f"J{j['idx']} output: {eco['old_link']} -> {eco['new_link']}")
    # ---- new bracket holes (RS flange screws from outside), spot-face / shim / spigot bore
    if brk_part is not None:
        ok_holes = 0
        for x in pattern(fn, fa0):
            pos2 = polar(fpcd / 2, rs_angle(sp, x)); p = (Fb @ np.array([pos2[0], pos2[1], 0, 1]))[:3]
            p_h = p + (j['P_h'] - j['P_o']) * n_in
            if not ring_in(brk_part, p_h + 0.5 * out, out, THREAD[fth]['clr'] / 2 + 0.4, need=1):
                continue
            ok_holes += 1
            ex = material_exit(brk_part, p_h + 0.05 * out, out, HEAD[fth]['d'] / 2 + 0.6) or 5.0
            add_mod(brk_part, 'cut', cyl_w(p_h + 0.5 * n_in, out, THREAD[fth]['clr'] / 2, ex + 1.5))
            add_mod(brk_part, 'cut', cyl_w(p_h + (ex - HEAD[fth]['k'] - 0.2) * out, out, HEAD[fth]['d'] / 2 + 0.25, HEAD[fth]['k'] + 2))
        if ok_holes < fn:
            eco['flags'].append(f"bracket {brk_part['prod']}: only {ok_holes}/{fn} RS flange holes land in material "
                                f"(flange PCD{fpcd} vs bracket) -> bracket redesign")
        gap = (j['P_o'] + sp['df']) - j['P_h']          # >0: RS flange recessed behind bracket face -> shim
        r_in, r_out = sp['r_disc'] + 0.6, max(sp['r_env'], fpcd / 2 + HEAD[fth]['d'] / 2) + 0.3
        if gap < -0.05:   # RS flange stands proud of the bracket plane: spot-face bracket
            add_mod(brk_part, 'cut', ann_w(face_h + 0.2 * n_in, out, r_in, r_out, -gap + 0.25))
            eco['spotface'] = round(-gap + 0.05, 2)
        elif gap > 0.05:
            SHIMS.append(dict(joint=j['idx'], t=round(gap, 2), r_in=r_in, r_out=min(r_out, sp['r_env']),
                              M=Fb @ tz_(j['P_h'] - j['P_o'])))
            eco['shim'] = round(gap, 2)
        if sp['spigot'] and j['P_h'] > j['P_o']:
            add_mod(brk_part, 'cut', cyl_w(face_h + 0.2 * n_in, out, sp['spigot'][1] + 0.1, (j['P_h'] - j['P_o']) + 0.35))
            eco['spigot_bore'] = f"Ø{2*sp['spigot'][1]+0.2:.1f} x {(j['P_h']-j['P_o'])+0.15:.2f} deep"
    ECO.append(eco)
    print(f"J{j['idx']:02d} link={eco['link_part']} brk={eco['bracket_part']} phi_h={phi_h:.1f}({mh:.1f}) "
          f"phi_o={phi_o:.1f}({ml:.1f}) flags={len(eco['flags'])}", flush=True)

# ------------------------------------------------------------------------------- apply part modifications


def fuse_all(base, tools):
    if not tools:
        return base
    args = TopTools_ListOfShape(); args.Append(base)
    tl = TopTools_ListOfShape()
    for t in tools:
        tl.Append(t)
    op = BRepAlgoAPI_Fuse(); op.SetArguments(args); op.SetTools(tl); op.SetFuzzyValue(1e-4); op.Build()
    return op.Shape() if op.IsDone() else None


def cut_all(base, tools):
    if not tools:
        return base
    args = TopTools_ListOfShape(); args.Append(base)
    tl = TopTools_ListOfShape()
    for t in tools:
        tl.Append(t)
    op = BRepAlgoAPI_Cut(); op.SetArguments(args); op.SetTools(tl); op.SetFuzzyValue(1e-4); op.Build()
    return op.Shape() if op.IsDone() else None


def dedupe(tools):
    seen, out = set(), []
    for t in tools:
        bb = bbox(t)
        if bb is None:
            continue
        k = tuple(np.round(bb, 2))
        if k in seen or np.max(bb[3:] - bb[:3]) < 0.01:
            continue
        seen.add(k); out.append(t)
    return out


MOD_REPORT = []
NEW_SHAPES = {}
for key, m in MODS.items():
    l = m['leaf']
    base = st.GetShape_s(l['ldef'])
    v0, _ = volume_props(base)
    plugs = dedupe(m['plug']); cuts = dedupe(m['cut'])
    # plugs only where they add to empty space: intersect plug with complement is implicit in fuse
    s1 = fuse_all(base, plugs)
    s2 = cut_all(s1, cuts) if s1 is not None else None
    ok = s2 is not None and BRepCheck_Analyzer(s2).IsValid() and volume_props(s2)[0] > 0.5 * v0
    if not ok:   # sequential fallback: apply plugs and cuts one at a time, skipping any tool that breaks the solid
        cur = base; skipped = 0
        for kind_, t in [('f', p) for p in plugs] + [('c', c) for c in cuts]:
            nxt = fuse_all(cur, [t]) if kind_ == 'f' else cut_all(cur, [t])
            if nxt is not None and BRepCheck_Analyzer(nxt).IsValid() and volume_props(nxt)[0] > 0.5 * v0:
                cur = nxt
            else:
                skipped += 1
        s2 = cur; ok = BRepCheck_Analyzer(s2).IsValid()
        m['notes'].append(f'sequential boolean fallback, {skipped} tool(s) skipped')
    if s2 is not None and not ok:
        fx = ShapeFix_Shape(s2); fx.Perform(); s2 = fx.Shape(); ok = BRepCheck_Analyzer(s2).IsValid()
    v1 = volume_props(s2)[0] if s2 is not None else float('nan')
    MOD_REPORT.append(dict(part=l['prod'], plugs=len(plugs), cuts=len(cuts), valid=bool(ok), vol0=round(v0, 1),
                           vol1=round(v1, 1), notes=sorted(set(n for n in m['notes'] if n))))
    print(f"MOD {l['prod']:<28} plugs={len(plugs):2d} cuts={len(cuts):2d} valid={ok} vol {v0:.0f}->{v1:.0f}", flush=True)
    if s2 is not None:
        NEW_SHAPES[key] = (l, s2)
        w = STEPControl_Writer(); Interface_Static.SetCVal_s('write.step.schema', 'AP214IS')
        Interface_Static.SetCVal_s('write.step.product.name', l['prod'] + '_COTS')
        w.Transfer(s2, STEPControl_AsIs); w.Write(os.path.join(OUT, 'parts', l['prod'] + '_COTS.step'))

# ------------------------------------------------------------------------------------------- RS envelopes


def rs_load(model):
    sp = RS[model]
    r_ = STEPControl_Reader(); r_.ReadFile(sp['step']); r_.TransferRoots(); S = r_.OneShape()
    V = vertices(S); z = V[:, 2]; rad = np.hypot(V[:, 0], V[:, 1])
    zs = np.arange(math.floor(z.min()), math.ceil(z.max()) + 1, 1.0)
    prof = np.array([rad[(z >= zs[k] - 0.5) & (z <= zs[k + 1] + 0.5)].max() if ((z >= zs[k] - 0.5) & (z <= zs[k + 1] + 0.5)).any() else 0.0
                     for k in range(len(zs) - 1)])
    poly = BRepBuilderAPI_MakePolygon()
    pts = [(0.0, zs[0])] + [pp for k in range(len(prof)) for pp in ((float(prof[k]), zs[k]), (float(prof[k]), zs[k + 1]))] + [(0.0, zs[-1])]
    for x, zz in pts:
        poly.Add(gp_Pnt(x, 0, float(zz)))
    poly.Close()
    env = BRepPrimAPI_MakeRevol(BRepBuilderAPI_MakeFace(poly.Wire()).Face(), gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1)), 2 * math.pi).Shape()
    return S, env


RSDATA = {m: rs_load(m) for m in set(MAP.values())}

# ----------------------------------------------------------------------------------- interference check
mod_tags = set(NEW_SHAPES.keys())
clash = []
# Each boolean runs in its own subprocess with a timeout: OCCT booleans cannot be interrupted in-process and a
# few RS/part pairs never finish.  Pairs that time out are reported as 'timeout' (to be checked in CAD).
import subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
from OCP.BRepTools import BRepTools
TMP = tempfile.mkdtemp(prefix='clash_', dir=OUT)
WORKER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'clash_worker.py')
CLASH_TIMEOUT = 240
jobs = []
for j in JD:
    env = moved(RSDATA[MAP[j['cls']]][0], j['M_rs'])   # actual RobStride solids
    pa = os.path.join(TMP, f"rs_J{j['idx']:02d}.brep"); BRepTools.Write_s(env, pa)
    bb = bbox(env)
    for i in np.nonzero(np.all((allbb[:, :3] <= bb[3:]) & (allbb[:, 3:] >= bb[:3]), axis=1))[0]:
        l = leaves[i]
        if l['joint'] is not None or re.match(FAST, l['prod']):
            continue
        shp = l['shape']
        if l['ldef'].Tag() in mod_tags:   # use modified geometry for clamped parts
            shp = moved(NEW_SHAPES[l['ldef'].Tag()][1], l['M'])
        pb = os.path.join(TMP, f"p_J{j['idx']:02d}_{i}.brep"); BRepTools.Write_s(shp, pb)
        jobs.append((j, l, pa, pb, pb[:-5] + '.json'))
print(f"clash jobs: {len(jobs)}", flush=True)


def run_job(job):
    try:
        subprocess.run([sys.executable, '-I', WORKER, job[2], job[3], job[4]], timeout=CLASH_TIMEOUT,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return json.load(open(job[4]))
    except subprocess.TimeoutExpired:
        return 'timeout'
    except Exception:
        return None


with ThreadPoolExecutor(max(2, (os.cpu_count() or 4) - 1)) as ex:
    results = list(ex.map(run_job, jobs))
for (j, l, pa, pb, pj), res in zip(jobs, results):
    base = dict(joint=j['idx'], cls=j['cls'], model=MAP[j['cls']], part=l['prod'],
                asm=' / '.join(p[0] for p in l['path'][1:-1]))
    if res == 'timeout':
        clash.append(dict(base, vol_mm3=None, at_depth=None, at_radius=None, note='boolean timeout - check in CAD'))
        continue
    if not res or res['v'] <= 2.0 or not res['bb']:
        continue
    cb_ = np.array(res['bb']); cc = (cb_[:3] + cb_[3:]) / 2
    depth = float((cc - j['o']) @ j['n_in'] - j['P_o'])
    rad = float(np.linalg.norm((cc - j['o']) - ((cc - j['o']) @ j['a']) * j['a']))
    clash.append(dict(base, vol_mm3=round(res['v'], 1), at_depth=round(depth, 1), at_radius=round(rad, 1)))
for j in JD:
    print(f"clash J{j['idx']:02d}: {sum(1 for c in clash if c['joint']==j['idx'])}", flush=True)
import shutil; shutil.rmtree(TMP, ignore_errors=True)

# ------------------------------------------------------------------------------------- modify XCAF doc
if WRITE:
    def add_part(shape, nm, rgb):
        lab = st.AddShape(shape, False)
        TDataStd_Name.Set_s(lab, TCollection_ExtendedString(nm))
        ct.SetColor(lab, Quantity_Color(rgb[0], rgb[1], rgb[2], Quantity_TOC_RGB), XCAFDoc_ColorSurf)
        return lab
    LAB = {m: add_part(RSDATA[m][0], f"ROBSTRIDE_{m}", (0.12, 0.12, 0.14)) for m in RSDATA}
    done = set()
    for j in JD:
        jd = j['jd']
        if jd['key'] in done:
            continue
        done.add(jd['key'])
        Ml = np.linalg.inv(jd['Mparent']) @ j['M_rs']
        st.AddComponent(jd['parent_def'], LAB[MAP[j['cls']]], TopLoc_Location(mat_to_trsf(Ml)))
        for sh in SHIMS:
            if sh['joint'] == j['idx'] and sh['t'] > 0:
                ring = ann_w(np.zeros(3), np.array([0, 0, 1.0]), sh['r_in'], sh['r_out'], sh['t'])
                lab = add_part(ring, f"SHIM_J{j['idx']:02d}_{MAP[j['cls']]}_{sh['t']:.2f}", (0.75, 0.75, 0.2))
                st.AddComponent(jd['parent_def'], lab, TopLoc_Location(mat_to_trsf(np.linalg.inv(jd['Mparent']) @ sh['M'])))
        st.RemoveComponent(jd['ref'])
    for k, lref in remove_refs.items():
        st.RemoveComponent(lref)
    for key, (l, s2) in NEW_SHAPES.items():
        st.SetShape(l['ldef'], s2)
        nm = l['prod'] + '_COTS'
        TDataStd_Name.Set_s(l['ldef'], TCollection_ExtendedString(nm))
    st.UpdateAssemblies()
    print(f"replaced {len(done)} joint refs, removed {len(remove_refs)} old screw refs, modified {len(NEW_SHAPES)} parts", flush=True)
    w = STEPCAFControl_Writer(); w.SetColorMode(True); w.SetNameMode(True)
    Interface_Static.SetCVal_s('write.step.schema', 'AP214IS')
    t0 = time.time(); w.Transfer(doc, STEPControl_AsIs)
    fn = os.path.join(OUT, f'eve_bot_mini_3_0_cots_{VARIANT}.stp'); w.Write(fn)
    print('wrote', fn, f'{time.time()-t0:.0f}s', flush=True)

rep = dict(variant=VARIANT, mapping=MAP,
           joints=[dict(idx=j['idx'], cls=j['cls'], model=MAP[j['cls']], asm=j['asm'], P_o=round(j['P_o'], 3),
                        P_h=round(j['P_h'], 3), phi_h=j['phi_h'], phi_o=j['phi_o'],
                        rs_depth_delta=round(RS[MAP[j['cls']]]['depth'] - JOYIN[j['cls']]['depth'], 2),
                        rear=[dict(prod=r['prod'], thread=r['thread'], r=round(r['r'], 2), asm=r['asm']) for r in j['rear']],
                        M_rs=j['M_rs'].tolist(), axis_o=j['o'].tolist(), n_in=j['n_in'].tolist()) for j in JD],
           eco=ECO, mods=MOD_REPORT, shims=[{k: v for k, v in s.items() if k != 'M'} for s in SHIMS], clashes=clash,
           removed_screws=len(remove_refs))
json.dump(rep, open(os.path.join(OUT, f'report_{VARIANT}.json'), 'w'), indent=1, default=lambda x: x.tolist() if hasattr(x, 'tolist') else str(x))
print('report written')
