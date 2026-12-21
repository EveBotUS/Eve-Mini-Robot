"""Eve Mini commercial-production BOM (variant B: RS00 / RS10P / RS03).
Usage: python make_bom.py <name_counts.json> <mech_report.json> <harness.csv> <out.xlsx>
"""
import sys, json, csv, re, os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

NC, REP, HAR, OUT = sys.argv[1:5]
counts = json.load(open(NC))
rep = json.load(open(REP))
FX = 7.10  # CNY per USD, Dec-2026 planning rate

wb = Workbook()
HDR = Font(bold=True, color="FFFFFF"); HFILL = PatternFill("solid", fgColor="1F3864")
EST = PatternFill("solid", fgColor="FFF2CC"); QUO = PatternFill("solid", fgColor="E2EFDA")
thin = Side(style="thin", color="BFBFBF")
COLS = ["Item", "Part number / model", "Description", "Supplier / source", "Qty / robot", "Unit USD @100", "Unit USD @1k",
        "Ext USD @100", "Ext USD @1k", "Price basis", "Lead time / MOQ", "Notes"]


def sheet(name, rows, widths=None, extra_cols=None):
    ws = wb.create_sheet(name)
    cols = COLS if extra_cols is None else extra_cols
    ws.append(cols)
    for c in ws[1]:
        c.font = HDR; c.fill = HFILL; c.alignment = Alignment(wrap_text=True, vertical="center")
    for i, r in enumerate(rows, start=2):
        if extra_cols is None:
            item, pn, desc, sup, qty, u100, u1k, basis, lead, notes = r
            ws.append([item, pn, desc, sup, qty, u100, u1k, f"=E{i}*F{i}", f"=E{i}*G{i}", basis, lead, notes])
            fill = QUO if basis.startswith("Q") else EST
            for col in (6, 7): ws.cell(i, col).fill = fill
            for col in (6, 7, 8, 9): ws.cell(i, col).number_format = '#,##0.00'
        else:
            ws.append(r)
    n = len(rows) + 1
    if extra_cols is None:
        ws.append([]); ws.append(["", "", "SUBTOTAL", "", "", "", "", f"=SUM(H2:H{n})", f"=SUM(I2:I{n})"])
        for col in (8, 9):
            c = ws.cell(n + 2, col); c.font = Font(bold=True); c.number_format = '#,##0.00'
        ws.cell(n + 2, 3).font = Font(bold=True)
    widths = widths or [6, 26, 46, 26, 8, 11, 11, 12, 12, 16, 18, 60]
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    for row in ws.iter_rows(min_row=2, max_row=n):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "C2"
    return ws, n + 2


# ------------------------------------------------------------------ 1. actuators
cny = lambda v: round(v / FX, 2)
act = [
    ("A1", "RobStride RS00-CANFD", "Arm joints: shoulder pitch/roll/yaw, elbow (L+R). 48 V, CAN-FD 5 Mbps, 17 N·m pk / 6 N·m rated, 315 rpm, Ø57×52 mm, 330 g, dual 14-bit enc.",
     "RobStride Dynamics (Beijing) — direct", 8, cny(598), round(cny(598) * 0.88, 2), "Q: CNY 598 list (RS spec book 2026-12-08); @1k = −12% E", "4–6 wk; MOQ 1", "Replaces JoyIn 10 N·m (3.75 rated). Confirm CAN-FD SKU price = CAN2.0 list."),
    ("A2", "RobStride RS10P-CANFD", "Hip roll/yaw, ankle pitch/roll (L+R), waist yaw. 48 V, CAN-FD, 42 N·m pk / 14 N·m rated, 125 rpm no-load, Ø57×60.6 mm, 460 g, 25:1.",
     "RobStride Dynamics — direct", 9, cny(859), round(cny(859) * 0.88, 2), "Q: CNY 859 list; @1k −12% E", "4–6 wk", "Same Ø57 frame + 12×PCD53 bolt circle as JoyIn 25/55 N·m. Speed 125 rpm < 174 rpm spec: see actuator report."),
    ("A3", "RobStride RS03-CANFD", "Hip pitch, knee (L+R). 48 V, CAN-FD, 60 N·m pk / 20 N·m rated, 195 rpm, Ø98(106 ears)×56.6 mm, 928 g, 9:1.",
     "RobStride Dynamics — direct", 4, cny(999), round(cny(999) * 0.88, 2), "Q: CNY 999 list; Alibaba resellers $185–199", "4–6 wk", "Envelope 1.7× original Ø57: hip + knee links must be redesigned."),
    ("A4", "RobStride RS06-CANFD (ALT, variant A)", "Alternative for 25 N·m class when ≥170 rpm is mandatory: 36 N·m pk, 480 rpm, Ø87×50.5, 615 g.",
     "RobStride Dynamics", 0, cny(849), round(cny(849) * 0.88, 2), "Q: CNY 849 list", "", "Not in base build. +155 g/joint vs RS10P, needs larger links."),
    ("A5", "Spare actuator kit (1× each RS00/RS10P/RS03)", "Field-service spares pool, amortised per robot (5%).", "RobStride", 0.05, cny(598 + 859 + 999), round(cny(598 + 859 + 999) * 0.88, 2), "E", "", "Optional; remove for pure ex-works cost."),
]
ws_act, act_tot = sheet("Actuators", act)

# ------------------------------------------------------------------ 2. mechanical make parts
def q(name, default=1):
    return counts.get(name.upper(), [default])[0]

impact = {}
for j in rep["joints"]:
    impact.setdefault(j["cls"], []).append(j["intrusion_new_cm3"])
MAKE = [
    # (pattern/name, description, process@100 / @1k, material, u100, u1k, impact)
    ("H850A1_4-1_1", "Hip/pelvis main frame — L/R hip-pitch actuator housing", "CNC 5-axis", "Al 6061-T6, anodised", 48, 30, "REDESIGN: RS03 Ø98 hip-pitch housing (intrusion ≈ 70–78 cm³)"),
    ("H850A1_4-2_1", "Hip frame side plate", "CNC", "Al 6061-T6", 18, 11, "REDESIGN (hip pitch)"),
    ("H850A1_4-3_1", "Hip frame plate", "CNC", "Al 6061-T6", 16, 10, "REDESIGN (hip pitch)"),
    ("H850A1_4-4_1", "Hip frame plate", "CNC", "Al 6061-T6", 16, 10, "REDESIGN (hip pitch)"),
    ("H850A1_4-5_1", "Hip frame plate", "CNC", "Al 6061-T6", 16, 10, "REDESIGN (hip pitch)"),
    ("H850A1_5-1_1", "Waist-yaw bracket", "CNC", "Al 6061-T6", 20, 12, "MODIFY: +9.7 mm RS10P length + adapter (≈ 11 cm³)"),
    ("H850A1_1_1-01_1", "Thigh/hip-roll link part", "CNC", "Al 6061-T6", 22, 14, "MODIFY: RS10P length"),
    ("H850A1_1_1-02_1", "Thigh/hip-roll link part", "CNC", "Al 6061-T6", 22, 14, "MODIFY: RS10P length"),
    ("H850A1_1_1-1_1", "Hip-roll bracket", "CNC", "Al 6061-T6", 18, 11, "MODIFY"),
    ("H850A1_1_1-2_1", "Hip-roll bracket", "CNC", "Al 6061-T6", 18, 11, "MODIFY"),
    ("H850A1_1-4_1", "Hip-roll output link", "CNC", "Al 6061-T6", 18, 11, "MODIFY"),
    ("H850A1_3L_1-1_1", "Thigh link L (hip-roll → hip-yaw)", "CNC", "Al 7075-T6", 32, 20, "MODIFY (≈ 12 cm³)"),
    ("H850A1_3R_1-1_1", "Thigh link R (hip-roll → hip-yaw)", "CNC", "Al 7075-T6", 32, 20, "MODIFY (≈ 12 cm³)"),
    ("H850A1_3L_2-1_1", "Thigh hip-yaw housing", "CNC", "Al 7075-T6", 30, 19, "MODIFY (≈ 15 cm³)"),
    ("H850A1_3L_2-2_1", "Thigh hip-yaw cover", "CNC", "Al 6061-T6", 16, 10, "MODIFY"),
    ("H850A1_3L_3-1_1", "Knee housing L", "CNC 5-axis", "Al 7075-T6", 42, 27, "REDESIGN: RS03 knee (≈ 56 cm³)"),
    ("H850A1_3R_3-1_1", "Knee housing R", "CNC 5-axis", "Al 7075-T6", 42, 27, "REDESIGN: RS03 knee (≈ 57 cm³)"),
    ("H850A1_2L-1_1", "Shank/ankle frame L", "CNC", "Al 7075-T6", 36, 22, "MODIFY ankle (≈ 11 cm³)"),
    ("H850A1_2R-1_1", "Shank/ankle frame R", "CNC", "Al 7075-T6", 36, 22, "MODIFY ankle (≈ 11 cm³)"),
    ("H850A1_2L-2_1", "Ankle bracket", "CNC", "Al 6061-T6", 12, 8, "MODIFY"),
    ("H850A1_2L-3_1", "Ankle bracket", "CNC", "Al 6061-T6", 12, 8, "MODIFY"),
    ("H850A1_2L-6_1", "Ankle spacer / link", "CNC", "Al 6061-T6", 6, 4, "CHECK"),
    ("H850A1_2L_1-1_1", "Ankle-pitch carrier", "CNC", "Al 7075-T6", 20, 13, "MODIFY"),
    ("H850A1_2L_2-1_1", "Ankle-roll carrier", "CNC", "Al 7075-T6", 20, 13, "MODIFY"),
    ("GE6C-1_1", "Ankle linkage rod-end / spherical bearing part", "Buy/CNC", "Steel", 4, 2.5, "KEEP"),
    ("GE6C-2_1", "Ankle linkage rod-end part", "Buy/CNC", "Steel", 4, 2.5, "KEEP"),
    ("_0001_1", "Shank shell / structural part (leg L)", "MJF PA12-GB → IM PA6-GF30", "PA12 / PA6-GF", 18, 6, "MODIFY clearance"),
    ("_0002_1", "Leg structural shell", "MJF → IM", "PA12 / PA6-GF", 16, 5, "MODIFY clearance"),
    ("_0003_1", "Leg structural shell", "MJF → IM", "PA12 / PA6-GF", 16, 5, "MODIFY clearance"),
    ("_0004_1", "Leg structural shell", "MJF → IM", "PA12 / PA6-GF", 14, 5, "MODIFY clearance"),
    ("_0005_1", "Shank shell R (front)", "MJF → IM", "PA12 / PA6-GF", 22, 7, "MODIFY: ankle RS10P (≈ 3 cm³)"),
    ("_0006_1", "Shank shell R", "MJF → IM", "PA12 / PA6-GF", 18, 6, "MODIFY"),
    ("_0007_1", "Shank shell R (rear)", "MJF → IM", "PA12 / PA6-GF", 24, 8, "MODIFY: ankle RS10P (≈ 3.5 cm³)"),
    ("_L0001_1", "Leg shell L", "MJF → IM", "PA12 / PA6-GF", 18, 6, "MODIFY"),
    ("_L0002_1", "Leg shell L", "MJF → IM", "PA12 / PA6-GF", 14, 5, "MODIFY"),
    ("_L0003_1", "Leg shell L", "MJF → IM", "PA12 / PA6-GF", 14, 5, "MODIFY"),
    ("_L0004_1", "Leg shell L", "MJF → IM", "PA12 / PA6-GF", 14, 5, "MODIFY"),
    ("_L0005_1", "Leg shell L", "MJF → IM", "PA12 / PA6-GF", 14, 5, "MODIFY"),
    ("_L0006_1", "Leg shell L", "MJF → IM", "PA12 / PA6-GF", 14, 5, "MODIFY"),
    ("_L0007_1", "Arm shell part L", "MJF → IM", "PA12 / PC-ABS", 10, 3.5, "MODIFY"),
    ("_R0001_1", "Thigh shell R (hip-roll cover)", "MJF → IM", "PA12 / PA6-GF", 22, 7, "MODIFY: hip-roll RS10P (≈ 8 cm³)"),
    ("_R0002_1", "Leg shell R", "MJF → IM", "PA12 / PA6-GF", 14, 5, "MODIFY"),
    ("_R0003_1", "Arm shell part R", "MJF → IM", "PA12 / PC-ABS", 10, 3.5, "MODIFY"),
    ("000_1", "Foot sole plate", "CNC", "Al 6061-T6", 20, 12, "KEEP"),
    ("00_1", "Foot shell / bumper", "MJF TPU → IM TPU 90A", "TPU", 12, 4, "KEEP"),
    ("SHELL", "Foot / leg shell (generic)", "MJF → IM", "PA12 / PC-ABS", 10, 3.5, "CHECK"),
    ("H850A1_6L_1-1_1", "Shoulder-pitch bracket (torso side)", "CNC", "Al 6061-T6", 20, 12, "MODIFY: RS00 Ø57 vs Ø40 (≈ 13 cm³)"),
    ("H850A1_6L_1-2_1", "Shoulder-roll bracket", "CNC", "Al 6061-T6", 20, 12, "MODIFY (≈ 27 cm³)"),
    ("H850A1_6L_1-10_1", "Shoulder bracket R", "CNC", "Al 6061-T6", 20, 12, "MODIFY"),
    ("H850A1_6L_2-1_1", "Upper-arm yaw housing", "CNC", "Al 6061-T6", 18, 11, "MODIFY (≈ 16–20 cm³)"),
    ("H850A1_6L_2-2_1", "Upper-arm link", "CNC", "Al 6061-T6", 14, 9, "MODIFY"),
    ("H850A1_6L_2-3_1", "Upper-arm link", "CNC", "Al 6061-T6", 14, 9, "MODIFY"),
    ("H850A1_6L_3-1_1", "Elbow housing L", "CNC", "Al 6061-T6", 20, 12, "MODIFY (≈ 31 cm³)"),
    ("H850A1_6L_3-1_12", "Elbow housing R", "CNC", "Al 6061-T6", 20, 12, "MODIFY (≈ 31 cm³)"),
    ("FOREARM_INSIDE_L_1", "Forearm inner shell L", "MJF → IM", "PC-ABS", 14, 4.5, "MODIFY: elbow RS00"),
    ("FOREARM_INSIDE_R_1", "Forearm inner shell R", "MJF → IM", "PC-ABS", 14, 4.5, "MODIFY: elbow RS00"),
    ("FOREARM_OUTSIDE_L_1", "Forearm outer shell L", "MJF → IM", "PC-ABS", 14, 4.5, "MODIFY"),
    ("FOREARM_OUTSIDE_R_1", "Forearm outer shell R", "MJF → IM", "PC-ABS", 14, 4.5, "MODIFY"),
    ("ELBOW_COVER_L_1", "Elbow cover L", "MJF → IM", "PC-ABS", 8, 2.5, "MODIFY"),
    ("ELBOW_COVER_R_1", "Elbow cover R", "MJF → IM", "PC-ABS", 8, 2.5, "MODIFY"),
    ("UPPER_ARM_FRONT_COVER_L_1", "Upper-arm front cover L", "MJF → IM", "PC-ABS", 9, 3, "MODIFY"),
    ("UPPER_ARM_FRONT_COVER_R_1", "Upper-arm front cover R", "MJF → IM", "PC-ABS", 9, 3, "MODIFY"),
    ("UPPER_ARM_BACK_COVER_L_1", "Upper-arm back cover L", "MJF → IM", "PC-ABS", 9, 3, "MODIFY"),
    ("UPPER_ARM_BACK_COVER_R_1", "Upper-arm back cover R", "MJF → IM", "PC-ABS", 9, 3, "MODIFY"),
    ("UPPERARMYAW_FRONTCOVER_L_1", "Upper-arm-yaw front cover", "MJF → IM", "PC-ABS", 8, 2.5, "MODIFY"),
    ("UPPERARMYAW_BACKCOVER_L_1", "Upper-arm-yaw back cover", "MJF → IM", "PC-ABS", 8, 2.5, "MODIFY"),
    ("SHOULDER_ROLL_COVER_L_1", "Shoulder-roll cover L", "MJF → IM", "PC-ABS", 8, 2.5, "MODIFY"),
    ("SHOULDER_ROLL_COVER_R_1", "Shoulder-roll cover R", "MJF → IM", "PC-ABS", 8, 2.5, "MODIFY"),
    ("SHOULDER_SERVO_COVER_1", "Shoulder actuator cover", "MJF → IM", "PC-ABS", 8, 2.5, "MODIFY"),
    ("HANDPALM_L_1", "Gripper palm L", "MJF → IM", "PA12 / PA6-GF", 12, 4, "KEEP"),
    ("HANDPALM_0_1", "Gripper palm R", "MJF → IM", "PA12 / PA6-GF", 12, 4, "KEEP"),
    ("HANDFINGER_L_1", "Gripper finger L", "MJF → IM", "PA12 / PA6-GF", 8, 3, "KEEP"),
    ("HANDFINGER_0_1", "Gripper finger R", "MJF → IM", "PA12 / PA6-GF", 8, 3, "KEEP"),
    ("FRONT", "Chest front frame / shell", "MJF → IM", "PA12 / PC-ABS", 55, 14, "KEEP (check shoulder-pitch clearance)"),
    ("BACK", "Back shell", "MJF → IM", "PA12 / PC-ABS", 45, 12, "MODIFY: power board + discharge resistor mounting"),
    ("A001_1", "Torso side plate L", "Laser + bend / CNC", "Al 5052 2.5 mm", 9, 5, "MODIFY: shoulder-pitch RS00 (≈ 2 cm³)"),
    ("A001-00_1", "Torso side plate R", "Laser + bend / CNC", "Al 5052 2.5 mm", 9, 5, "MODIFY"),
    ("A002", "Torso cross member", "CNC", "Al 6061-T6", 10, 6, "MODIFY (≈ 3 cm³)"),
    ("A003", "Torso base plate", "CNC", "Al 6061-T6", 14, 8, "MODIFY: waist RS10P"),
    ("B001", "Torso internal bracket", "CNC / sheet", "Al", 6, 3.5, "KEEP"),
    ("B002", "Torso internal bracket", "CNC / sheet", "Al", 6, 3.5, "KEEP"),
    ("B003", "Torso internal bracket", "CNC / sheet", "Al", 6, 3.5, "KEEP"),
    ("B004", "Torso internal bracket", "CNC / sheet", "Al", 6, 3.5, "KEEP"),
    ("TPU2", "Chest soft shell", "MJF TPU → IM TPU 85A", "TPU", 30, 9, "KEEP"),
    ("BATTERY_HOUSING1", "Battery housing", "MJF → IM", "PC-ABS V0", 28, 8, "MODIFY: waist RS10P intrusion ≈ 8 cm³"),
    ("BATTERY_HOUSING2", "Battery housing lid", "MJF → IM", "PC-ABS V0", 10, 3, "KEEP"),
    ("BATTERY_ENCLOSE1", "Battery enclosure", "MJF → IM", "PC-ABS V0", 12, 3.5, "KEEP"),
    ("BATTERY_ENCLOSE2", "Battery enclosure end cap", "MJF → IM", "PC-ABS V0", 5, 1.5, "KEEP"),
    ("YAODAI_1", "Waist belt cover", "MJF → IM", "PC-ABS", 12, 3.5, "MODIFY"),
    ("KUANQIAN_1", "Hip front cover", "MJF → IM", "PC-ABS", 14, 4, "REDESIGN (hip RS03)"),
    ("KUANHOU_1", "Hip rear cover", "MJF → IM", "PC-ABS", 14, 4, "REDESIGN (hip RS03)"),
    ("SHELL-1-SOLID1_IMU_1", "IMU housing", "MJF → IM", "PC", 4, 1.2, "KEEP"),
    ("COVER-1-SOLID1_IMU_1", "IMU cover", "MJF → IM", "PC", 3, 1, "KEEP"),
    ("H001_1_1", "Head shell part", "MJF → IM", "PC-ABS", 14, 4, "KEEP"),
    ("H002_1_1", "Head face plate / display window", "CNC PMMA → IM PC", "PC optical", 12, 3.5, "KEEP"),
    ("H003_1_1", "Head shell rear", "MJF → IM", "PC-ABS", 22, 6, "KEEP"),
    ("H004_1_1", "Head shell front", "MJF → IM", "PC-ABS", 22, 6, "KEEP"),
    ("H005_1_1", "Head shell top/ear", "MJF → IM", "PC-ABS", 20, 6, "KEEP"),
    ("BOZI_1_1_1_1_1_1", "Neck", "MJF → IM", "PA12", 8, 2.5, "KEEP"),
    ("PINGMU_DD_1_1_1_1_1_1", "Display bracket", "MJF → IM", "PC", 4, 1.2, "KEEP"),
]
mk = []
for i, (n, d, proc, mat, u1, u2, imp) in enumerate(MAKE, 1):
    qty = q(n)
    mk.append((f"M{i:03d}", n.lower(), d + f"  | {proc} | {mat}", "Shenzhen CNC / MJF / IM supplier (RFQ)", qty, u1, u2,
               "E: @100 CNC/MJF, @1k CNC/injection-moulded", "CNC 2–3 wk; IM tooling 6–8 wk", imp))
# adapters
for a in rep["adapters"]:
    nq = sum(1 for j in rep["joints"] if j["cls"] == a["cls"])
    al = "7075-T6 hard anodise" if a["adapter"].endswith("rotor") else "6061-T6 anodise"
    u1 = round(6 + 0.9 * a["volume_cm3"], 2); u2 = round(3 + 0.5 * a["volume_cm3"], 2)
    note = "EVT fit-up only: production = direct mount in redesigned hip/knee links" if a["cls"] == "55NM" else "Interface adapter (allows original link pattern). Drawings: mechanical/adapters/"
    mk.append((f"M{len(mk)+1:03d}", a["adapter"], f"Actuator interface adapter Ø{a['od']}/Ø{a['id']}×{a['t']} mm, {a['mass_g_6061']} g | CNC turn-mill | Al {al}",
               "Shenzhen CNC (RFQ)", nq if a["cls"] != "55NM" else 0, u1, u2, "E: CNC turn-mill", "2 wk", note))
ws_mk, mk_tot = sheet("Mech-Make", mk)

# ------------------------------------------------------------------ 3. mechanical buy parts
buy = [
    ("B01", "ISO 4762 M3×(6–16) 12.9 black", "Socket head cap screws, assorted (structure + actuators)", "LCSC / Misumi / local", 180, 0.03, 0.02, "E", "", "Loctite 243 on actuator joints"),
    ("B02", "DIN 7984 M3/M4 low-head 12.9", "Adapter → actuator screws", "Misumi / Bossard", 120, 0.06, 0.04, "E", "", "Per adapter drawings"),
    ("B03", "ISO 10642 M2/M2.5/M3 countersunk", "Covers / shells", "local", 120, 0.02, 0.015, "E", "", ""),
    ("B04", "Heat-set inserts M2/M3 brass", "For MJF/IM shells", "local", 140, 0.04, 0.025, "E", "", ""),
    ("B05", "Dowel pin Ø3×8 h6", "Output dowels (10 N·m adapters)", "Misumi", 24, 0.08, 0.05, "E", "", "3 per arm rotor adapter"),
    ("B06", "Bearing 6700-2RS (10×15×4)", "Passive pivots (from original CAD)", "NSK/ZWZ", 8, 0.6, 0.35, "E", "", "Check: originally inside JoyIn modules; keep only structural ones"),
    ("B07", "Bearing 696ZZ (6×15×5)", "Passive pivots", "NSK/ZWZ", 6, 0.5, 0.3, "E", "", ""),
    ("B08", "Rod-end / spherical bearing GE6C", "Ankle linkage", "IKO/ZWZ", 4, 1.8, 1.2, "E", "", ""),
    ("B09", "Threadlocker Loctite 243, 10 ml", "Consumable (per robot share)", "Henkel", 0.1, 9.0, 7.0, "E", "", ""),
    ("B10", "Cable ties, spiral wrap, P-clips", "Cable management", "local", 1, 2.0, 1.2, "E", "", ""),
    ("B11", "Foot sole rubber pad", "Anti-slip pad (×2)", "local", 2, 1.5, 0.8, "E", "", ""),
    ("B12", "Thermal pad 1 mm (actuator→link)", "RS03/RS10P heat path into Al links", "Laird / local", 0.2, 6.0, 4.0, "E", "", "Rated torque assumes heatsink; see actuator report"),
]
ws_buy, buy_tot = sheet("Mech-Buy", buy)

# ------------------------------------------------------------------ 4. electrical
ele = [
    ("E01", "RK3588 SoM 16 GB/128 GB (Mixtile Core 3588E / Firefly Core-3588J / Forlinx FET3588J-C)", "Application SoC module, full RK3588 (2× GMAC), B2B connectors",
     "Mixtile / Firefly / Forlinx", 1, 220, 190, "E (Q $159 pre-order 3588E; RAM inflation 2026)", "6–10 wk", "RK3588S (Radxa CM5) excluded: one GMAC. Get 1k quotes."),
    ("E02", "Main controller board PCBA — PCB 6L 105×95 + SMT", "Custom carrier: MCU, CAN-FD ×4, power, I/O, SoM B2B", "JLC / NextPCB / PCBWay", 1, 22, 13, "E (6L $5–8 @1k + SMT)", "3–4 wk", "Design from EM-E01…E05; tooling $250"),
    ("E03", "HPM5E31IVK1 (BGA-121)", "RT MCU, 480 MHz RISC-V, 4× CAN-FD, EtherCAT", "HPMicro / LCSC C53262627", 1, 4.60, 4.20, "Q: LCSC $4.60 @100", "stock", ""),
    ("E04", "ICM-45686", "6-axis IMU on MCU SPI (topology says ICM-56686)", "TDK / DigiKey", 1, 7.07, 5.96, "Q: DigiKey", "26–45 wk!", "Alt ICM-42688-P $1.67 (LCSC C1850418) if lead time blocks"),
    ("E05", "TCAN1044VDRBRQ1 + PESD2CANFD24 + split term.", "CAN-FD port ×4", "TI / Nexperia (LCSC)", 4, 0.95, 0.80, "Q: $0.68 TCAN1044V + E ESD/passives", "stock", "EM-E05"),
    ("E06", "48→12 V 8 A buck (MP9931-class) + LM74700 ideal diode + SMCJ54A", "Main-board power entry", "MPS / TI (LCSC)", 1, 6.5, 5.0, "E", "stock", "EM-E04"),
    ("E07", "12→5 V 5 A buck, 12→4 V SoM buck, 3V3 LDO", "Secondary rails", "SY/MPS (LCSC)", 1, 3.5, 2.6, "E", "stock", ""),
    ("E08", "MIE1W0505BGLVH + RS-485 transceiver (iso)", "BMS link", "Mornsun / LCSC", 1, 3.2, 2.5, "E", "stock", "From topology"),
    ("E09", "ES8311 + ES7210 + TMS8010SP PA", "Audio codec, mic ADC, 3 W PA", "Everest / LCSC", 1, 2.2, 1.7, "E", "stock", "From topology"),
    ("E10", "AP6275P (Wi-Fi 6, BT 5.x, PCIe)", "Wireless (topology's FG6222BSRC is Wi-Fi 5, RTL8822CS)", "AMPAK / LCSC C2984107", 1, 11.27, 9.5, "Q: LCSC $11.27 @100", "stock", "Skip if chosen SoM has on-module Wi-Fi"),
    ("E11", "Passives, connectors, crystals, ESD, misc. ICs", "Main-board remainder", "LCSC", 1, 18, 12, "E", "", ""),
    ("E12", "RobStride POWERBOARD V1.3", "Power distribution: precharge, 4× 20 A/40 A branches, E-stop, 24/12/5 V aux, CAN telemetry", "RobStride Dynamics", 1, 60, 50, "E (RFQ — no public price)", "4 wk", "Replaces custom 48 V stage"),
    ("E13", "RobStride Discharge Module + 10 Ω 100 W Al-clad resistor", "Regen clamp 64 V on / 59 V off", "RobStride + local", 1, 18, 14, "E (RFQ)", "4 wk", "Size resistor from regen logs"),
    ("E14", "Battery pack 12S1P 21700 (Molicel P45B), smart BMS 30 A, RS-485, NTC, plug-detect", "≈ 194 Wh, 43.2 V nom, UN38.3 + IEC 62133-2", "Alibaba pack house (3 quotes)", 1, 95, 75, "E ($60–120 range)", "6–8 wk", "Fits existing battery housing (verify cell layout)"),
    ("E15", "Charger 50.4 V 3 A, CE/FCC/UL listed", "External charger", "Alibaba / Mean Well-class", 1, 18, 13, "E", "4 wk", ""),
    ("E16", "Orbbec Gemini 335L", "Stereo depth camera, USB3", "Orbbec", 1, 300, 260, "Q: $359 single; volume E", "4–6 wk", "Largest non-actuator cost: ask Orbbec OEM pricing"),
    ("E17", "3.5\" TFT 320×384 MIPI-DSI + touch (ZZW350HBS-1051B)", "Face display", "ZZW / Alibaba", 1, 12, 9, "E", "4 wk", ""),
    ("E18", "Feetech STS3215 12 V serial bus servo", "Two-finger gripper (×2)", "Feetech", 2, 17, 13, "Q: $17–22 retail; E direct", "2–4 wk", ""),
    ("E19", "Speaker 3 W 8 Ω + MEMS/ECM mic ×2", "Audio", "local", 1, 3, 2, "E", "", ""),
    ("E20", "UWB module (DW3000-class)", "Follow-me / localisation (topology)", "Qorvo partner", 1, 12, 9, "E", "", "Optional"),
    ("E21", "Head capacitive touch sensor", "Interaction", "local", 1, 1.2, 0.8, "E", "", ""),
    ("E22", "Fan 30×30 5 V PWM", "SoM cooling", "Sunon / local", 1, 2.5, 1.6, "E", "", ""),
    ("E23", "E-stop latching mushroom, 2NC, IP65", "Hardware stop (2 channels)", "IDEC / Schneider / CN", 1, 7, 4.5, "E", "", "EM-E04"),
    ("E24", "Main fuse 40 A + holder, XT60 genuine Amass", "Battery path", "Amass / Littelfuse", 1, 3, 2.2, "E", "", ""),
    ("E25", "Jetson Orin NX 16 GB (OPTIONAL SKU)", "Optional AI compute on RGMII", "NVIDIA / Seeed", 0, 1099, 999, "Q: $999 1KU (Jul-2026)", "8–12 wk", "Excluded from base build"),
]
ws_ele, ele_tot = sheet("Electrical", ele)

# ------------------------------------------------------------------ 5. harness
har = []
price = {"W01": (2.5, 1.8), "W02": (2.0, 1.5), "W03": (3.0, 2.2), "W04": (3.0, 2.2), "W05": (4.5, 3.2), "W06": (4.5, 3.2), "W07": (1.6, 1.1),
         "W08": (1.9, 1.3), "W09": (1.8, 1.2), "W10": (1.2, 0.8), "W11": (0.8, 0.5), "W12": (1.5, 1.0), "W13": (1.5, 1.0), "W14": (6.0, 4.5),
         "W15": (1.5, 1.0), "W16": (0.6, 0.4), "W17": (1.5, 1.0)}
for r in csv.DictReader(open(HAR, encoding="utf-8")):
    u1, u2 = price[r["id"]]
    har.append((r["id"], r["connectors"], r["function"] + f" | {r['wire']} | {r['length_m']} m", "Shenzhen harness house", int(r["qty"]), u1, u2,
                "E", "2–3 wk", "Genuine AMASS XT30(2+2) to match RobStride connector"))
ws_har, har_tot = sheet("Harness", har)

# ------------------------------------------------------------------ 6. assembly / test / packaging
asm = [
    ("T01", "Final assembly labour", "Mech + harness + electronics, 6 h @100 / 4 h @1k at $12/h", "CM (Shenzhen/Suzhou)", 1, 72, 48, "E", "", ""),
    ("T02", "Actuator calibration & zero setting", "21 joints, CAN-ID + zero + direction", "CM", 1, 10, 6, "E", "", ""),
    ("T03", "EOL test + 2 h burn-in walk test", "Fixture-based, logs uploaded", "CM", 1, 18, 10, "E", "", "Fixture NRE in NRE sheet"),
    ("T04", "Shell finishing / paint / pad print", "Cosmetic", "supplier", 1, 25, 10, "E", "", "MJF dyeing @100; IM texture @1k"),
    ("T05", "Packaging: foam-insert carton + accessories", "Ship-ready", "supplier", 1, 25, 16, "E", "", "Li-ion UN3481 labelling"),
    ("T06", "Warranty / RMA reserve (3%)", "Applied to material", "—", 1, 120, 95, "E", "", "Approx. 3% of robot BOM"),
]
ws_asm, asm_tot = sheet("Assembly-Test", asm)

# ------------------------------------------------------------------ 7. NRE
nre_cols = ["Item", "Description", "USD (estimate)", "Needed for", "Notes"]
nre = [
    ("N01", "Mechanical redesign: hip, knee, ankle, arm links + shells around RS00/RS10P/RS03 (≈ 10 engineer-weeks)", 30000, "EVT", "Starting point: eve_mini_cots_B.stp + interference report"),
    ("N02", "Main controller board design (schematic, 6L layout, SI on RGMII/USB3), 2 spins", 45000, "EVT/DVT", "EM-E01…E06"),
    ("N03", "Firmware: HPM5E31 CAN-FD RobStride driver, safety state machine, SoC link", 25000, "EVT", "RobStride SDK + MIT mode"),
    ("N04", "Injection-mould tooling, ~22 shells/covers (P20 steel, 100k shots)", 110000, "1k volume", "Use MJF/vacuum casting at 100 units"),
    ("N05", "CNC fixtures + EOL test fixture + harness boards", 12000, "PVT", ""),
    ("N06", "Certification: CE (RED/EMC/LVD/MD), FCC, UN38.3, IEC 62133-2, RoHS/REACH", 45000, "Launch", "Battery pack certs may come from pack vendor"),
    ("N07", "EVT/DVT prototype builds (10 robots × ~$4.2k)", 42000, "EVT/DVT", ""),
]
ws_nre = wb.create_sheet("NRE"); ws_nre.append(nre_cols)
for c in ws_nre[1]: c.font = HDR; c.fill = HFILL
for r in nre: ws_nre.append(list(r))
ws_nre.append([]); ws_nre.append(["", "TOTAL NRE", f"=SUM(C2:C{len(nre)+1})"])
ws_nre.cell(len(nre) + 3, 3).font = Font(bold=True)
for i, w in enumerate([6, 80, 16, 14, 50], 1): ws_nre.column_dimensions[get_column_letter(i)].width = w
for row in ws_nre.iter_rows(min_row=2):
    for c in row: c.alignment = Alignment(wrap_text=True, vertical="top")
    row[2].number_format = '#,##0'

# ------------------------------------------------------------------ 8. sources
src = [
    ("RobStride RS series spec book (CNY list prices, specs)", "RobStride/Product_Information/灵足时代RS系列产品规格介绍(2026.12.08).pdf"),
    ("RobStride manuals (CAN 2.0 1 Mbps / CAN-FD 5 Mbps, XT30(2+2), MIT mode)", "RobStride/Product_Information/Product Literature/"),
    ("RobStride power board / discharge module manuals", "…/Product Literature/powerBoard, dischargeModule"),
    ("Original actuator specs: BRIDGE paper Table 3 (JoyIn AI)", "https://arxiv.org/pdf/2609.03497"),
    ("HPM5E31IVK1 price", "https://www.lcsc.com/product-detail/C53262627.html"),
    ("ICM-42688-P", "https://www.lcsc.com/product-detail/C1850418.html"),
    ("TCAN1044VDRQ1", "https://www.lcsc.com/product-detail/CAN-ICs_Texas-Instruments-TCAN1044VDRQ1_C1852061.html"),
    ("AP6275P", "https://www.lcsc.com/product-detail/C2984107.html"),
    ("Orbbec Gemini 335L", "https://store.orbbec.com/products/gemini-335l"),
    ("Feetech STS3215", "https://www.waveshare.com/st3215-servo.htm"),
    ("Mixtile Core 3588E", "https://linuxgizmos.com/mixtile-opens-pre-orders-for-core-3588e-starting-at-109-00/"),
    ("Jetson Orin NX price change", "https://www.cnx-software.com/2026/07/22/"),
    ("Alibaba RS03 listing (reseller)", "https://www.alibaba.com/product-detail/ROBSTRIDE03-QDD-60N-m-Integrated-Joint_1601389519917.html"),
    ("Damiao 2025 selection handbook", "https://www.worldrobotconference.com/profile/robot/download/2025/06/30/ (DAMIAO 2025 handbook)"),
    ("Price legend", "Green cells = quoted (Q); yellow = engineering estimate (E). All USD; CNY at 7.10. Validate with RFQs before costing sign-off."),
]
ws_src = wb.create_sheet("Sources"); ws_src.append(["Item", "Source"])
for c in ws_src[1]: c.font = HDR; c.fill = HFILL
for r in src: ws_src.append(list(r))
ws_src.column_dimensions["A"].width = 70; ws_src.column_dimensions["B"].width = 120

# ------------------------------------------------------------------ 0. summary (first sheet)
ws = wb.active; ws.title = "Summary"
ws["A1"] = "Eve Mini — Commercial Production BOM (COTS actuator build, variant B: RS00 / RS10P / RS03)"; ws["A1"].font = Font(bold=True, size=14)
ws["A2"] = "Rev A — 2026-12-21 — PRELIMINARY. Basis: Zeroth Bridge hardware snapshot 2026-10-12 + RobStride CAN-FD actuators. Green = quoted, yellow = estimate."
ws.append([])
ws.append(["Category", "Sheet", "USD / robot @100", "USD / robot @1k", "Share @1k"])
for c in ws[4]: c.font = HDR; c.fill = HFILL
cats = [("Actuators (21 joints)", "Actuators", act_tot), ("Mechanical — make parts + adapters", "Mech-Make", mk_tot),
        ("Mechanical — buy parts / fasteners", "Mech-Buy", buy_tot), ("Electrical & electronics", "Electrical", ele_tot),
        ("Harness & connectors", "Harness", har_tot), ("Assembly, test, packaging, warranty", "Assembly-Test", asm_tot)]
r0 = 5
for i, (cname, sh, tr) in enumerate(cats):
    r = r0 + i
    ws.append([cname, sh, f"='{sh}'!H{tr}", f"='{sh}'!I{tr}", f"=D{r}/D{r0+len(cats)}"])
rt = r0 + len(cats)
ws.append(["TOTAL ex-works cost per robot", "", f"=SUM(C{r0}:C{rt-1})", f"=SUM(D{r0}:D{rt-1})", f"=SUM(E{r0}:E{rt-1})"])
for c in ws[rt]: c.font = Font(bold=True)
for r in range(r0, rt + 1):
    ws.cell(r, 3).number_format = '#,##0'; ws.cell(r, 4).number_format = '#,##0'; ws.cell(r, 5).number_format = '0.0%'
ws.append([])
ws.append(["NRE (one-off, see NRE sheet)", "NRE", "='NRE'!C%d" % (len(nre) + 3)]); ws.cell(rt + 2, 3).number_format = '#,##0'
ws.append(["NRE amortised per robot over first 1,000 units", "", f"=C{rt+2}/1000"]); ws.cell(rt + 3, 3).number_format = '#,##0'
ws.append([])
s = rep["summary"]
notes = [
    "KEY ENGINEERING FLAGS",
    f"• Actuator mass: JoyIn set {s['actuator_mass_orig_kg']} kg → RobStride set {s['actuator_mass_new_kg']} kg (+{round(s['actuator_mass_new_kg']-s['actuator_mass_orig_kg'],2)} kg). Robot ≈ 10 kg → ≈ 14.5 kg (production, no RS03 adapters).",
    "• Knee/hip-pitch peak-torque-to-mass falls from 5.5 to ≈ 4.1 N·m/kg (in line with commercial humanoids at ~4 N·m/kg), but verify gait / stand-up in OpenBridge-Simulation-Hub.",
    "• RS10P (25 N·m class) has 125 rpm no-load vs 174 rpm spec. Use RS06 (variant A) where ankle/hip speed matters.",
    "• Every actuator-carrying link needs modification (mechanical/reports/cots_B_interference.csv); hip + knee must be redesigned for RS03 (Ø98).",
    "• Base SKU excludes optional Jetson Orin NX (+$999).",
]
for n in notes: ws.append([n])
ws.cell(rt + 5, 1).font = Font(bold=True)
for i, w in enumerate([62, 16, 18, 18, 12], 1): ws.column_dimensions[get_column_letter(i)].width = w

wb.move_sheet("Summary", offset=-wb.index(wb["Summary"]))
wb.save(OUT)
print("saved", OUT)
