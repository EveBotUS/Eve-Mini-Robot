# Eve Mini: Mechanical Design Package (COTS variant B)

Rev A · 2026-12-21 · Preliminary (EVT fit-up). Not released for production tooling.

## What this is

This package takes the Zeroth Bridge / Eve Bot Mini 3.0 assembly (`../../assembly/eve_bot_mini_3_0.stp`, with part data from `../../mechanical/20261012/`) and replaces each JoyIn joint module with its RobStride COTS replacement:

- 10 N·m → RS00 ×8
- 25 N·m → RS10P ×9
- 55 N·m → RS03 ×4

Each replacement is placed coaxially with the original module. A pair of adapter plates lets the original link bolt patterns be reused unchanged. The package also reports where each larger COTS body now collides with the existing structure.

## Files

| File | Content |
|---|---|
| `eve_mini_cots_B.stp` (374 MB) | Full robot assembly. JoyIn modules removed; RobStride STEP models and adapters inserted; original XCAF names and colours kept. Too large for GitHub's 100 MB limit: publish through Git LFS or a Release asset. |
| `eve_mini_cots_B_actuator_layout.stp` (53 MB) | The 21 actuators and their adapters only, in global robot coordinates. Use this as the master skeleton when redesigning links. |
| `adapters/ADP-*.step / .dxf / .png` | 6 adapter parts: stator (housing side) and rotor (output side) for each class |
| `adapters/Eve_Mini_Adapter_Drawings_B.pdf` | A3 drawing sheets with hole tables and notes. Marked PRELIMINARY. |
| `reports/cots_B_report.json` | Per-joint transform, model, adapter, mass and intrusion |
| `reports/cots_B_interference.csv` | Per-joint list of colliding structural parts with overlap volume |
| `reports/structure_parts.csv` | Structural parts list with bounding boxes, from the original STEP |
| `reports/actuator_placement_check_B.png` | Render of the original module envelopes against the new actuators. Confirms coaxial placement. |

## Method

1. **Measure the original modules.** Every `JOINT_JOYIN_*` instance in the assembly was located by its XCAF transform. The prototype solid of each class was analysed with OCC (`tools/holes.py`, `tools/faces.py`) to find:
   - the rotation axis;
   - the output-flange plane;
   - the housing and output bolt circles: PCD, count, clocking and hole Ø.
2. **Place the replacement.** Each RobStride body is rotated so that its output face (vendor local −Z) points the same way as the original output, and translated so that:
   - the two axes coincide;
   - the link-side face of the rotor adapter lies exactly on the original output plane.

   Links therefore keep their original positions in the kinematic chain. Joint origins and the URDF are unchanged.
3. **Adapters.** Each adapter is a flat 6061-T6 ring:
   - The RobStride-side holes are counterbored through-holes, so the screws come from the adapter side.
   - The link-side holes reproduce the original pattern as tapped M3 holes, so the original link screws are reused.
   - A check script confirms that every hole-to-hole gap and every edge ligament is at least 1.1 mm.
4. **Interference.** For each joint, the new actuator envelope (cylinder plus adapter) was intersected with every structural solid (`BRepAlgoAPI_Common`). For comparison, the original module envelope measures about 0 cm³ of intrusion everywhere except the waist (7.9 cm³, a nested battery housing). This confirms the method is sound.

## Adapters

| Part | OD / ID × t mm | Mass (6061) | Actuator side | Link side (original pattern) |
|---|---|---|---|---|
| ADP-10NM_RS00-stator | 62 / 37 × 5 | 24.0 g | 6× Ø3.4 c'bore Ø6×3.2 on PCD 53 at 30°+60°k | 8× M3 on PCD 42 at the original angles |
| ADP-10NM_RS00-rotor | 35 / 8 × 5 | 10.4 g | 6× Ø3.4 c'bore Ø5.8×2.4 (low-head screw) on PCD 27 | 3× M3 + 3× Ø3 H7 dowel on PCD 19 |
| ADP-25NM_RS10P-stator | 64 / 40 × 5 | 20.3 g | 12× Ø4.5 c'bore Ø7.5×3 on PCD 53 at 15°+30°k | 12× M3 on PCD 52 |
| ADP-25NM_RS10P-rotor | 37 / 8 × 5 | 10.8 g | 6× Ø4.5 on PCD 27 | 6× M3 on PCD 24 at 30°+60°k |
| ADP-55NM_RS03-stator | 110 / 48 × 6 | 119.1 g | 8× Ø4.5 c'bore Ø7.5×4.2 on PCD 98 at 22.5°+45°k | 12× M3 on PCD 53 at 15°+30°k |
| ADP-55NM_RS03-rotor | 46 / 10 × 6 | 21.7 g | 6× Ø4.5 on PCD 30 | **6× M3 on a new PCD 40.** The original 8× PCD 24 cannot coexist with the RS03 output pattern, so the thigh and shank links must be re-drilled. |

Notes for the adapter parts:

- **10NM rotor:** the M3 and dowel pattern was re-clocked +14° to clear the counterbores. Re-drill the link's matching holes, or accept a +14° joint-zero offset in the calibration table.
- **Material and screws:**
  - 6061-T6, clear anodise.
  - Use Loctite 243 on M3 screws, which are 12.9 grade, tightened to 1.2 N·m.
  - Use M4 screws tightened to 2.8 N·m.
  - Check every screw length against the vendor drawings before ordering.
- **Hole patterns:** the RobStride-side patterns are measured from the vendor STEP files. Confirm them against RobStride 2D drawings before release (open item M-1).
- **Production plan:**
  - The 10 N·m and 25 N·m adapter classes can stay in production.
  - The 55 N·m adapters are for EVT fit-up only. In production the RS03 should bolt directly into redesigned hip and knee links. This saves 0.56 kg and removes the 8.8 mm hip clash described below.

## Interference results and redesign priority

The table lists the volume of each new actuator envelope that intrudes into structure. The original modules measure about 0 cm³.

| Priority | Joint(s) | Model | Intrusion cm³ (per side) | Main colliding parts | Action |
|---|---|---|---|---|---|
| 1 | Hip pitch L/R | RS03 | 70–78 | H850A1_4-1_1, KUANQIAN_1 / KUANHOU_1 (pelvis front/back), H850A1_4-2, 4-5 | Redesign the pelvis and hip-pitch yoke around Ø106. **The L and R RS03 bodies overlap by 8.8 mm at the mid-plane with adapters, and leave 3.2 mm clearance when direct-mounted.** Pelvis width or hip-pitch offset must grow, or mount the RS03s inboard and staggered. |
| 2 | Knee L/R | RS03 | 56–57 | _L0006 / _R0002, H850A1_3L/3R_3-1, _L0005 | New thigh-lower and knee housing for Ø98. Direct-mount; re-drill the shank for 6× PCD 40. |
| 3 | Elbow L/R | RS00 | 31 | UPPERARMYAW_FRONT/BACKCOVER, FOREARM_INSIDE | New upper-arm shells (Ø40 → Ø57 body) |
| 4 | Shoulder roll L/R | RS00 | 26.7 | H850A1_6L_1-1 / 1-10, SHOULDER_ROLL_COVER | New shoulder bracket and cover |
| 5 | Shoulder yaw L/R | RS00 | 16–20 | upper-arm shells | Covered by the item 3 redesign |
| 6 | Hip yaw | RS10P | 14.6 | H850A1_3L_2-1 | Local pocket; the body is 10 mm longer |
| 7 | Shoulder pitch L/R | RS00 | 12.5–12.8 | _L0007 / _R0003, A002 / A001 | Local pocket in the torso side plate |
| 8 | Hip roll L/R | RS10P | 11.7–12 | _L0001 / _R0001, H850A1_3L/3R_1-1 | Local pocket |
| 9 | Waist yaw | RS10P | 11.1 | BATTERY_HOUSING1 (8.2), H850A1_5-1 | Shorten the battery housing by 10 mm, or raise the waist |
| 10 | Ankle pitch/roll | RS10P | 10.7 | _0001 / _0003 / _0005 / _0007, H850A1_2L/2R-1 | Local pocket; check ankle linkage clearance |

All values are in `reports/cots_B_interference.csv`.

**Summary:** every actuator-carrying link needs at least a local pocket. The pelvis, thigh, knee and upper-arm shells need a real redesign. The 25 N·m class is the closest fit, because the RS10P shares the Ø57 frame and the 12× bolt circle with the original.

## Mass impact

| | JoyIn (original) | RobStride variant B | Δ |
|---|---|---|---|
| Actuators (21) | 6.43 kg | 10.49 kg | +4.06 kg |
| Adapters | n/a | 1.12 kg (0.56 kg without the 55 N·m class) | +0.56 to +1.12 kg |
| Robot total (approx.) | ~10 kg | ~14.5 kg (production, direct-mount RS03) | +45% |

Update the masses and inertias in the URDF/MJCF before policy retraining. Use the per-actuator masses in `reports/cots_B_report.json` and the vendor inertias.

## Open items

| ID | Item |
|---|---|
| M-1 | Get RobStride 2D drawings for RS00, RS10P and RS03. Confirm thread sizes and depths, and pilot diameters. |
| M-2 | Pelvis and hip-pitch redesign, including the L/R RS03 clash. |
| M-3 | Thigh, knee and shank redesign for the Ø98 RS03 with direct mount. |
| M-4 | Upper-arm and shoulder shells for the Ø57 RS00. |
| M-5 | Heat path. RobStride ratings assume an aluminium heat-sink plate, so links in contact with the actuators should be 6061 with a thermal pad. Check against the original PA/CF shell parts. |
| M-6 | Joint range-of-motion check after redesign; the larger bodies reduce clearance at the extremes. |
| M-7 | Cable routing. The XT30(2+2) exits at a different clocking than on the JoyIn modules. |
| M-8 | Re-run sim2real (gait, fall, stand-up) with the new masses and the RS10P speed limit. |

## Regenerating

The scripts need Python 3.11 and `cadquery-ocp==7.8.1.1.post1`, `ezdxf`, `matplotlib` and `pymupdf`.

```
python tools/build_cots.py ../assembly/eve_bot_mini_3_0.stp "<RobStride>/Product_Information/Product Literature" mechanical B
python tools/draw_adapters.py mechanical B
python tools/render.py mechanical/eve_mini_cots_B_actuator_layout.stp <orig tree.json from scan_step.py> mechanical/reports
```

- Use `A` instead of `B` to build variant A, which uses RS06 for the 25 N·m class.
- The full build takes about 5 minutes.

The assembly folder also contains `eve_bot_mini_3_0_cots_rs03.stp` and `eve_bot_mini_3_0_cots_rs06.stp`. These are earlier user files and were not used by this package.
