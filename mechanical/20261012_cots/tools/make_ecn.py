"""Build the ECN markdown + CSVs from report_rs06.json / report_rs03.json.
usage: make_ecn.py <out_dir> <report_rs06.json> [<report_rs03.json>]
"""
import sys, os, json, csv, collections
sys.path.insert(0, os.path.dirname(__file__))
from rs_specs import RS, JOYIN

OUT = sys.argv[1]
REPS = [json.load(open(p)) for p in sys.argv[2:]]
os.makedirs(OUT, exist_ok=True)
CNT = {'10NM': 8, '25NM': 9, '55NM': 4}
JNAME = {0: 'L hip pitch', 1: 'R hip pitch', 2: 'waist yaw', 3: 'L hip roll', 4: 'L hip yaw', 5: 'L knee',
         6: 'L ankle A', 7: 'L ankle B', 8: 'R hip roll', 9: 'R hip yaw', 10: 'R knee', 11: 'R ankle A',
         12: 'R ankle B', 13: 'L shoulder pitch', 14: 'L shoulder roll', 15: 'L upper-arm yaw', 16: 'L elbow',
         17: 'R shoulder pitch', 18: 'R shoulder roll', 19: 'R upper-arm yaw', 20: 'R elbow'}


def csv_write(fn, rows):
    if not rows:
        return
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(os.path.join(OUT, fn), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, keys); w.writeheader(); [w.writerow(r) for r in rows]


L = []
P = L.append
P("# ECN-EBM-001 — Eve Bot Mini: JoyIn → RobStride COTS actuator conversion\n")
P("| | |\n|---|---|\n| Product | Eve Bot Mini (derived from Zeroth OpenBridge Mini, snapshot 2026-10-12) |\n"
  "| Baseline | `assembly/eve_bot_mini_3_0.stp`, `mechanical/20261012/*` (Creo) |\n"
  "| Date | 2026-12-19 |\n| Status | DRAFT — geometry generated at STEP level; needs Creo implementation and design review |\n")

P("## 1. Change summary\n")
P("All 21 JoyIn joint modules are replaced with RobStride CAN actuators. Each RobStride **output face sits on the original link "
  "face**, so the joint axes, link geometry and kinematics stay the same. The parts each actuator bolts to are re-drilled for the "
  "RobStride hole patterns. Old holes are plugged, the old screws are removed, and flange-plane differences are taken up by a spot-face or a shim. "
  "Two variants are released:\n")
P("| Variant | 10 N·m class (×8, arms) | 25 N·m class (×9, waist/hip roll/hip yaw/ankles) | 55 N·m class (×4, hip pitch/knee) | Assembly file |\n|---|---|---|---|---|")
P("| A (baseline) | RS05 | RS00 | RS06 | `eve_bot_mini_3_0_cots_rs06.stp` |")
P("| B (alternative) | RS05 | RS00 | RS03 | `eve_bot_mini_3_0_cots_rs03.stp` |\n")

P("## 2. Actuator comparison (RobStride spec sheet 2026-12-08)\n")
P("| Class | Original | Peak N·m | No-load rpm | Body Ø × depth | COTS | Peak N·m | Rated N·m | No-load rpm | Envelope Ø × depth | Mass g | Price ¥ | Peak torque vs original |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for cls, models in (('10NM', ['RS05']), ('25NM', ['RS00']), ('55NM', ['RS06', 'RS03'])):
    jo = JOYIN[cls]
    for m in models:
        s = RS[m]
        P(f"| {cls[:2]} N·m | JoyIn {cls[:2]} N·m | {jo['peak']} | {jo['speed']} | Ø{2*jo['r_env']:.0f} × {jo['depth']} | {m} | {s['peak']} | {s['rated']} | "
          f"{s['speed']} | Ø{2*s['r_env']:.0f} × {s['depth']} | {s['mass']*1000:.0f} | {s['price']} | **{100*s['peak']/jo['peak']:.0f} %** |")
P("\nJoyIn envelopes and speeds are measured from the CAD and the OpenBridge README. RobStride envelope Ø includes mounting lugs and the connector.\n")
for rep in REPS:
    mp = rep['mapping']
    mass = sum(CNT[c] * RS[mp[c]]['mass'] for c in CNT); cost = sum(CNT[c] * RS[mp[c]]['price'] for c in CNT)
    P(f"- Variant {'A' if rep['variant']=='rs06' else 'B'} ({rep['variant'].upper()}): {CNT['10NM']}×{mp['10NM']} + {CNT['25NM']}×{mp['25NM']} + "
      f"{CNT['55NM']}×{mp['55NM']}: actuator mass **{mass:.3f} kg**, actuator cost **¥{cost:,}** (list price, unit qty).")
P("\n> **Torque gate.** Mounted directly, RS05, RS00 and RS06 deliver only 55–65 % of the original peak torque. "
  "Only RS03 exceeds the 55 N·m class, and it is slower (195 vs 180 rpm required at the joint) and much larger (Ø101). This ECN covers only the mechanical interface. "
  "Reaching walking-gait torque requires either the secondary reductions in `OpenBridge_Zeroth_Bridge_COTS_BOM_and_Actuator_Plan.pdf` "
  "(2.0:1 / 1.8:1 / 1.55:1, which change the link interface again) or a gait and torque re-validation in simulation before any hardware is built.\n")

P("## 3. Interface definitions\n")
P("| | Output → link | Housing → bracket | Notes |\n|---|---|---|---|")
P("| JoyIn 10 N·m | 3×M3 PCD18.6 | 4×M2.5 PCD42.5 | output and bracket faces 0.3 mm apart |")
P("| JoyIn 25 N·m | 6×M3 PCD24 | 6×M3 PCD52.5 | |")
P("| JoyIn 55 N·m | 8×M3 PCD24 | 6×M3 PCD52.5 | output hub protrudes ≈19 mm past the bracket face |")
for m in ('RS05', 'RS00', 'RS06', 'RS03'):
    s = RS[m]; o, pi, f = s['out'], s['pins'], s['flange']
    P(f"| RobStride {m} | {o[2]}×{o[0]} PCD{o[1]} + {pi[2]}×Ø{pi[0]} {'dowel pin (protrudes '+str(pi[5])+' mm)' if pi[4]=='pin' else 'dowel hole'} PCD{pi[1]} | "
      f"{f[2]}×{f[0]} PCD{f[1]} | flange {s['df']} mm behind output face" + (f"; spigot Ø{2*s['spigot'][1]:.0f}" if s['spigot'] else '') + " |")
P("\nScrews are inserted from the link or bracket side into the RobStride tapped holes: ISO 4762 / GB/T 70.1 socket head, counterbored. "
  "Screw length = clamped thickness + engagement. Per the vendor manual (§1.1), the screw must not go deeper than the housing thread shown on the outline drawing, so check each length against that drawing.\n")

rep0 = REPS[0]
P("## 4. Per-joint changes\n")
for rep in REPS:
    tag = 'A' if rep['variant'] == 'rs06' else 'B'
    P(f"### Variant {tag} ({rep['variant'].upper()})\n")
    P("| Joint | Function | Module asm | COTS | Link part (output side) | Old → new link pattern | Bracket part (housing side) | Old → new bracket pattern | Flange plane | Flags |\n|---|---|---|---|---|---|---|---|---|---|")
    rows = []
    for e in rep['eco']:
        fl = 'spot-face %.2f mm' % e['spotface'] if 'spotface' in e else ('shim %.2f mm' % e['shim'] if 'shim' in e else '—')
        if 'spigot_bore' in e:
            fl += '; spigot bore ' + e['spigot_bore']
        P(f"| J{e['joint']:02d} | {JNAME[e['joint']]} | {e['asm']} | {e['model']} | {e['link_part'] or '—'} | {e['old_link']} → {e['new_link']} | "
          f"{e['bracket_part'] or '—'} | {e['old_brk']} → {e['new_brk']} | {fl} | {'; '.join(e['flags']) or '—'} |")
        rows.append(dict(joint=f"J{e['joint']:02d}", function=JNAME[e['joint']], module=e['asm'], cots=e['model'],
                         link_part=e['link_part'], old_link=e['old_link'], new_link=e['new_link'], bracket_part=e['bracket_part'],
                         old_bracket=e['old_brk'], new_bracket=e['new_brk'], flange_plane=fl, flags=' | '.join(e['flags'])))
    csv_write(f"joints_{rep['variant']}.csv", rows)
    P("")

P("## 5. Modified parts (STEP references in `parts_<variant>/`)\n")
for rep in REPS:
    tag = 'A' if rep['variant'] == 'rs06' else 'B'
    P(f"### Variant {tag}\n\n| Part (Creo name) | New name | Old holes plugged | New features cut | Valid solid | Volume mm³ before → after | Notes |\n|---|---|---|---|---|---|---|")
    for m in rep['mods']:
        P(f"| {m['part'].rsplit('_',1)[0]} | {m['part']}_COTS | {m['plugs']} | {m['cuts']} | {'yes' if m['valid'] else '**NO**'} | {m['vol0']:.0f} → {m['vol1']:.0f} | {'; '.join(m['notes']) or ''} |")
    csv_write(f"modified_parts_{rep['variant']}.csv", rep['mods'])
    P("")
P("Shared Creo part definitions (for example the hip-yaw bracket `H850A1_3L_2`, used for both J04 and J09) are modified once, with one consistent clocking, so left and right stay interchangeable.\n")

P("## 6. New parts\n")
for rep in REPS:
    tag = 'A' if rep['variant'] == 'rs06' else 'B'
    P(f"**Variant {tag}:** " + ", ".join(f"ROBSTRIDE_{m} ×{sum(CNT[c] for c in CNT if rep['mapping'][c]==m)}" for m in sorted(set(rep['mapping'].values()))))
    if rep['shims']:
        P("\n| Shim | Joint | Thickness mm | ID mm | OD mm |\n|---|---|---|---|---|")
        for s in rep['shims']:
            P(f"| SHIM_J{s['joint']:02d} | J{s['joint']:02d} | {s['t']:.2f} | {2*s['r_in']:.1f} | {2*s['r_out']:.1f} |")
    P(f"\nRemoved from the assembly: {rep['removed_screws']} original actuator screws, plus all 21 JoyIn modules.\n")

P("## 7. Interference after conversion (actual RobStride solids against the modified assembly)\n")
P("Clashes are reported only where the overlap exceeds 2 mm³. Depth is measured from the output face into the actuator. These parts need envelope changes in Creo: "
  "pockets, reliefs or re-shaped walls. A STEP-level boolean is not appropriate for them.\n")
P("**Disposition by cause**\n\n| Cause | Joints | Parts | Action |\n|---|---|---|---|\n"
  "| 55 N·m class: RS06 is Ø87 with flange PCD82 (RS03 Ø101 / PCD98) where JoyIn was Ø57 | J00, J01, J05, J10 | hip frame `H850A1_4-1`, hip brackets `H850A1_4-2/4-5/4-3`, pelvis covers `KUANQIAN`, `KUANHOU`, `IMU_SUPPORT`, `H850A1_5-1`, knee brackets `H850A1_3L_3-1/3R_3-1`, knee shells `_L0004/_L0005`, shank `H850A1_2L-1/2R-1` | Re-design the actuator seats and covers around the larger housing. The pelvis width and knee shell outline grow. Re-check the hip-pitch range of motion. |\n"
  "| 25 N·m class: RS00 is 1.3 mm deeper than JoyIn, and its rear cover and connector boss reach the adjacent part | J02–J04, J06–J09, J11, J12 | `BATTERY_HOUSING1`, `A003`, `_L0001/_R0001`, `_L0003`, `_0001/_0003/_0005/_0007`, `H850A1_3L_2-1` | Add a local rear pocket of about 2 mm, or move the cover. For the waist, add a relief in the battery housing. |\n"
  "| 10 N·m class: RS05 output centre boss and dowel pins go below the output face (negative depth, < 100 mm³) | J13–J20 | the links on the output side | Add a centre relief of about Ø10 × 1.5 mm in each link. |\n"
  "| 10 N·m class: the RS05 body and lugs are a different shape from JoyIn | J13–J20 | shoulder brackets `_L0007/_R0003`, `A001/A002`, arm covers | Re-pocket the brackets and covers locally. |\n")
for rep in REPS:
    tag = 'A' if rep['variant'] == 'rs06' else 'B'
    P(f"### Variant {tag}\n\n| Joint | COTS | Interfering part | Overlap mm³ | Depth mm | Radius mm |\n|---|---|---|---|---|---|")
    agg = collections.OrderedDict()
    for c in rep['clashes']:
        k = (c['joint'], c['part'].rsplit('_', 1)[0] if c['part'][-2:-1] == '_' else c['part'])
        a = agg.setdefault(k, dict(c, vol_mm3=0.0 if c['vol_mm3'] is not None else None))
        if c['vol_mm3'] is not None and a['vol_mm3'] is not None:
            a['vol_mm3'] += c['vol_mm3']
    for (jn, pn), c in agg.items():
        P(f"| J{jn:02d} | {c['model']} | {pn} | {'%.0f' % c['vol_mm3'] if c['vol_mm3'] is not None else 'not computed (boolean timeout); check in CAD'} | {c['at_depth'] if c['at_depth'] is not None else '—'} | {c['at_radius'] if c['at_radius'] is not None else '—'} |")
    csv_write(f"clashes_{rep['variant']}.csv", rep['clashes'])
    P("")

P("## 8. Rear-support fasteners\n")
P("These JoyIn modules were also held by screws into the rear or side of the housing. Their positions do not match the RobStride rear threads "
  "(RS05 4×M3 PCD38.5, RS00 4×M3 PCD38, RS06 4×M4 PCD62, RS03 4×M4 PCD72). The screws are kept in the CAD so the support parts stay visible. "
  "In Creo, re-drill them to the RobStride rear pattern or remove them.\n")
P("| Joint | Count | Threads | Assembly |\n|---|---|---|---|")
for j in rep0['joints']:
    if j['rear']:
        th = collections.Counter(r['thread'] for r in j['rear'])
        P(f"| J{j['idx']:02d} | {len(j['rear'])} | {', '.join(f'{v}×{k}' for k, v in th.items())} | {j['rear'][0]['asm']} |")
P("")

P("## 9. Open issues and required actions\n")
P("1. **Torque and speed:** see §2. Re-run the gait and torque study, or adopt the secondary-reduction plan, before freezing the link interface.\n"
  "2. **Envelope redesign (Creo):** every part listed in §7. The worst cases are the 55 N·m hip-pitch frame and brackets (`H850A1_4-*`), the pelvis covers (`KUANQIAN`, `KUANHOU`), the knee shells and the battery housing relief at the waist.\n"
  "3. **Brackets flagged in §4:** the RobStride flange PCD falls outside the bracket material, so the screws have nothing to bite into. The worst case is RS06 PCD82 against the original Ø57 seat. These need new bracket geometry, not just re-drilling.\n"
  "4. **Electrical:** RobStride is rated 48 V nominal (15–60 V), CAN 2.0 at 1 Mbps (extended frames), with an XT30(2+2) power/CAN connector. Re-design the harness and connector clocking, check the battery voltage and current (RS06 peak phase current 57 A) and the CAN bus topology, and port the firmware to the RobStride protocol.\n"
  "5. **Connector clocking:** each actuator is clocked to its bolt pattern only. Check the cable exit against the links in Creo.\n"
  "6. **Rotor angle:** the output-disc angle in the vendor STEP is arbitrary. The pattern phase used here is the one shown on the vendor drawing.\n"
  "7. **Joint zero and limits:** re-calibrate the encoder offsets. The mechanical stops are unchanged.\n"
  "8. **Creo native files:** `mechanical/20261012/*.prt/*.asm` are not edited, because the format is proprietary and needs Creo. Implement each change in Creo using the STEP references in this package, then re-export the master assembly.\n")

P("## 10. Package contents\n")
P("| Path | Content |\n|---|---|\n"
  "| `assembly/eve_bot_mini_3_0_cots_rs06.stp` | Variant A full assembly (RobStride parts, modified parts, shims, old screws removed) |\n"
  "| `assembly/eve_bot_mini_3_0_cots_rs03.stp` | Variant B full assembly |\n"
  "| `mechanical/20261012_cots/parts_rs06/`, `parts_rs03/` | Modified-part STEP references (`<PART>_COTS.step`) |\n"
  "| `mechanical/20261012_cots/report_*.json`, `*.csv` | Machine-readable change data |\n"
  "| `mechanical/20261012_cots/img/` | Joint renders |\n"
  "| `mechanical/20261012_cots/tools/` | Scripts that regenerate everything from the baseline STEP (Python 3.11, cadquery-ocp 7.8.1) |\n")
open(os.path.join(OUT, 'ECN-EBM-001_RobStride_conversion.md'), 'w', encoding='utf-8').write('\n'.join(L))
print('ECN written', len(L), 'lines')
