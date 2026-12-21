"""Eve Mini electrical design artefacts: block diagram, power tree, CAN-FD topology,
power-entry / CAN port schematics, and CSV tables (CAN node map, power budget, harness).
Usage: python electrical.py <out_dir>
"""
import sys, os, csv
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import schemdraw
schemdraw.use("matplotlib")
import schemdraw.elements as elm

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
C = dict(pwr="#d9480f", can="#1971c2", eth="#2f9e44", usb="#7048e8", misc="#495057", safety="#c92a2a")


def box(ax, x, y, w, h, title, sub="", fc="#f8f9fa", ec="#343a40", fs=9, bold=True):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=fc, ec=ec, lw=1.2))
    ax.text(x + w / 2, y + h - 0.18, title, ha="center", va="top", fontsize=fs, weight="bold" if bold else "normal")
    if sub:
        ax.text(x + w / 2, y + h - 0.5, sub, ha="center", va="top", fontsize=fs - 2.2, color="#343a40", linespacing=1.25)


def line(ax, pts, color, lw=1.6, label=None, ls="-", arrow=False, lx=None):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=color, lw=lw, ls=ls, solid_capstyle="round")
    if arrow:
        ax.annotate("", xy=pts[-1], xytext=pts[-2], arrowprops=dict(arrowstyle="-|>", color=color, lw=lw))
    if label:
        i = len(pts) // 2 - 1 if len(pts) > 2 else 0
        mx = (pts[i][0] + pts[i + 1][0]) / 2 if lx is None else lx
        my = (pts[i][1] + pts[i + 1][1]) / 2
        ax.text(mx, my + 0.1, label, fontsize=6.6, color=color, ha="center", va="bottom",
                bbox=dict(fc="white", ec="none", pad=0.4))


# --------------------------------------------------------------- 1. system block diagram
fig, ax = plt.subplots(figsize=(17, 11)); ax.set_xlim(0, 34); ax.set_ylim(0, 22); ax.axis("off")
ax.text(0.3, 21.6, "Eve Mini — System Block Diagram (COTS actuator build, rev A)", fontsize=15, weight="bold", va="top")
ax.text(0.3, 20.9, "Derived from Zeroth Bridge electrical-topology.pdf. Changes: RobStride CAN-FD actuators, COTS power board + regen clamp, RK3588 SoM on carrier, hard-wired E-stop.",
        fontsize=8.5, color="#495057", va="top")
box(ax, 0.5, 15.2, 4.2, 4.0, "BATTERY PACK", "12S1P Li-ion 21700\n(e.g. Molicel P45B)\n43.2 V nom / 50.4 V max\n4.5 Ah ≈ 194 Wh\nSmart BMS, 30 A cont.\nRS-485 + plug-detect", fc="#fff4e6")
box(ax, 5.8, 15.2, 4.4, 4.0, "MAIN SWITCH + E-STOP", "Latching E-stop (2NC)\nCh1 → power-board ESTOP\nCh2 → MCU GPIO (monitor)\nMain fuse 40 A\nXT60 battery connector", fc="#ffe3e3", ec=C["safety"])
box(ax, 11.3, 14.2, 5.2, 5.0, "POWER BOARD (COTS)", "RobStride POWERBOARD V1.3\n20–65 V in, precharge\n4× motor branches\n20 A rated / 40 A peak each\nper-branch E-stop + I/V sensing\n24 V 4 A / 12 V 2 A / 5 V 2 A aux\nCAN-managed (on CAN4)", fc="#fff4e6")
box(ax, 11.3, 11.6, 5.2, 2.1, "REGEN CLAMP (COTS)", "RobStride Discharge Module\n48 V mode: on 64 V / off 59 V\n+ 10 Ω 100 W Al-clad resistor", fc="#fff4e6")
box(ax, 18.0, 12.0, 7.4, 7.6, "MAIN CONTROLLER BOARD  (custom, 6-layer)", "", fc="#e7f5ff", ec=C["can"])
box(ax, 18.3, 15.6, 3.3, 3.3, "RT MCU", "HPM5E31IVK1\n480 MHz RISC-V\n4× CAN-FD\n500 Hz joint loop\nIMU ICM-45686 (SPI)\n24 MHz XTAL", fc="white", fs=8.5)
box(ax, 21.8, 15.6, 3.4, 3.3, "SoC SoM", "RK3588 (full) SoM\n16 GB LPDDR5\n128 GB eMMC\non B2B carrier\ne.g. Mixtile 3588E /\nFirefly Core-3588J", fc="white", fs=8.5)
box(ax, 18.3, 12.3, 3.3, 3.0, "POWER (on board)", "48→12 V buck 8 A\n12→5 V buck 5 A\n12→4 V (SoM)\n3V3 LDO / iso 5 V\nTVS 58 V, rev-pol", fc="white", fs=8.5)
box(ax, 21.8, 12.3, 3.4, 3.0, "I/O", "4× TCAN1044V + ESD\nISO RS-485 (BMS)\nUART half-duplex (grippers)\nCodec ES8311/ES7210 + PA\nMIPI-DSI LCD, USB3 ×2", fc="white", fs=8.5)
# limbs
limbs = [("LEFT ARM — CAN1", "4× RS00-CANFD\nshoulder P/R/Y, elbow\nIDs 0x11–0x14", 26.6, 17.6),
         ("RIGHT ARM — CAN2", "4× RS00-CANFD\nshoulder P/R/Y, elbow\nIDs 0x21–0x24", 26.6, 15.0),
         ("LEFT LEG + WAIST — CAN3", "2× RS03 (hip P, knee)\n5× RS10P (hip R/Y, ankle P/R, waist)\nIDs 0x31–0x37", 26.6, 12.4),
         ("RIGHT LEG — CAN4", "2× RS03 + 4× RS10P\n+ power board (0x7F)\nIDs 0x41–0x46", 26.6, 9.8)]
for t, s, x, y in limbs:
    box(ax, x, y, 6.8, 2.2, t, s, fc="#f3f0ff" if "ARM" in t else "#e6fcf5", fs=8.5)
# peripherals
periph = [("Orbbec Gemini 335L", "USB 3.0 Type-C", 18.0, 7.6), ("USB3 OTG Type-C", "service / data", 18.0, 5.9),
          ("3.5\" LCD 320×384", "MIPI-DSI + I²C touch", 21.6, 7.6), ("Mic ×2 / Speaker", "I²S codec + 3 W PA", 21.6, 5.9),
          ("Optional NX board", "Jetson Orin NX, RGMII\n+ POWER_EN, 12–19 V", 25.2, 7.6), ("Grippers ×2", "Feetech STS3215, 12 V\nhalf-duplex UART", 25.2, 5.9),
          ("Wi-Fi 6 / BT 5.x", "AP6275P (PCIe) or SoM", 18.0, 4.2), ("UWB / head touch", "UART / I²C", 21.6, 4.2),
          ("Fan", "PWM + tach", 25.2, 4.2), ("Debug", "UART2 + MCU SWD/JTAG", 28.8, 4.2)]
for t, s_, x, y in periph:
    box(ax, x, y, 3.4, 1.5, t, s_, fs=7.8)
# wiring — routing channels: y=11.2..10.3 (between main board and peripherals), x=17.0..17.7 (left of main board)
line(ax, [(4.7, 17.6), (5.8, 17.6)], C["pwr"], 3, "48 V")
line(ax, [(10.2, 17.6), (11.3, 17.6)], C["pwr"], 3, "48 V")
line(ax, [(13.9, 14.2), (13.9, 13.7)], C["pwr"], 2.5)
line(ax, [(16.5, 18.6), (18.0, 18.6)], C["pwr"], 2.2, "48 V aux")
line(ax, [(8.0, 15.2), (8.0, 14.6), (11.3, 14.6)], C["safety"], 1.4, "E-STOP ch1", ls="--")
line(ax, [(1.6, 15.2), (1.6, 9.9), (17.0, 9.9), (17.0, 12.6), (18.0, 12.6)], C["misc"], 1.2, "RS-485 (iso) + PLUG_DET", lx=9.5)
line(ax, [(9.0, 15.2), (9.0, 10.3), (16.8, 10.3), (16.8, 13.0), (18.0, 13.0)], C["safety"], 1.4, "E-STOP ch2 (monitor)", ls="--", lx=12.8)
for i, (_, _, x, y) in enumerate(limbs):
    yy = y + 1.1; yb = 11.75 - i * 0.22; xb = 17.25 + i * 0.12; xr = 25.75 + i * 0.12
    line(ax, [(16.5, 15.6 - i * 0.25), (xb, 15.6 - i * 0.25), (xb, yb), (xr, yb), (xr, yy - 0.4), (26.6, yy - 0.4)], C["pwr"], 1.8)
    line(ax, [(25.4, 18.9 - i * 0.55), (26.2 - i * 0.08, 18.9 - i * 0.55), (26.2 - i * 0.08, yy + 0.4), (26.6, yy + 0.4)], C["can"], 1.4)
ax.text(17.2, 11.85, "4 motor branches (power board → limbs)", fontsize=7, color=C["pwr"], ha="left")
ax.text(26.6, 20.1, "CAN-FD 1 / 5 Mbps (MCAN1–4)", fontsize=7.5, color=C["can"], ha="left")
for x in (19.7, 23.3):
    line(ax, [(x, 12.0), (x, 9.1)], C["usb"], 1.2)
line(ax, [(24.9, 12.0), (24.9, 8.35), (25.2, 8.35)], C["eth"], 1.4)
ax.text(24.95, 9.4, "RGMII", fontsize=7, color=C["eth"])
handles = [plt.Line2D([], [], color=c, lw=2.5, ls="--" if k == "Safety" else "-") for k, c in (("48 V power", C["pwr"]), ("CAN-FD", C["can"]), ("Ethernet", C["eth"]), ("USB / MIPI / I²S", C["usb"]), ("Safety", C["safety"]), ("Low-speed", C["misc"]))]
ax.legend(handles, ["48 V power", "CAN-FD", "Ethernet (RGMII)", "USB / MIPI / I²S", "Safety (hard-wired)", "Low-speed / BMS"], loc="lower left", fontsize=8.5, frameon=False, ncol=3, bbox_to_anchor=(0.01, 0.0))
box(ax, 0.5, 2.6, 15.8, 6.8, "KEY DESIGN DECISIONS", "", fc="white", fs=9)
ax.text(0.8, 8.8, "1. Actuators: RobStride CAN-FD SKUs (5 Mbps data). Host loop 500 Hz: leg buses ≈ 44–51% load\n    (CAN 2.0 at 1 Mbps would be 95%). Joint PD (MIT mode) runs inside each actuator; arm buses can run 1 kHz (58%).\n"
        "2. Power: COTS power board gives precharge, 4 fused/sensed branches, E-stop, aux rails, so no custom 48 V power stage is needed.\n"
        "3. Regen: discharge module clamps bus < 64 V when BMS charge-FET opens (full pack / fault).\n"
        "4. Compute: RK3588 SoM replaces chip-down RK3588 + LPDDR5 (removes 10–12-layer HDI board).\n"
        "5. Safety: hardware Cat-0 stop (motor branches cut by power board) + MCU monitor;\n    software torque-off over CAN within 1 ms; motors default to damping on CAN loss.\n"
        "6. HPM5E31 has exactly 4 CAN-FD, so there is no spare bus. Power board shares CAN4, polled at 10 Hz.",
        fontsize=7.8, va="top", linespacing=1.45)
fig.savefig(os.path.join(OUT, "EM-E01_system_block_diagram.png"), dpi=130, bbox_inches="tight"); fig.savefig(os.path.join(OUT, "EM-E01_system_block_diagram.pdf"), bbox_inches="tight"); plt.close(fig)

# --------------------------------------------------------------- 2. power budget + tree
loads = [
    # name, qty, rail, standby W, walking avg W, peak W (each)
    ("RS00-CANFD arm actuator", 8, "48 V motor (CAN1/2 branches)", 0.9, 4, 120),
    ("RS10P-CANFD actuator (hip R/Y, ankle, waist)", 9, "48 V motor (CAN3/4 branches)", 0.9, 12, 300),
    ("RS03-CANFD actuator (hip P, knee)", 4, "48 V motor (CAN3/4 branches)", 0.9, 30, 650),
    ("RK3588 SoM + carrier I/O", 1, "12 V → 4 V/5 V (main board)", 4, 12, 22),
    ("HPM5E31 MCU, IMU, CAN, RS-485", 1, "12 V → 5 V/3V3", 1.0, 1.5, 2.5),
    ("Orbbec Gemini 335L", 1, "5 V USB (from SoM carrier)", 0, 2.5, 3.5),
    ("3.5\" LCD + backlight", 1, "5 V / 3V3", 0.3, 0.8, 1.2),
    ("Audio codec + 3 W PA + speaker", 1, "5 V", 0.1, 0.5, 3.5),
    ("Wi-Fi 6 / BT module", 1, "3V3", 0.2, 1.2, 2.5),
    ("Feetech STS3215 gripper servo", 2, "12 V (power board aux)", 0.2, 2, 30),
    ("Fan", 1, "5 V", 0, 0.5, 1.0),
    ("Power board + discharge module quiescent", 1, "48 V", 1.0, 1.0, 1.0),
    ("Optional Jetson Orin NX 16GB (not fitted in base SKU)", 0, "12–19 V", 0, 15, 25),
]
batt_wh, eff_dc = 194.0, 0.9
rows = []
tot = dict(standby=0, walk=0, peak=0)
for n, q, rail, sb, wa, pk in loads:
    rows.append([n, q, rail, sb, wa, pk, round(q * sb, 1), round(q * wa, 1), round(q * pk, 1)])
    tot["standby"] += q * sb; tot["walk"] += q * wa; tot["peak"] += q * pk
with open(os.path.join(OUT, "EM-E02_power_budget.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["load", "qty", "rail", "standby_W_each", "walking_avg_W_each", "peak_W_each", "standby_W_total", "walking_W_total", "peak_W_total(non-coincident)"])
    w.writerows(rows)
    w.writerow([]); w.writerow(["TOTAL", "", "", "", "", "", round(tot["standby"], 1), round(tot["walk"], 1), round(tot["peak"], 1)])
    w.writerow(["Battery usable energy (Wh, 90% DoD)", round(batt_wh * eff_dc, 1)])
    w.writerow(["Runtime standing/idle (h)", round(batt_wh * eff_dc / tot["standby"], 2)])
    w.writerow(["Runtime continuous walking (min)", round(batt_wh * eff_dc / tot["walk"] * 60, 0)])
    w.writerow(["Peak bus current if 30% of peak coincident (A @ 43.2 V)", round(0.3 * tot["peak"] / 43.2, 1)])
    w.writerow(["NOTE", "Per-joint averages are engineering estimates for a 12–14 kg humanoid walking at 0.5 m/s. Validate with OpenBridge-Simulation-Hub torque/velocity logs."])
POWER = dict(tot=tot, walk_min=round(batt_wh * eff_dc / tot["walk"] * 60), idle_h=round(batt_wh * eff_dc / tot["standby"], 1), peak_a=round(0.3 * tot["peak"] / 43.2, 1))

fig, ax = plt.subplots(figsize=(16, 9)); ax.set_xlim(0, 32); ax.set_ylim(0, 18); ax.axis("off")
ax.text(0.3, 17.7, "Eve Mini — Power Distribution Tree", fontsize=15, weight="bold", va="top")
box(ax, 0.5, 11.5, 4.2, 3.6, "Battery 12S1P", "36.0–50.4 V\nBMS 30 A cont / 60 A 10 s\nUN38.3, IEC 62133-2", fc="#fff4e6")
box(ax, 5.6, 11.8, 3.6, 3.0, "Fuse 40 A + E-stop", "ATO/MIDI 40 A\nlatching mushroom 2NC\nXT60 / 12 AWG", fc="#ffe3e3", ec=C["safety"])
box(ax, 10.2, 10.8, 4.6, 5.0, "Power board", "precharge 5 Ω/50 W\nTVS + OV 65 V / UV 20 V\nbranch SW 20 A / 40 A pk\n80 A/30 ms SW OCP\n100 A/1 ms HW OCP", fc="#fff4e6")
box(ax, 10.2, 7.4, 4.6, 2.6, "Discharge module", "clamp 64 V on / 59 V off\n10 Ω 100 W resistor\n(30 A cont, 200 A/100 ms)", fc="#fff4e6")
br = [("Branch 1 → CAN1 left arm", "4× RS00 | 18 AWG | XT30(2+2) daisy chain\nwalk ≈ 16 W, peak ≈ 10 A, fuse 15 A"),
      ("Branch 2 → CAN2 right arm", "4× RS00 | 18 AWG | XT30(2+2) daisy chain\nwalk ≈ 16 W, peak ≈ 10 A, fuse 15 A"),
      ("Branch 3 → CAN3 left leg + waist", "2× RS03 + 5× RS10P | 14 AWG trunk\nwalk ≈ 120 W, peak ≈ 35 A (pk lim 40 A)"),
      ("Branch 4 → CAN4 right leg", "2× RS03 + 4× RS10P | 14 AWG trunk\nwalk ≈ 108 W, peak ≈ 33 A (pk lim 40 A)")]
for i, (t, s) in enumerate(br):
    y = 14.6 - i * 2.35
    box(ax, 17.0, y, 7.8, 2.0, t, s, fc="#e6fcf5", fs=8.5)
    line(ax, [(14.8, 13.3), (16.0, 13.3), (16.0, y + 1.0), (17.0, y + 1.0)], C["pwr"], 2.0)
box(ax, 17.0, 3.2, 7.8, 2.4, "Main controller board", "48 V → 12 V 8 A buck (MP9931-class)\n12 V → 4.0 V SoM, 5 V 5 A, 3V3 LDO\nisolated 5 V for RS-485 (MIE1W0505)", fc="#e7f5ff", ec=C["can"])
line(ax, [(14.8, 11.4), (15.6, 11.4), (15.6, 4.4), (17.0, 4.4)], C["pwr"], 2.0, "48 V (aux)", lx=15.6)
box(ax, 26.0, 5.4, 5.6, 1.3, "RK3588 SoM", "4.0 V ≈ 12 W avg / 22 W pk", fs=8)
box(ax, 26.0, 3.8, 5.6, 1.3, "MCU / IMU / CAN / LCD / audio", "5 V, 3V3 ≈ 4 W", fs=8)
box(ax, 26.0, 2.2, 5.6, 1.3, "Gemini 335L, USB OTG", "5 V USB ≈ 3 W", fs=8)
box(ax, 26.0, 0.6, 5.6, 1.3, "Grippers 2× STS3215, fan", "12 V aux (power board) ≤ 2 A", fs=8)
for y in (6.05, 4.45, 2.85):
    line(ax, [(24.8, 4.4), (25.4, 4.4), (25.4, y), (26.0, y)], C["pwr"], 1.4)
line(ax, [(14.8, 11.0), (15.3, 11.0), (15.3, 1.25), (26.0, 1.25)], C["pwr"], 1.4)
ax.text(20.5, 1.35, "12 V aux 2 A (power board)", fontsize=7, color=C["pwr"], ha="center")
line(ax, [(4.7, 13.3), (5.6, 13.3)], C["pwr"], 3); line(ax, [(9.2, 13.3), (10.2, 13.3)], C["pwr"], 3, "12 AWG")
line(ax, [(12.5, 10.8), (12.5, 10.0)], C["pwr"], 2.5)
ax.text(0.5, 9.8, f"Budget (estimates, see EM-E02_power_budget.csv):\n"
        f"  idle / standing  ≈ {tot['standby']:.0f} W  →  ≈ {POWER['idle_h']} h\n"
        f"  walking avg      ≈ {tot['walk']:.0f} W  →  ≈ {POWER['walk_min']} min\n"
        f"  bus peak (30% coincidence) ≈ {POWER['peak_a']} A\n"
        f"  usable energy    ≈ {batt_wh*eff_dc:.0f} Wh (12S1P 4.5 Ah)", fontsize=9.5, va="top", family="monospace")
fig.savefig(os.path.join(OUT, "EM-E02_power_tree.png"), dpi=130, bbox_inches="tight"); fig.savefig(os.path.join(OUT, "EM-E02_power_tree.pdf"), bbox_inches="tight"); plt.close(fig)

# --------------------------------------------------------------- 3. CAN node map + bus load
nodes = []
def add(bus, cid, joint, model, sku):
    nodes.append(dict(bus=bus, can_id=f"0x{cid:02X}", joint=joint, model=model, sku=sku))
for b, side, base in ((1, "left", 0x10), (2, "right", 0x20)):
    for i, j in enumerate(["shoulder_pitch", "shoulder_roll", "shoulder_yaw", "elbow_pitch"]):
        add(f"CAN{b}", base + 1 + i, f"{side}_{j}", "RS00", "RS00-CANFD")
for b, side, base in ((3, "left", 0x30), (4, "right", 0x40)):
    for i, (j, m) in enumerate([("hip_pitch", "RS03"), ("hip_roll", "RS10P"), ("hip_yaw", "RS10P"), ("knee_pitch", "RS03"), ("ankle_pitch", "RS10P"), ("ankle_roll", "RS10P")]):
        add(f"CAN{b}", base + 1 + i, f"{side}_{j}", m, m + "-CANFD")
add("CAN3", 0x37, "waist_yaw", "RS10P", "RS10P-CANFD")
add("CAN4", 0x7F, "power_board", "POWERBOARD", "RobStride POWERBOARD V1.3")
# bus load: CAN-FD, 29-bit ID, 8-byte payload, nominal 1 Mbps / data 5 Mbps
arb_bits, data_bits = 1 + 29 + 3 + 6 + 3, (8 * 8) + 21 + 4 + 2  # approx. incl. stuff margin
t_frame_fd = arb_bits / 1e6 + data_bits / 5e6 + 12 / 1e6
t_frame_20 = 135 / 1e6
with open(os.path.join(OUT, "EM-E03_can_node_map.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["bus", "can_id", "joint", "model", "sku"]); w.writeheader(); w.writerows(nodes)
loadrows = []
for bus in ("CAN1", "CAN2", "CAN3", "CAN4"):
    n = sum(1 for x in nodes if x["bus"] == bus and x["model"] != "POWERBOARD")
    extra = 2 * 10 * (1 if bus == "CAN4" else 0)  # power board polled at 10 Hz
    for hz in (500, 1000):
        loadrows.append((bus, n, hz, round(100 * (n * 2 * hz + extra) * t_frame_fd, 1), round(100 * (n * 2 * hz + extra) * t_frame_20, 1)))
with open(os.path.join(OUT, "EM-E03_can_bus_load.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["bus", "nodes", "loop_Hz", "load_%_CANFD_1M/5M", "load_%_CAN2.0_1M"]); w.writerows(loadrows)
    w.writerow([]); w.writerow(["assumes 1 command + 1 feedback frame per actuator per cycle, 29-bit ID, 8-byte payload, ~72 us per CAN-FD frame; power board polled at 10 Hz. Keep sustained load < 70%."])

fig, ax = plt.subplots(figsize=(16, 9.2)); ax.set_xlim(0, 32); ax.set_ylim(-0.6, 17); ax.axis("off")
ax.text(0.3, 16.7, "Eve Mini — CAN-FD Topology & Node IDs (1 Mbps arbitration / 5 Mbps data, 29-bit ext. ID)", fontsize=14, weight="bold", va="top")
box(ax, 0.5, 6.0, 5.0, 6.0, "HPM5E31 MCU", "MCAN1..MCAN4\nTCAN1044V ×4\nPESD2CANFD ESD\nsplit 2×60 Ω + 4.7 nF\ntermination at MCU end", fc="#e7f5ff", ec=C["can"])
for i, bus in enumerate(("CAN1", "CAN2", "CAN3", "CAN4")):
    y = 14.6 - i * 3.0
    bn = [x for x in nodes if x["bus"] == bus]
    line(ax, [(5.5, 11.0 - i * 1.3), (6.2 + i * 0.15, 11.0 - i * 1.3), (6.2 + i * 0.15, y), (7.6, y)], C["can"], 2)
    ax.text(6.7, y + 0.25, bus, fontsize=9, color=C["can"], weight="bold")
    for j, nd in enumerate(bn):
        x = 7.6 + j * 3.4
        fc = {"RS00": "#f3f0ff", "RS10P": "#e6fcf5", "RS03": "#fff0f6"}.get(nd["model"], "#fff4e6")
        box(ax, x, y - 0.9, 3.1, 1.8, nd["can_id"] + "  " + nd["model"], nd["joint"].replace("_", " "), fc=fc, fs=8)
        if j: line(ax, [(x - 0.3, y), (x, y)], C["can"], 2)
    xe = 7.6 + len(bn) * 3.4 - 0.3
    ax.text(xe + 0.1, y, "120 Ω\n(DIP on last node)", fontsize=6.8, va="center", color=C["can"])
    ld = [r for r in loadrows if r[0] == bus and r[2] == 500][0]; l1 = [r for r in loadrows if r[0] == bus and r[2] == 1000][0]
    ax.text(0.5, 3.4 - i * 0.5, f"{bus}: {ld[1]} actuators | 500 Hz → CAN-FD {ld[3]:5.1f}% (CAN 2.0: {ld[4]:5.1f}%) | 1 kHz → CAN-FD {l1[3]:5.1f}%", fontsize=9, family="monospace")
ax.text(0.5, 1.2, "Stub length ≤ 0.3 m inside each actuator chain (XT30(2+2) power+CAN daisy chain). Twisted pair 120 Ω, shield drain at MCU end only.\n"
        "IDs: 0x1n left arm, 0x2n right arm, 0x3n left leg + waist, 0x4n right leg, 0x7F power board. Host ID 0xFD.", fontsize=8.5, va="top")
fig.savefig(os.path.join(OUT, "EM-E03_can_topology.png"), dpi=130, bbox_inches="tight"); fig.savefig(os.path.join(OUT, "EM-E03_can_topology.pdf"), bbox_inches="tight"); plt.close(fig)

# --------------------------------------------------------------- 4. schematics (schemdraw)
def save(d, name):
    d.save(os.path.join(OUT, name + ".svg")); d.save(os.path.join(OUT, name + ".png"), dpi=140)

RED = "#c92a2a"
# E04: power entry / E-stop / reverse-polarity / TVS / 48->12 V buck (main-board input)
with schemdraw.Drawing(show=False) as d:
    d.config(fontsize=10, unit=2.4)
    d += elm.Label().at((0, 8.4)).label("EM-E04  Power entry, E-stop, protection and 48 V → 12 V  (rev A, preliminary)", fontsize=13, halign="left")
    d += elm.Label().at((0, 7.8)).label("Motor branches are switched by the COTS power board; this sheet covers the battery path and the main-board input.", fontsize=9, halign="left")
    bat = d.add(elm.BatteryCell().up().at((0, 0)).length(2))
    d += elm.Label().at((-0.6, 1.0)).label("BT1  12S1P\n36–50.4 V\nBMS inside", halign="right", fontsize=9)
    d += elm.Ground().at(bat.start)
    d += elm.Line().up(1).at(bat.end)
    d += elm.Line().right(1)
    d += elm.Fuse().right().label("F1  40 A", loc="top")
    d += elm.Switch(nc=True).right().label("S1a  E-STOP\n(NC, latching)", loc="top")
    d += elm.Line().right(1.0); d += (N48 := elm.Dot())
    d += elm.Line().right(5.5).label("48 V_BUS → power board IN (precharge, 4 motor branches)", loc="top", fontsize=9)
    d += elm.Arrow().right(0.6)
    # E-stop monitor channel (second contact, galvanically separate in the switch)
    d += elm.Line().up(2.2).at(N48.center).color(RED)
    d += elm.Switch(nc=True).right().color(RED).label("S1b  E-STOP ch2 (NC)", loc="top")
    d += elm.Resistor().right().color(RED).label("R3 47 k 0.25 W", loc="bottom")
    d += elm.LED().right().color(RED).label("U3 opto (input LED)", loc="top")
    d += elm.Line().right(0.6).color(RED); d += elm.Ground().color(RED)
    d += elm.Label().at((16.6, 5.0)).label("U3 output: open-collector → MCU GPIO ESTOP_MON\n(3V3 pull-up; LOW = E-stop pressed or wire broken)", fontsize=9, halign="left", color=RED)
    # main-board input path
    d += elm.Line().down(2.4).at(N48.center)
    d += elm.Diode().right().label("Q1/U2  ideal diode\nLM74700 + 80 V FET", loc="top")
    d += (N1 := elm.Dot())
    d += elm.Line().right(2.6); d += (N2 := elm.Dot())
    d += elm.Line().right(2.6); d += (N3 := elm.Dot())
    d += elm.Line().right(1.6)
    d += (U1 := elm.Ic(pins=[elm.IcPin(name="VIN", side="left", slot="1/2"), elm.IcPin(name="EN", side="left", slot="2/2"),
                             elm.IcPin(name="SW", side="right", slot="1/2"), elm.IcPin(name="FB", side="right", slot="2/2"),
                             elm.IcPin(name="GND", side="bottom")], size=(2.4, 2.0), pinspacing=1.0).anchor("VIN")
          .label("U1  48→12 V\n8 A sync buck\n(MP9931-class)", loc="top", fontsize=9))
    d += elm.Zener().down(2).at(N1.center).reverse(); d += elm.Ground()
    d += elm.Label().at((N1.center[0] - 0.4, N1.center[1] - 1.0)).label("D2 TVS\nSMCJ54A", halign="right", fontsize=9)
    d += elm.Capacitor().down(2).at(N2.center); d += elm.Ground()
    d += elm.Label().at((N2.center[0] - 0.4, N2.center[1] - 1.0)).label("C1 2×100 µF\n63 V", halign="right", fontsize=9)
    d += elm.Resistor().down(1.6).at(N3.center); d += (NU := elm.Dot())
    d += elm.Resistor().down(1.6); d += elm.Ground()
    d += elm.Label().at((N3.center[0] - 0.4, N3.center[1] - 1.6)).label("R1/R2\nUVLO ≈ 34 V", halign="right", fontsize=9)
    d += elm.Wire("-|").at(NU.center).to((U1.EN[0] - 0.6, U1.EN[1]))
    d += elm.Line().right(0.6)
    d += elm.Ground().at(U1.GND)
    d += elm.Inductor().right(2.2).at(U1.SW).label("L1 10 µH", loc="top")
    d += (N12 := elm.Dot())
    d += elm.Capacitor().down(2); d += elm.Ground()
    d += elm.Label().at((N12.center[0] + 0.4, N12.center[1] - 1.0)).label("C2 4×22 µF\n25 V", halign="left", fontsize=9)
    d += elm.Line().right(2.6).at(N12.center)
    d += elm.Label().label("+12 V_SYS → 4 V SoM buck,\n5 V buck, LCD, codec", loc="right", halign="left", fontsize=9)
    d += elm.Line().right(0.9).at(U1.FB).label("FB divider", loc="right", fontsize=8)
    save(d, "EM-E04_power_entry_schematic")

# E05: CAN-FD port with split termination and ESD
with schemdraw.Drawing(show=False) as d:
    d.config(fontsize=10, unit=2.2)
    d += elm.Label().at((-4, 6.6)).label("EM-E05  CAN-FD port, ×4 (one per limb bus)  (rev A, preliminary)", fontsize=13, halign="left")
    ic = d.add(elm.Ic(pins=[elm.IcPin(name="TXD", side="left", slot="1/4"), elm.IcPin(name="RXD", side="left", slot="2/4"),
                            elm.IcPin(name="VIO", side="left", slot="3/4"), elm.IcPin(name="STB", side="left", slot="4/4"),
                            elm.IcPin(name="CANL", side="right", slot="1/2"), elm.IcPin(name="CANH", side="right", slot="2/2"),
                            elm.IcPin(name="VCC", side="top"), elm.IcPin(name="GND", side="bottom")], size=(3.0, 3.2), pinspacing=0.7)
              .label("U_CANx  TCAN1044VDRBRQ1", loc="top", ofst=(0, 1.2)).at((0, 0)))
    for pin, lab in (("TXD", "MCANx_TXD"), ("RXD", "MCANx_RXD"), ("VIO", "+3V3"), ("STB", "CANx_STB (GPIO, low = normal)")):
        d += elm.Line().left(1.2).at(getattr(ic, pin)).label(lab, loc="left", fontsize=9)
    d += elm.Line().up(0.8).at(ic.VCC).label("+5 V (100 nF to GND)", loc="right", fontsize=9)
    d += elm.Ground().at(ic.GND)
    yH = ic.CANH[1]; yL = yH - 3.2
    d += elm.Line().right(1.0).at(ic.CANH); d += (H1 := elm.Dot())
    d += elm.Line().right(3.0); d += (H2 := elm.Dot())
    d += elm.Line().right(3.0); d += (H3 := elm.Dot())
    d += elm.Line().right(1.8); d += elm.Label().label("CANH → limb harness\n(XT30(2+2) / JST-GH)", loc="right", halign="left", fontsize=9)
    d += elm.Line().right(0.5).at(ic.CANL); d += elm.Line().down(ic.CANL[1] - yL)
    d += elm.Line().right(0.5); d += (L1 := elm.Dot())
    d += elm.Line().right(3.0); d += (L2 := elm.Dot())
    d += elm.Line().right(3.0); d += (L3 := elm.Dot())
    d += elm.Line().right(1.8); d += elm.Label().label("CANL", loc="right", halign="left", fontsize=9)
    # split termination between rails
    d += elm.Resistor().down((yH - yL) / 2).at(H2.center).label("R1 60.4 Ω 1%", loc="bottom", ofst=(0.3, 0)); d += (M := elm.Dot())
    d += elm.Resistor().down((yH - yL) / 2).label("R2 60.4 Ω 1%", loc="bottom", ofst=(0.3, 0))
    d += elm.Line().left(1.4).at(M.center)
    d += elm.Capacitor().down(1.0).at((M.center[0] - 1.4, M.center[1])).label("C1 4.7 nF", loc="bottom", ofst=(-0.2, 0)); d += elm.Ground()
    d += elm.Label().at((H2.center[0], yH + 0.8)).label("split termination (fit at MCU end;\nfar end = 120 Ω DIP on last actuator)", fontsize=8)
    # ESD: one TVS per line to GND (dual device PESD2CANFD24)
    d += elm.Zener().down(1.0).at(H3.center).reverse(); d += elm.Ground()
    d += elm.Zener().down(1.0).at(L3.center).reverse(); d += elm.Ground()
    d += elm.Label().at((H3.center[0] + 0.5, yH - 0.6)).label("D1a", halign="left", fontsize=9)
    d += elm.Label().at((L3.center[0] + 0.5, yL - 0.6)).label("D1b  (PESD2CANFD24, dual TVS)", halign="left", fontsize=9)
    d += elm.Label().at((H1.center[0], yH + 0.8)).label("L_CM (opt.)\nACT1210-510", fontsize=8)
    save(d, "EM-E05_canfd_port_schematic")

# --------------------------------------------------------------- 5. harness / connector list
harness = [
    ("W01", "Battery → main switch", "XT60 (AMASS XT60H-M/F)", "12 AWG silicone 2C", 0.25, 1),
    ("W02", "Main switch/fuse → power board IN", "XT60 / ring M4", "12 AWG silicone 2C", 0.20, 1),
    ("W03", "Power board BR1 → left-arm chain head", "XT30(2+2)PB-M / XT30(2+2)-F", "18 AWG 2C + 26 AWG TP 120 Ω", 0.45, 1),
    ("W04", "Power board BR2 → right-arm chain head", "XT30(2+2)", "18 AWG 2C + 26 AWG TP 120 Ω", 0.45, 1),
    ("W05", "Power board BR3 → left leg chain + waist", "XT30(2+2) (RS10P) / XT30(2+2) (RS03)", "14 AWG 2C trunk + 26 AWG TP", 0.60, 1),
    ("W06", "Power board BR4 → right leg chain", "XT30(2+2)", "14 AWG 2C trunk + 26 AWG TP", 0.60, 1),
    ("W07", "Actuator-to-actuator jumpers (arm)", "XT30(2+2) M/F", "18 AWG + 26 AWG TP", 0.15, 6),
    ("W08", "Actuator-to-actuator jumpers (leg)", "XT30(2+2) M/F", "16 AWG + 26 AWG TP", 0.18, 10),
    ("W09", "CAN trunk MCU → power-board side (4 buses)", "JST-GH 4P / Molex Micro-Fit", "26 AWG TP shielded", 0.35, 4),
    ("W10", "Battery BMS RS-485 + PLUG_DET → main board", "JST-GH 4P", "26 AWG TP + 1", 0.30, 1),
    ("W11", "E-stop ch2 monitor → main board", "JST-GH 2P", "24 AWG 2C", 0.30, 1),
    ("W12", "Power board 12 V aux → main board / grippers", "XT30 / Micro-Fit 2P", "18 AWG 2C", 0.40, 1),
    ("W13", "Gripper servo bus (STS3215 ×2, 12 V + UART)", "Feetech 3P (Molex 5264)", "22 AWG 3C", 0.55, 2),
    ("W14", "Gemini 335L USB3", "USB-C locking (screw) cable", "USB 3.2 Gen1 cable", 0.25, 1),
    ("W15", "LCD MIPI-DSI", "FPC 0.5 mm 30P", "FPC", 0.12, 1),
    ("W16", "Speaker / mics", "JST-SH", "28 AWG", 0.25, 3),
    ("W17", "Discharge module ↔ bus + resistor", "XT30 / ring", "14 AWG silicone", 0.20, 2),
]
with open(os.path.join(OUT, "EM-E06_harness_list.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["id", "function", "connectors", "wire", "length_m", "qty"]); w.writerows(harness)
print("POWER", POWER)
