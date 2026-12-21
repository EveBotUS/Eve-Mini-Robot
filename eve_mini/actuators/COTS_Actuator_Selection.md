# Eve Mini: COTS Actuator Selection

Rev A · 2026-12-21 · Preliminary, for engineering and procurement review

This report covers commercial off-the-shelf (COTS) replacements for the three Zeroth Bridge joint actuators. They were matched on voltage, network protocol, rated load, peak load, outline and mounting dimensions.

---

## 1. Summary

- **The original actuators cannot be bought.** All three classes are in-house modules made by JoyIn (乐享科技, the parent of Zeroth / 元点). The CAD names them `JOINT_JOYIN_10NM_0710`, `_25NM_711` and `_55NM_712`. The vendor has no datasheet, price list or Alibaba/1688 listing.
- **No COTS actuator matches all six criteria.** Every candidate found meets voltage, protocol, rated torque and peak torque. None matches JoyIn's outline at the same torque. The JoyIn modules are about 2× lighter per N·m than any 48 V CAN actuator on the market.
- **Recommended set (variant B): RobStride, one vendor, all CAN-FD.**

  | Original class | Joints (qty) | COTS replacement | Why |
  |---|---|---|---|
  | 10 N·m | shoulder P/R/Y, elbow (8) | **RS00-CANFD** | Meets every electrical and torque spec |
  | 25 N·m | waist yaw, hip roll/yaw, ankle P/R (9) | **RS10P-CANFD** | Same Ø57 frame and bolt circle as the original; only shortfall is speed |
  | 55 N·m | hip pitch, knee (4) | **RS03-CANFD** | Meets every electrical, torque and speed spec |

  - Alternative variant A uses **RS06** for the 25 N·m class, for cases where the 174 rpm joint-speed spec is mandatory.
- **Cost:** 21 actuators come to **$2,325 per robot at CNY list price**. RobStride's official list price is below every Alibaba reseller price found, so buy direct.
- **Main risks:**
  1. The actuator set gets heavier: 6.43 kg → 10.49 kg, so the robot goes from about 10 kg to about 14.5 kg.
  2. The RS10P speed is 125 rpm against a 174 rpm spec.
  3. Every actuator-carrying link must be modified. The hip and knee must be redesigned for the Ø98 RS03.

---

## 2. Original actuators (reference)

Sources: BRIDGE paper (arXiv 2609.03497, Table 3, JoyIn AI); dimensions and bolt patterns measured from `assembly/eve_bot_mini_3_0.stp` with OpenCascade (`tools/holes.py`, `tools/faces.py`); electrical topology PDF.

| | **10 N·m class** | **25 N·m class** | **55 N·m class** |
|---|---|---|---|
| Joints | L/R shoulder pitch, roll, yaw, elbow (8) | waist yaw, L/R hip roll, hip yaw, ankle pitch, ankle roll (9) | L/R hip pitch, knee (4) |
| Bus voltage | 48 V class (12S Li-ion, 36–50.4 V) | same | same |
| Protocol | CAN (rate and frame format not published); driver board JM40-CAN-PCB-T3 | CAN; JM57-CAN-PCB-T1 | CAN; JM57-CAN-PCB-T1 |
| Power/CAN connector | AMASS XT30(2+2) | XT30(2+2) | XT30(2+2) |
| Rated torque | 3.75 N·m | 7 N·m | 15 N·m |
| Peak torque | 10 N·m | 25 N·m | 55 N·m |
| Speed rated / peak | 120 / 235 rpm | 120 / 174 rpm (README: 170) | 120 / 174 rpm (README: 180) |
| Mass | 168 g | 365 g | 450 g |
| Body outline (CAD) | Ø40 × 43 mm (Ø47 with flats; ears to 55 mm) | Ø57 × 51 mm | Ø57 × 58 mm |
| Housing bolt pattern (CAD) | 8× M3 on PCD 42 at 35/55/125/145/215/235/305/325° | 12× Ø3.2 thru on PCD 52 | 12× Ø3.1 thru on PCD 53 at 15° + 30°·k |
| Output bolt pattern (CAD) | 3× M3 + 3× Ø3 dowel on PCD 19 | 6× M3 on PCD 24 | 8× M3 on PCD 24 (+ 8× PCD 15) |
| Output face | +Z of module (arm) | −Y (output and housing flange on same face) | −Y |

---

## 3. Requirements and how they were scored

A candidate passes when it meets all of the following:

- **Voltage:** native 48 V (runs on 36–50.4 V).
- **Protocol:** CAN 2.0 or CAN-FD.
- **Torque:** rated and peak torque at or above the original.
- **Speed:** no-load speed at or above the original peak speed.
- **Outline and mounting:** within ±10% of the original diameter and length, with a compatible bolt pattern.

---

## 4. Candidate survey

Sources:
- **RobStride:** the vendor spec book and manuals in `RobStride/Product_Information/`.
- **Other vendors:** official sites and handbooks (Damiao 2025 selection handbook, CubeMars, MyActuator).
- **Alibaba:** search-result snippets only. Alibaba product pages returned CAPTCHA to automated access, so treat these figures as unverified.

Prices are single-unit unless noted.

### 4.1 10 N·m class (8 per robot)

| Model | V | Bus | Rated / peak N·m | No-load rpm | Ø × L mm | Mass g | Price | Verdict |
|---|---|---|---|---|---|---|---|---|
| **RobStride RS00** | 48 (15–60) | CAN 2.0 1 Mbps or CAN-FD 5 Mbps, MIT mode | 6 / 17 (2026 rev; earlier rev 5 / 14) | 315 | 57 × 52 | 330 | CNY 598 (~$84) | **Selected.** Passes every check except outline and mass |
| RobStride RS05 / EL05 | 48 | CAN | 1.8 / 5.5–6 | 430–480 | 46 × 47 | 191–243 | CNY 299–499 | Near drop-in outline (8 holes on PCD ~41.5). **Fails rated and peak torque** |
| Damiao DM-J4340P-2EC (48 V) | 24–48 | CAN / CAN-FD | 9 / 27 | 100 | 57 × 56.5 | 375 | ~$175 | Too slow (40:1) |
| Damiao DM-J4310-2EC | 24–48 | CAN / CAN-FD | 3 / 7 | 400 | 57 × 46 | 300 | n/p | Fails peak torque |
| CubeMars AK60-6 V3 | 24/48 | CAN + UART | n/p / 9 | n/p | n/p | 380 | $299 | Fails peak torque |
| CubeMars AK70-10 | 24/48 | CAN, MIT | 8.3 / 24.8 | 310 rated | 89 × 50 | 521 | $399 | Too large and heavy |
| MyActuator RMD-X4-P36 | 24 | CAN + EtherCAT | 10.5 / 30 | 111 @ 24 V | 55 × 61 | 360 | ~€475 | Not 48 V; too slow |

### 4.2 25 N·m class (9 per robot)

| Model | V | Bus | Rated / peak N·m | No-load rpm | Ø × L mm | Mass g | Price | Verdict |
|---|---|---|---|---|---|---|---|---|
| **RobStride RS10P** | 48 (15–60) | CAN 2.0 / CAN-FD 5 Mbps | 14 / 42 | **125** | **57 × 60.6** | 460 | CNY 859 (~$121) | **Selected (variant B).** Same Ø57 frame; 12× bolt circle on PCD 53, same clocking as the original; speed −28% |
| **RobStride RS06** | 48 (15–60) | CAN 2.0 / CAN-FD | 11 / 36 | 480 | 87 × 50.5 | 615 | CNY 849 (~$120); Alibaba ~$266 | **Variant A.** Passes every electrical, torque and speed check; Ø +30 mm |
| Damiao DM-J4340P-2EC | 24–48 | CAN / CAN-FD | 9 / 27 | 100 | 57 × 56.5 | 375 | ~$175 | Same frame; too slow. Possible second source for the waist |
| Damiao DM-J6248P-2EC | 24–48 | CAN / CAN-FD | ~30 / ~97 (handbook extraction unclear) | 60 @ 24 V | 76 × 62.5 | 628 | n/p | Too slow |
| CubeMars AK70-10 | 24/48 | CAN, MIT | 8.3 / 24.8 | 310 rated | 89 × 50 | 521 | $399 | Marginal peak; expensive |
| MyActuator RMD-X6-P20-60-E | 48 | CAN + EtherCAT | 20 / 60 | 153 rated | 80 × 67.5 | 820 | ~$742 | Heavy, 6× the price |
| Steadywin GIM8108-8 | 48 | CAN | 7.5 / 22 | n/p | 92 × 55 | ~396 | ~$85 | Fails peak |
| Unitree GO-M8010-6 | 24 | RS-485 | n/p / 23.7 | n/p | n/p | n/p | n/p | Wrong bus and voltage |
| DEEP Robotics J60-10 | 18–36 | CAN 1 Mbps | n/p / 30.5 | n/p | 76.5 × 72.5 | 540 | n/p | Not 48 V |

### 4.3 55 N·m class (4 per robot)

| Model | V | Bus | Rated / peak N·m | No-load rpm | Ø × L mm | Mass g | Price | Verdict |
|---|---|---|---|---|---|---|---|---|
| **RobStride RS03** | 48 (15–60) | CAN 2.0 / CAN-FD 5 Mbps | 20 / 60 | 195 | 98 (106 over ears) × 56.6 | 928 | CNY 999 (~$141); Alibaba $185–199 | **Selected.** Passes every electrical, torque and speed check |
| RobStride RS10P | 48 | CAN-FD | 14 / 42 | 125 | 57 × 60.6 | 460 | CNY 859 | Exact frame and 12×PCD53 match to the 55 N·m module. **Fails peak (−24%)** |
| MyActuator RMD-X6-P20-60-E | 48 | CAN + EtherCAT | 20 / 60 | 153 rated | 80 × 67.5 | 820 | ~$742 | Best outline in this class; 5× the price |
| CubeMars AK10-9 V3 | 24/48 | CAN, MIT | 18 / 53 | 235 rated | 98 × 61.7 | 940 | $799; $648 @100 (Alibaba) | Fails peak |
| Damiao DM-J8009P-2EC | 24–48 | CAN / CAN-FD | 20 / 40 | 100 rated | ~98 × 62 | 921 | $370 @100 (Alibaba) | Fails peak |
| Damiao DM-J10010L / RobStride RS04 | 24–48 | CAN / CAN-FD | 40 / 120 | 200 | 120 × 53 / > 100 | 1,375 / 1,510 | n/p / CNY 1,199 | Oversized |
| Encos EC-A6408-P2-25 | n/p | CAN 1 Mbps | n/p / 60 | n/p | n/p | 625 | n/p | Specs unverified |

### 4.4 Alibaba findings

- **Access:** product pages blocked automated access (CAPTCHA). Figures come from search snippets and are unverified.
- **Who sells:** RobStride and Damiao parts on Alibaba are sold by resellers (Avatar/Henan, Shenzhen Yiqi, Foxtech, "Chipboard"). MyActuator (Suzhou Micro Actuator) and CubeMars have official stores.
- **Reseller prices at 100+ units:**
  - RS02 ≈ $130
  - RS03 ≈ $185–199
  - RS06 ≈ $266
  - DM-J4340 ≈ $160–175
  - DM-J8009 ≈ $370
  - AK10-9 ≈ $648
- **Price conclusion:** RobStride's CNY list price (RS03 ≈ $141, RS06 ≈ $120) is **below** the Alibaba resellers, so buy direct from RobStride Dynamics (Beijing).
- **MOQ:** 1–2 pieces everywhere. Lead times were not visible; one RS02-IP67 was backordered about 4 weeks.
- **Red flags:**
  - An "RS04" listed at $240 is priced like an RS03.
  - Rated and peak torque conflict between listings and revisions (RS02 17 vs 21 N·m; DM-J4340 27 vs 40 N·m).

---

## 5. Compliance of the selected set

✔ = meets, ≈ = close, ✘ = does not meet

| Criterion | RS00 vs 10 N·m | RS10P vs 25 N·m | RS03 vs 55 N·m | RS06 (alt) vs 25 N·m |
|---|---|---|---|---|
| Voltage 48 V | ✔ 48 V (15–60) | ✔ | ✔ | ✔ |
| Network protocol | ✔ CAN-FD 5 Mbps (CAN 2.0 SKU also sold). Frames differ from JoyIn: new MCU driver needed | ✔ | ✔ | ✔ |
| Rated load | ✔ 6 vs 3.75 N·m | ✔ 14 vs 7 | ✔ 20 vs 15 | ✔ 11 vs 7 |
| Peak load | ✔ 17 vs 10 | ✔ 42 vs 25 | ✔ 60 vs 55 | ✔ 36 vs 25 |
| Speed | ✔ 315 vs 235 rpm | ✘ 125 vs 174 rpm | ✔ 195 vs 174 | ✔ 480 vs 174 |
| Outline | ✘ Ø57×52 vs Ø40×43 | ≈ Ø57×60.6 vs Ø57×51 | ✘ Ø98×56.6 vs Ø57×58 | ✘ Ø87×50.5 vs Ø57×51 |
| Mounting | ✘ needs adapter (6×M3 PCD53 / 6×M3 PCD27) | ≈ 12× PCD53 vs 12× PCD52, same clocking; output 6×M4 PCD27 vs 6×M3 PCD24 | ✘ 8×M4 PCD98 ears / 6×M4 PCD30 | ✘ 8×M3 PCD82 |
| Connector | ✔ XT30(2+2), same family as JoyIn | ✔ | ✔ | ✔ |
| Mass | 330 vs 168 g (+96%) | 460 vs 365 g (+26%) | 928 vs 450 g (+106%) | 615 vs 365 g (+68%) |

**Total actuator mass:** JoyIn 6.43 kg → RobStride variant B 10.49 kg (+4.06 kg). Variant A is +1.40 kg more.

### Engineering consequences

1. **Torque-to-mass.** The robot grows from about 10 kg to about 14.5 kg.
   - Knee and hip-pitch peak torque per robot kg falls from 5.5 to about 4.1 N·m/kg.
   - About 4 N·m/kg is typical of commercial humanoids (e.g. about 4.0 for G1-class, about 4.3 for T1-class), so walking is feasible.
   - Stand-up from a fall and jumping will have less margin. Re-run the gait, fall and stand-up policies in OpenBridge-Simulation-Hub with the updated masses before freezing.
2. **RS10P speed.** No-load speed is 125 rpm (13 rad/s). That is adequate for walking ankles and hip roll/yaw, but marginal for push recovery. Use RS06 on the ankles (variant A) if logs show joint velocities above about 10 rad/s.
3. **Thermal.** RobStride rated torques assume a 150–210 mm aluminium heat-sink plate. Mount the actuators on aluminium links with a thermal pad (BOM item B12) and check the RS10P and RS03 duty cycle in testing.
4. **Firmware.** The RobStride protocol is a 29-bit extended-ID private protocol, with MIT mode or CANopen selectable. The HPM5E31 joint driver must be rewritten. The actuator runs the PD loop internally, so the host loop can run at 500 Hz (see electrical design).

---

## 6. Recommendation and next steps

1. **Freeze variant B** (RS00 / RS10P / RS03, CAN-FD SKUs) for EVT. Keep variant A (RS06) qualified as the fallback for the 25 N·m class.
2. **Ask RobStride for:**
   - quotes at 1k and 5k units per year for the CAN-FD SKUs;
   - 2D drawings confirming thread sizes on the housing and output faces (the adapters use patterns measured from the vendor STEP);
   - a long-term supply agreement;
   - pricing for the POWERBOARD and Discharge Module (see electrical design).
3. **Buy 1 EVT set (21 + 3 spares)** and bench-test torque-speed and thermal behaviour on Eve link mock-ups.
4. **Second source:**
   - Damiao DM-J4340P-2EC covers the Ø57 frame, if the waist and hip-yaw speed can drop to about 100 rpm.
   - MyActuator RMD-X6-P20-60-E for the 55 N·m class, at higher cost.
   - Qualify one of these before production.
5. **Optional long-term route:** approach JoyIn to license or buy the original modules. Their torque density cannot be matched off the shelf.

---

## 7. Sources

- RobStride RS series spec book (2026-12-08) and manuals (CAN 2.0 / CAN-FD), `RobStride/Product_Information/`
- BRIDGE paper (JoyIn AI, CMU, HUST): https://arxiv.org/pdf/2609.03497
- Zeroth launch release: https://www.roboticstomorrow.com/news/2026/09/02/zeroth-launches-bridge-the-worlds-first-ai-native-embodied-robot-and-openbridge-open-source-ecosystem/27030/
- Damiao 2025 selection handbook (World Robot Conference download)
- CubeMars: cubemars.com and store.cubemars.com
- MyActuator via openelab.io
- Seeed RS03 datasheet: files.seeedstudio.com/Bazaar/product_pdf/100081690.pdf
- Alibaba listings: 1601389519917 (RS03), 1601694947901 (RS06), 1601986182569 (RS02), 1601977535480 (DM-J4340), 1601459943199 (DM-J8009), 1601439281373 (AK10-9)
- Measurement scripts: `../tools/holes.py`, `../tools/faces.py`, `../tools/scan_step.py`
