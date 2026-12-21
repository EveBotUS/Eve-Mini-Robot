import sys, json, math, collections
sys.argv_saved = sys.argv; sys.argv = ['x']
exec(open('holes.py').read().split('for p in sys.argv')[0])
sys.argv = sys.argv_saved
from OCP.GeomAbs import GeomAbs_Plane
def faces_info(path):
    s = load(path); cs = cyls(s)
    d = analyse(path); k = "XYZ".index(d["axis"]); perp=[i for i in range(3) if i!=k]
    big = [c for c in cs if c["r"] > 15 and abs(abs(dot(norm(c["d"]), tuple(1 if i==k else 0 for i in range(3)))) - 1) < 1e-3]
    big.sort(key=lambda c: -c["r"] * c["ang"]); o = big[0]["p"]
    holes = collections.defaultdict(list)
    for c in cs:
        if 0.7 <= c["r"] <= 3.5 and abs(abs(norm(c["d"])[k]) - 1) < 1e-3 and c["ang"] > 1.5:
            v = sub(c["p"], o); rr = math.hypot(v[perp[0]], v[perp[1]])
            if rr < 3 or 2*rr > d["od_est"]+20: continue
            # axial span of this cylinder
            z0 = c["p"][k]; dz = c["h"] * norm(c["d"])[k]
            holes[(round(2*c["r"],1), round(2*rr,0))].append((round(v[perp[0]],1), round(v[perp[1]],1), round(min(z0,z0+dz),1), round(max(z0,z0+dz),1)))
    lo, hi = d["bbox"][k], d["bbox"][k+3]
    print(f'## {d["file"]} axis={d["axis"]} centre=({o[perp[0]]:.2f},{o[perp[1]]:.2f}) span[{lo},{hi}] L={d["length"]} OD={d["od_est"]}')
    for (hd, pcd), L in sorted(holes.items(), key=lambda x: -len(set((a,b) for a,b,_,_ in x[1]))):
        pos = set((a,b) for a,b,_,_ in L)
        if len(pos) < 3: continue
        zmin = min(x[2] for x in L); zmax = max(x[3] for x in L)
        ang = sorted(round(math.degrees(math.atan2(b,a))%360) for a,b in pos)
        print(f'  d{hd:>4} PCD{pcd:>5} n={len(pos):>2} z[{zmin:7.1f},{zmax:7.1f}] angles={ang[:12]}')
for p in sys.argv[1:]: faces_info(p)
