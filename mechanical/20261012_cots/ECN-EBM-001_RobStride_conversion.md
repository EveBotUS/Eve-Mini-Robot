# ECN-EBM-001 — Eve Bot Mini: JoyIn → RobStride COTS actuator conversion

| | |
|---|---|
| Product | Eve Bot Mini (derived from Zeroth OpenBridge Mini, snapshot 2026-10-12) |
| Baseline | `assembly/eve_bot_mini_3_0.stp`, `mechanical/20261012/*` (Creo) |
| Date | 2026-12-19 |
| Status | DRAFT — geometry generated at STEP level; needs Creo implementation and design review |

## 1. Change summary

All 21 JoyIn joint modules are replaced with RobStride CAN actuators. Each RobStride **output face sits on the original link face**, so the joint axes, link geometry and kinematics stay the same. The parts each actuator bolts to are re-drilled for the RobStride hole patterns. Old holes are plugged, the old screws are removed, and flange-plane differences are taken up by a spot-face or a shim. Two variants are released:

| Variant | 10 N·m class (×8, arms) | 25 N·m class (×9, waist/hip roll/hip yaw/ankles) | 55 N·m class (×4, hip pitch/knee) | Assembly file |
|---|---|---|---|---|
| A (baseline) | RS05 | RS00 | RS06 | `eve_bot_mini_3_0_cots_rs06.stp` |
| B (alternative) | RS05 | RS00 | RS03 | `eve_bot_mini_3_0_cots_rs03.stp` |

## 2. Actuator comparison (RobStride spec sheet 2026-12-08)

| Class | Original | Peak N·m | No-load rpm | Body Ø × depth | COTS | Peak N·m | Rated N·m | No-load rpm | Envelope Ø × depth | Mass g | Price ¥ | Peak torque vs original |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 N·m | JoyIn 10 N·m | 10 | 235 | Ø47 × 43.4 | RS05 | 5.5 | 1.8 | 480 | Ø50 × 44.0 | 243 | 499 | **55 %** |
| 25 N·m | JoyIn 25 N·m | 25 | 170 | Ø57 × 50.8 | RS00 | 14.0 | 5.0 | 315 | Ø57 × 52.1 | 310 | 598 | **56 %** |
| 55 N·m | JoyIn 55 N·m | 55 | 180 | Ø57 × 58.0 | RS06 | 36.0 | 11.0 | 480 | Ø87 × 50.5 | 615 | 849 | **65 %** |
| 55 N·m | JoyIn 55 N·m | 55 | 180 | Ø57 × 58.0 | RS03 | 60.0 | 21.0 | 195 | Ø102 × 56.6 | 928 | 999 | **109 %** |

JoyIn envelopes and speeds are measured from the CAD and the OpenBridge README. RobStride envelope Ø includes mounting lugs and the connector.

- Variant A (RS06): 8×RS05 + 9×RS00 + 4×RS06: actuator mass **7.194 kg**, actuator cost **¥12,770** (list price, unit qty).
- Variant B (RS03): 8×RS05 + 9×RS00 + 4×RS03: actuator mass **8.446 kg**, actuator cost **¥13,370** (list price, unit qty).

> **Torque gate.** Mounted directly, RS05, RS00 and RS06 deliver only 55–65 % of the original peak torque. Only RS03 exceeds the 55 N·m class, and it is slower (195 vs 180 rpm required at the joint) and much larger (Ø101). This ECN covers only the mechanical interface. Reaching walking-gait torque requires either the secondary reductions in `OpenBridge_Zeroth_Bridge_COTS_BOM_and_Actuator_Plan.pdf` (2.0:1 / 1.8:1 / 1.55:1, which change the link interface again) or a gait and torque re-validation in simulation before any hardware is built.

## 3. Interface definitions

| | Output → link | Housing → bracket | Notes |
|---|---|---|---|
| JoyIn 10 N·m | 3×M3 PCD18.6 | 4×M2.5 PCD42.5 | output and bracket faces 0.3 mm apart |
| JoyIn 25 N·m | 6×M3 PCD24 | 6×M3 PCD52.5 | |
| JoyIn 55 N·m | 8×M3 PCD24 | 6×M3 PCD52.5 | output hub protrudes ≈19 mm past the bracket face |
| RobStride RS05 | 6×M4 PCD24.0 + 3×Ø4.0 dowel pin (protrudes 3.0 mm) PCD19.0 | 8×M3 PCD41.5 | flange 0.0 mm behind output face |
| RobStride RS00 | 6×M3 PCD27.0 + 3×Ø3.0 dowel hole PCD24.5 | 6×M3 PCD50.0 | flange 1.0 mm behind output face |
| RobStride RS06 | 6×M4 PCD24.0 + 3×Ø4.0 dowel hole PCD24.0 | 8×M3 PCD82.0 | flange 1.5 mm behind output face; spigot Ø52 |
| RobStride RS03 | 6×M4 PCD30.4 + 3×Ø4.0 dowel hole PCD30.4 | 8×M4 PCD98.0 | flange 2.5 mm behind output face; spigot Ø70 |

Screws are inserted from the link or bracket side into the RobStride tapped holes: ISO 4762 / GB/T 70.1 socket head, counterbored. Screw length = clamped thickness + engagement. Per the vendor manual (§1.1), the screw must not go deeper than the housing thread shown on the outline drawing, so check each length against that drawing.

## 4. Per-joint changes

### Variant A (RS06)

| Joint | Function | Module asm | COTS | Link part (output side) | Old → new link pattern | Bracket part (housing side) | Old → new bracket pattern | Flange plane | Flags |
|---|---|---|---|---|---|---|---|---|---|
| J00 | L hip pitch | 000_HIP_ASM | RS06 | H850A1_3L_1-1_1 | 8xM3 PCD24.0 → 6xM4 PCD24.0 + 3xØ4.0 dowel PCD24.0 | H850A1_4-2_1 | 6xM3 PCD52.5 → 8xM3 PCD82.0 | shim 1.25 mm; spigot bore Ø52.2 x 0.40 deep | bracket H850A1_4-2_1: only 0/8 RS flange holes land in material (flange PCD82.0 vs bracket) -> bracket redesign |
| J01 | R hip pitch | 000_HIP_ASM | RS06 | H850A1_3R_1-1_1 | 8xM3 PCD24.0 → 6xM4 PCD24.0 + 3xØ4.0 dowel PCD24.0 | H850A1_4-5_1 | 6xM3 PCD52.5 → 8xM3 PCD82.0 | shim 1.25 mm; spigot bore Ø52.2 x 0.40 deep | bracket H850A1_4-5_1: only 0/8 RS flange holes land in material (flange PCD82.0 vs bracket) -> bracket redesign |
| J02 | waist yaw | 000_HIP_ASM | RS00 | H850A1_4-1_1 | 6xM3 PCD24.0 → 6xM3 PCD27.0 + 3xØ3.0 dowel PCD24.5 | — | 0x? PCD52.5 → 6xM3 PCD50.0 | — | — |
| J03 | L hip roll | 000_LEFT_LEG_ASM / 00_H850A1_3L_ASM_1_ASM / H850A1_3L_1_ASM_1_ASM | RS00 | H850A1_3L_2-1_1 | 6xM3 PCD24.0 → 6xM3 PCD27.0 + 3xØ3.0 dowel PCD24.5 | H850A1_3L_1-1_1 | 6xM3 PCD52.5 → 6xM3 PCD50.0 | shim 0.75 mm | — |
| J04 | L hip yaw | 000_LEFT_LEG_ASM / 00_H850A1_3L_ASM_1_ASM / H850A1_3L_2_ASM_1_ASM | RS00 | H850A1_3L_3-1_1 | 6xM3 PCD24.0 → 6xM3 PCD27.0 + 3xØ3.0 dowel PCD24.5 | H850A1_3L_2-2_1 | 5xM3 PCD52.5 → 6xM3 PCD50.0 | shim 0.75 mm | bracket H850A1_3L_2-2_1: only 2/6 RS flange holes land in material (flange PCD50.0 vs bracket) -> bracket redesign |
| J05 | L knee | 000_LEFT_LEG_ASM / 00_H850A1_3L_ASM_1_ASM / H850A1_3L_3_ASM_1_ASM | RS06 | H850A1_2L-1_1 | 8xM3 PCD24.0 → 6xM4 PCD24.0 + 3xØ4.0 dowel PCD24.0 | H850A1_3L_3-1_1 | 6xM3 PCD52.5 → 8xM3 PCD82.0 | shim 1.25 mm; spigot bore Ø52.2 x 0.40 deep | bracket H850A1_3L_3-1_1: only 1/8 RS flange holes land in material (flange PCD82.0 vs bracket) -> bracket redesign |
| J06 | L ankle A | 000_LEFT_LEG_ASM / 00_H850A1_2L_ASM_1_ASM | RS00 | H850A1_2L-2_1 | 6xM3 PCD24.0 → 6xM3 PCD27.0 + 3xØ3.0 dowel PCD24.5 | H850A1_2L-1_1 | 6xM3 PCD52.5 → 6xM3 PCD50.0 | shim 0.75 mm | — |
| J07 | L ankle B | 000_LEFT_LEG_ASM / 00_H850A1_2L_ASM_1_ASM | RS00 | H850A1_2L-2_1 | 6xM3 PCD24.0 → 6xM3 PCD27.0 + 3xØ3.0 dowel PCD24.5 | H850A1_2L-1_1 | 6xM3 PCD52.5 → 6xM3 PCD50.0 | shim 0.75 mm | — |
| J08 | R hip roll | 000_RIGHT_LEG_ASM / 00_H850A1_3R_ASM_1_ASM / H850A1_3R_1_ASM_1_ASM | RS00 | H850A1_3L_2-1_1 | 6xM3 PCD24.0 → 6xM3 PCD27.0 + 3xØ3.0 dowel PCD24.5 | H850A1_3R_1-1_1 | 6xM3 PCD52.5 → 6xM3 PCD50.0 | shim 0.75 mm | — |
| J09 | R hip yaw | 000_RIGHT_LEG_ASM / 00_H850A1_3R_ASM_1_ASM / H850A1_3L_2_ASM_1_ASM | RS00 | H850A1_3R_3-1_1 | 6xM3 PCD24.0 → 6xM3 PCD27.0 + 3xØ3.0 dowel PCD24.5 | H850A1_3L_2-2_1 | 5xM3 PCD52.5 → 6xM3 PCD50.0 | shim 0.75 mm | bracket H850A1_3L_2-2_1: only 2/6 RS flange holes land in material (flange PCD50.0 vs bracket) -> bracket redesign |
| J10 | R knee | 000_RIGHT_LEG_ASM / 00_H850A1_3R_ASM_1_ASM / H850A1_3R_3_ASM_1_ASM | RS06 | H850A1_2R-1_1 | 8xM3 PCD24.0 → 6xM4 PCD24.0 + 3xØ4.0 dowel PCD24.0 | H850A1_3R_3-1_1 | 6xM3 PCD52.5 → 8xM3 PCD82.0 | shim 1.25 mm; spigot bore Ø52.2 x 0.40 deep | bracket H850A1_3R_3-1_1: only 1/8 RS flange holes land in material (flange PCD82.0 vs bracket) -> bracket redesign |
| J11 | R ankle A | 000_RIGHT_LEG_ASM / 00_H850A1_2R_ASM_1_ASM | RS00 | H850A1_2L-2_1 | 6xM3 PCD24.0 → 6xM3 PCD27.0 + 3xØ3.0 dowel PCD24.5 | H850A1_2R-1_1 | 6xM3 PCD52.5 → 6xM3 PCD50.0 | shim 0.75 mm | — |
| J12 | R ankle B | 000_RIGHT_LEG_ASM / 00_H850A1_2R_ASM_1_ASM | RS00 | H850A1_2L-2_1 | 6xM3 PCD24.0 → 6xM3 PCD27.0 + 3xØ3.0 dowel PCD24.5 | H850A1_2R-1_1 | 6xM3 PCD52.5 → 6xM3 PCD50.0 | shim 0.75 mm | — |
| J13 | L shoulder pitch | 000_LEFT_ARM_ASM / H850A1_6L_1_ASM_1_ASM | RS05 | H850A1_6L_1-1_1 | 3xM3 PCD18.6 → 6xM4 PCD24.0 + 3xØ4.0 dowel PCD19.0 | _L0007_1 | 4xM2.5 PCD42.5 → 8xM3 PCD41.5 | spot-face 0.35 mm | — |
| J14 | L shoulder roll | 000_LEFT_ARM_ASM / H850A1_6L_1_ASM_1_ASM | RS05 | H850A1_6L_2-1_1 | 3xM3 PCD18.6 → 6xM4 PCD24.0 + 3xØ4.0 dowel PCD19.0 | H850A1_6L_1-1_1 | 4xM2.5 PCD42.5 → 8xM3 PCD41.5 | spot-face 0.35 mm | — |
| J15 | L upper-arm yaw | 000_LEFT_ARM_ASM / H850A1_6L_2_ASM_1_ASM | RS05 | H850A1_6L_3-1_1 | 3xM3 PCD18.6 → 6xM4 PCD24.0 + 3xØ4.0 dowel PCD19.0 | H850A1_6L_2-3_1 | 2xM2.5 PCD42.5 → 8xM3 PCD41.5 | spot-face 0.35 mm | bracket H850A1_6L_2-3_1: only 2/8 RS flange holes land in material (flange PCD41.5 vs bracket) -> bracket redesign |
| J16 | L elbow | 000_LEFT_ARM_ASM / H850A1_6L_3_ASM_1_ASM | RS05 | FOREARM_OUTSIDE_L_1 | 3xM3 PCD18.6 → 6xM4 PCD24.0 + 3xØ4.0 dowel PCD19.0 | H850A1_6L_3-1_1 | 4xM2.5 PCD42.5 → 8xM3 PCD41.5 | spot-face 0.35 mm | — |
| J17 | R shoulder pitch | 000_RIGHT_ARM_ASM / H850A1_6R_1_ASM_1_ASM | RS05 | H850A1_6L_1-10_1 | 3xM3 PCD18.6 → 6xM4 PCD24.0 + 3xØ4.0 dowel PCD19.0 | _R0003_1 | 4xM2.5 PCD42.5 → 8xM3 PCD41.5 | spot-face 0.35 mm | — |
| J18 | R shoulder roll | 000_RIGHT_ARM_ASM / H850A1_6R_1_ASM_1_ASM | RS05 | H850A1_6L_2-1_1 | 3xM3 PCD18.6 → 6xM4 PCD24.0 + 3xØ4.0 dowel PCD19.0 | H850A1_6L_1-10_1 | 4xM2.5 PCD42.5 → 8xM3 PCD41.5 | spot-face 0.35 mm | — |
| J19 | R upper-arm yaw | 000_RIGHT_ARM_ASM / H850A1_6R_2_ASM_1_ASM | RS05 | H850A1_6L_3-1_12 | 3xM3 PCD18.6 → 6xM4 PCD24.0 + 3xØ4.0 dowel PCD19.0 | H850A1_6L_2-3_1 | 2xM2.5 PCD42.5 → 8xM3 PCD41.5 | spot-face 0.35 mm | bracket H850A1_6L_2-3_1: only 2/8 RS flange holes land in material (flange PCD41.5 vs bracket) -> bracket redesign |
| J20 | R elbow | 000_RIGHT_ARM_ASM / H850A1_6R_31_ASM | RS05 | FOREARM_OUTSIDE_R_1 | 3xM3 PCD18.6 → 6xM4 PCD24.0 + 3xØ4.0 dowel PCD19.0 | H850A1_6L_3-1_12 | 4xM2.5 PCD42.5 → 8xM3 PCD41.5 | spot-face 0.35 mm | — |

### Variant B (RS03)

| Joint | Function | Module asm | COTS | Link part (output side) | Old → new link pattern | Bracket part (housing side) | Old → new bracket pattern | Flange plane | Flags |
|---|---|---|---|---|---|---|---|---|---|
| J00 | L hip pitch | 000_HIP_ASM | RS03 | H850A1_3L_1-1_1 | 8xM3 PCD24.0 → 6xM4 PCD30.4 + 3xØ4.0 dowel PCD30.4 | H850A1_4-2_1 | 6xM3 PCD52.5 → 8xM4 PCD98.0 | shim 2.25 mm; spigot bore Ø70.2 x 0.40 deep | bracket H850A1_4-2_1: only 0/8 RS flange holes land in material (flange PCD98.0 vs bracket) -> bracket redesign |
| J01 | R hip pitch | 000_HIP_ASM | RS03 | H850A1_3R_1-1_1 | 8xM3 PCD24.0 → 6xM4 PCD30.4 + 3xØ4.0 dowel PCD30.4 | H850A1_4-5_1 | 6xM3 PCD52.5 → 8xM4 PCD98.0 | shim 2.25 mm; spigot bore Ø70.2 x 0.40 deep | bracket H850A1_4-5_1: only 0/8 RS flange holes land in material (flange PCD98.0 vs bracket) -> bracket redesign |
| J02 | waist yaw | 000_HIP_ASM | RS00 | H850A1_4-1_1 | 6xM3 PCD24.0 → 6xM3 PCD27.0 + 3xØ3.0 dowel PCD24.5 | — | 0x? PCD52.5 → 6xM3 PCD50.0 | — | — |
| J03 | L hip roll | 000_LEFT_LEG_ASM / 00_H850A1_3L_ASM_1_ASM / H850A1_3L_1_ASM_1_ASM | RS00 | H850A1_3L_2-1_1 | 6xM3 PCD24.0 → 6xM3 PCD27.0 + 3xØ3.0 dowel PCD24.5 | H850A1_3L_1-1_1 | 6xM3 PCD52.5 → 6xM3 PCD50.0 | shim 0.75 mm | — |
| J04 | L hip yaw | 000_LEFT_LEG_ASM / 00_H850A1_3L_ASM_1_ASM / H850A1_3L_2_ASM_1_ASM | RS00 | H850A1_3L_3-1_1 | 6xM3 PCD24.0 → 6xM3 PCD27.0 + 3xØ3.0 dowel PCD24.5 | H850A1_3L_2-2_1 | 5xM3 PCD52.5 → 6xM3 PCD50.0 | shim 0.75 mm | bracket H850A1_3L_2-2_1: only 2/6 RS flange holes land in material (flange PCD50.0 vs bracket) -> bracket redesign |
| J05 | L knee | 000_LEFT_LEG_ASM / 00_H850A1_3L_ASM_1_ASM / H850A1_3L_3_ASM_1_ASM | RS03 | H850A1_2L-1_1 | 8xM3 PCD24.0 → 6xM4 PCD30.4 + 3xØ4.0 dowel PCD30.4 | H850A1_3L_3-1_1 | 6xM3 PCD52.5 → 8xM4 PCD98.0 | shim 2.25 mm; spigot bore Ø70.2 x 0.40 deep | bracket H850A1_3L_3-1_1: only 1/8 RS flange holes land in material (flange PCD98.0 vs bracket) -> bracket redesign |
| J06 | L ankle A | 000_LEFT_LEG_ASM / 00_H850A1_2L_ASM_1_ASM | RS00 | H850A1_2L-2_1 | 6xM3 PCD24.0 → 6xM3 PCD27.0 + 3xØ3.0 dowel PCD24.5 | H850A1_2L-1_1 | 6xM3 PCD52.5 → 6xM3 PCD50.0 | shim 0.75 mm | — |
| J07 | L ankle B | 000_LEFT_LEG_ASM / 00_H850A1_2L_ASM_1_ASM | RS00 | H850A1_2L-2_1 | 6xM3 PCD24.0 → 6xM3 PCD27.0 + 3xØ3.0 dowel PCD24.5 | H850A1_2L-1_1 | 6xM3 PCD52.5 → 6xM3 PCD50.0 | shim 0.75 mm | — |
| J08 | R hip roll | 000_RIGHT_LEG_ASM / 00_H850A1_3R_ASM_1_ASM / H850A1_3R_1_ASM_1_ASM | RS00 | H850A1_3L_2-1_1 | 6xM3 PCD24.0 → 6xM3 PCD27.0 + 3xØ3.0 dowel PCD24.5 | H850A1_3R_1-1_1 | 6xM3 PCD52.5 → 6xM3 PCD50.0 | shim 0.75 mm | — |
| J09 | R hip yaw | 000_RIGHT_LEG_ASM / 00_H850A1_3R_ASM_1_ASM / H850A1_3L_2_ASM_1_ASM | RS00 | H850A1_3R_3-1_1 | 6xM3 PCD24.0 → 6xM3 PCD27.0 + 3xØ3.0 dowel PCD24.5 | H850A1_3L_2-2_1 | 5xM3 PCD52.5 → 6xM3 PCD50.0 | shim 0.75 mm | bracket H850A1_3L_2-2_1: only 2/6 RS flange holes land in material (flange PCD50.0 vs bracket) -> bracket redesign |
| J10 | R knee | 000_RIGHT_LEG_ASM / 00_H850A1_3R_ASM_1_ASM / H850A1_3R_3_ASM_1_ASM | RS03 | H850A1_2R-1_1 | 8xM3 PCD24.0 → 6xM4 PCD30.4 + 3xØ4.0 dowel PCD30.4 | H850A1_3R_3-1_1 | 6xM3 PCD52.5 → 8xM4 PCD98.0 | shim 2.25 mm; spigot bore Ø70.2 x 0.40 deep | bracket H850A1_3R_3-1_1: only 1/8 RS flange holes land in material (flange PCD98.0 vs bracket) -> bracket redesign |
| J11 | R ankle A | 000_RIGHT_LEG_ASM / 00_H850A1_2R_ASM_1_ASM | RS00 | H850A1_2L-2_1 | 6xM3 PCD24.0 → 6xM3 PCD27.0 + 3xØ3.0 dowel PCD24.5 | H850A1_2R-1_1 | 6xM3 PCD52.5 → 6xM3 PCD50.0 | shim 0.75 mm | — |
| J12 | R ankle B | 000_RIGHT_LEG_ASM / 00_H850A1_2R_ASM_1_ASM | RS00 | H850A1_2L-2_1 | 6xM3 PCD24.0 → 6xM3 PCD27.0 + 3xØ3.0 dowel PCD24.5 | H850A1_2R-1_1 | 6xM3 PCD52.5 → 6xM3 PCD50.0 | shim 0.75 mm | — |
| J13 | L shoulder pitch | 000_LEFT_ARM_ASM / H850A1_6L_1_ASM_1_ASM | RS05 | H850A1_6L_1-1_1 | 3xM3 PCD18.6 → 6xM4 PCD24.0 + 3xØ4.0 dowel PCD19.0 | _L0007_1 | 4xM2.5 PCD42.5 → 8xM3 PCD41.5 | spot-face 0.35 mm | — |
| J14 | L shoulder roll | 000_LEFT_ARM_ASM / H850A1_6L_1_ASM_1_ASM | RS05 | H850A1_6L_2-1_1 | 3xM3 PCD18.6 → 6xM4 PCD24.0 + 3xØ4.0 dowel PCD19.0 | H850A1_6L_1-1_1 | 4xM2.5 PCD42.5 → 8xM3 PCD41.5 | spot-face 0.35 mm | — |
| J15 | L upper-arm yaw | 000_LEFT_ARM_ASM / H850A1_6L_2_ASM_1_ASM | RS05 | H850A1_6L_3-1_1 | 3xM3 PCD18.6 → 6xM4 PCD24.0 + 3xØ4.0 dowel PCD19.0 | H850A1_6L_2-3_1 | 2xM2.5 PCD42.5 → 8xM3 PCD41.5 | spot-face 0.35 mm | bracket H850A1_6L_2-3_1: only 2/8 RS flange holes land in material (flange PCD41.5 vs bracket) -> bracket redesign |
| J16 | L elbow | 000_LEFT_ARM_ASM / H850A1_6L_3_ASM_1_ASM | RS05 | FOREARM_OUTSIDE_L_1 | 3xM3 PCD18.6 → 6xM4 PCD24.0 + 3xØ4.0 dowel PCD19.0 | H850A1_6L_3-1_1 | 4xM2.5 PCD42.5 → 8xM3 PCD41.5 | spot-face 0.35 mm | — |
| J17 | R shoulder pitch | 000_RIGHT_ARM_ASM / H850A1_6R_1_ASM_1_ASM | RS05 | H850A1_6L_1-10_1 | 3xM3 PCD18.6 → 6xM4 PCD24.0 + 3xØ4.0 dowel PCD19.0 | _R0003_1 | 4xM2.5 PCD42.5 → 8xM3 PCD41.5 | spot-face 0.35 mm | — |
| J18 | R shoulder roll | 000_RIGHT_ARM_ASM / H850A1_6R_1_ASM_1_ASM | RS05 | H850A1_6L_2-1_1 | 3xM3 PCD18.6 → 6xM4 PCD24.0 + 3xØ4.0 dowel PCD19.0 | H850A1_6L_1-10_1 | 4xM2.5 PCD42.5 → 8xM3 PCD41.5 | spot-face 0.35 mm | — |
| J19 | R upper-arm yaw | 000_RIGHT_ARM_ASM / H850A1_6R_2_ASM_1_ASM | RS05 | H850A1_6L_3-1_12 | 3xM3 PCD18.6 → 6xM4 PCD24.0 + 3xØ4.0 dowel PCD19.0 | H850A1_6L_2-3_1 | 2xM2.5 PCD42.5 → 8xM3 PCD41.5 | spot-face 0.35 mm | bracket H850A1_6L_2-3_1: only 2/8 RS flange holes land in material (flange PCD41.5 vs bracket) -> bracket redesign |
| J20 | R elbow | 000_RIGHT_ARM_ASM / H850A1_6R_31_ASM | RS05 | FOREARM_OUTSIDE_R_1 | 3xM3 PCD18.6 → 6xM4 PCD24.0 + 3xØ4.0 dowel PCD19.0 | H850A1_6L_3-1_12 | 4xM2.5 PCD42.5 → 8xM3 PCD41.5 | spot-face 0.35 mm | — |

## 5. Modified parts (STEP references in `parts_<variant>/`)

### Variant A

| Part (Creo name) | New name | Old holes plugged | New features cut | Valid solid | Volume mm³ before → after | Notes |
|---|---|---|---|---|---|---|
| H850A1_3L_1-1 | H850A1_3L_1-1_1_COTS | 14 | 27 | yes | 38369 → 37392 | J0 output: 8xM3 PCD24.0 -> 6xM4 PCD24.0 + 3xØ4.0 dowel PCD24.0 |
| H850A1_4-2 | H850A1_4-2_1_COTS | 6 | 1 | yes | 15222 → 15223 |  |
| H850A1_3R_1-1 | H850A1_3R_1-1_1_COTS | 14 | 27 | yes | 38372 → 37321 | J1 output: 8xM3 PCD24.0 -> 6xM4 PCD24.0 + 3xØ4.0 dowel PCD24.0 |
| H850A1_4-5 | H850A1_4-5_1_COTS | 6 | 1 | yes | 15349 → 15349 |  |
| H850A1_4-1 | H850A1_4-1_1_COTS | 6 | 15 | yes | 39618 → 39735 | J2 output: 6xM3 PCD24.0 -> 6xM3 PCD27.0 + 3xØ3.0 dowel PCD24.5 |
| H850A1_3L_2-1 | H850A1_3L_2-1_1_COTS | 9 | 15 | yes | 27460 → 27273 | J3 output: 6xM3 PCD24.0 -> 6xM3 PCD27.0 + 3xØ3.0 dowel PCD24.5; J8 output: 6xM3 PCD24.0 -> 6xM3 PCD27.0 + 3xØ3.0 dowel PCD24.5 |
| H850A1_3L_3-1 | H850A1_3L_3-1_1_COTS | 12 | 18 | yes | 23962 → 23505 | J4 output: 6xM3 PCD24.0 -> 6xM3 PCD27.0 + 3xØ3.0 dowel PCD24.5 |
| H850A1_3L_2-2 | H850A1_3L_2-2_1_COTS | 2 | 4 | yes | 1271 → 1177 |  |
| H850A1_2L-1 | H850A1_2L-1_1_COTS | 20 | 27 | yes | 85577 → 84999 | J5 output: 8xM3 PCD24.0 -> 6xM4 PCD24.0 + 3xØ4.0 dowel PCD24.0 |
| H850A1_2L-2 | H850A1_2L-2_1_COTS | 12 | 15 | yes | 3876 → 3586 | J11 output: 6xM3 PCD24.0 -> 6xM3 PCD27.0 + 3xØ3.0 dowel PCD24.5; J12 output: 6xM3 PCD24.0 -> 6xM3 PCD27.0 + 3xØ3.0 dowel PCD24.5; J6 output: 6xM3 PCD24.0 -> 6xM3 PCD27.0 + 3xØ3.0 dowel PCD24.5; J7 output: 6xM3 PCD24.0 -> 6xM3 PCD27.0 + 3xØ3.0 dowel PCD24.5 |
| H850A1_3R_3-1 | H850A1_3R_3-1_1_COTS | 12 | 18 | yes | 23961 → 23500 | J9 output: 6xM3 PCD24.0 -> 6xM3 PCD27.0 + 3xØ3.0 dowel PCD24.5 |
| H850A1_2R-1 | H850A1_2R-1_1_COTS | 20 | 27 | yes | 85431 → 84980 | J10 output: 8xM3 PCD24.0 -> 6xM4 PCD24.0 + 3xØ4.0 dowel PCD24.0 |
| H850A1_6L_1-1 | H850A1_6L_1-1_1_COTS | 7 | 32 | yes | 25589 → 23959 | J13 output: 3xM3 PCD18.6 -> 6xM4 PCD24.0 + 3xØ4.0 dowel PCD19.0 |
| _L0007 | _L0007_1_COTS | 4 | 17 | yes | 11689 → 10661 |  |
| H850A1_6L_2-1 | H850A1_6L_2-1_1_COTS | 6 | 15 | yes | 6838 → 6059 | J14 output: 3xM3 PCD18.6 -> 6xM4 PCD24.0 + 3xØ4.0 dowel PCD19.0; J18 output: 3xM3 PCD18.6 -> 6xM4 PCD24.0 + 3xØ4.0 dowel PCD19.0 |
| H850A1_6L_3-1 | H850A1_6L_3-1_1_COTS | 7 | 32 | yes | 11248 → 10551 | J15 output: 3xM3 PCD18.6 -> 6xM4 PCD24.0 + 3xØ4.0 dowel PCD19.0 |
| H850A1_6L_2-3 | H850A1_6L_2-3_1_COTS | 2 | 5 | yes | 1291 → 1155 |  |
| FOREARM_OUTSIDE_L | FOREARM_OUTSIDE_L_1_COTS | 3 | 15 | yes | 33353 → 32293 | J16 output: 3xM3 PCD18.6 -> 6xM4 PCD24.0 + 3xØ4.0 dowel PCD19.0 |
| H850A1_6L_1-10 | H850A1_6L_1-10_1_COTS | 7 | 32 | yes | 25586 → 23957 | J17 output: 3xM3 PCD18.6 -> 6xM4 PCD24.0 + 3xØ4.0 dowel PCD19.0 |
| _R0003 | _R0003_1_COTS | 4 | 17 | yes | 11691 → 10664 |  |
| H850A1_6L_3-1 | H850A1_6L_3-1_12_COTS | 7 | 32 | yes | 11248 → 9417 | J19 output: 3xM3 PCD18.6 -> 6xM4 PCD24.0 + 3xØ4.0 dowel PCD19.0; sequential boolean fallback, 3 tool(s) skipped |
| FOREARM_OUTSIDE_R | FOREARM_OUTSIDE_R_1_COTS | 3 | 15 | yes | 33358 → 32268 | J20 output: 3xM3 PCD18.6 -> 6xM4 PCD24.0 + 3xØ4.0 dowel PCD19.0 |

### Variant B

| Part (Creo name) | New name | Old holes plugged | New features cut | Valid solid | Volume mm³ before → after | Notes |
|---|---|---|---|---|---|---|
| H850A1_3L_1-1 | H850A1_3L_1-1_1_COTS | 14 | 27 | yes | 38369 → 37183 | J0 output: 8xM3 PCD24.0 -> 6xM4 PCD30.4 + 3xØ4.0 dowel PCD30.4 |
| H850A1_4-2 | H850A1_4-2_1_COTS | 6 | 1 | yes | 15222 → 14843 |  |
| H850A1_3R_1-1 | H850A1_3R_1-1_1_COTS | 14 | 27 | yes | 38372 → 37104 | J1 output: 8xM3 PCD24.0 -> 6xM4 PCD30.4 + 3xØ4.0 dowel PCD30.4 |
| H850A1_4-5 | H850A1_4-5_1_COTS | 6 | 1 | yes | 15349 → 14969 |  |
| H850A1_4-1 | H850A1_4-1_1_COTS | 6 | 15 | yes | 39618 → 39735 | J2 output: 6xM3 PCD24.0 -> 6xM3 PCD27.0 + 3xØ3.0 dowel PCD24.5 |
| H850A1_3L_2-1 | H850A1_3L_2-1_1_COTS | 9 | 15 | yes | 27460 → 27273 | J3 output: 6xM3 PCD24.0 -> 6xM3 PCD27.0 + 3xØ3.0 dowel PCD24.5; J8 output: 6xM3 PCD24.0 -> 6xM3 PCD27.0 + 3xØ3.0 dowel PCD24.5 |
| H850A1_3L_3-1 | H850A1_3L_3-1_1_COTS | 12 | 18 | yes | 23962 → 22918 | J4 output: 6xM3 PCD24.0 -> 6xM3 PCD27.0 + 3xØ3.0 dowel PCD24.5 |
| H850A1_3L_2-2 | H850A1_3L_2-2_1_COTS | 2 | 4 | yes | 1271 → 1177 |  |
| H850A1_2L-1 | H850A1_2L-1_1_COTS | 20 | 27 | yes | 85577 → 85007 | J5 output: 8xM3 PCD24.0 -> 6xM4 PCD30.4 + 3xØ4.0 dowel PCD30.4 |
| H850A1_2L-2 | H850A1_2L-2_1_COTS | 12 | 15 | yes | 3876 → 3586 | J11 output: 6xM3 PCD24.0 -> 6xM3 PCD27.0 + 3xØ3.0 dowel PCD24.5; J12 output: 6xM3 PCD24.0 -> 6xM3 PCD27.0 + 3xØ3.0 dowel PCD24.5; J6 output: 6xM3 PCD24.0 -> 6xM3 PCD27.0 + 3xØ3.0 dowel PCD24.5; J7 output: 6xM3 PCD24.0 -> 6xM3 PCD27.0 + 3xØ3.0 dowel PCD24.5 |
| H850A1_3R_3-1 | H850A1_3R_3-1_1_COTS | 12 | 18 | yes | 23961 → 22917 | J9 output: 6xM3 PCD24.0 -> 6xM3 PCD27.0 + 3xØ3.0 dowel PCD24.5 |
| H850A1_2R-1 | H850A1_2R-1_1_COTS | 20 | 27 | yes | 85431 → 84993 | J10 output: 8xM3 PCD24.0 -> 6xM4 PCD30.4 + 3xØ4.0 dowel PCD30.4 |
| H850A1_6L_1-1 | H850A1_6L_1-1_1_COTS | 7 | 32 | yes | 25589 → 23959 | J13 output: 3xM3 PCD18.6 -> 6xM4 PCD24.0 + 3xØ4.0 dowel PCD19.0 |
| _L0007 | _L0007_1_COTS | 4 | 17 | yes | 11689 → 10661 |  |
| H850A1_6L_2-1 | H850A1_6L_2-1_1_COTS | 6 | 15 | yes | 6838 → 6059 | J14 output: 3xM3 PCD18.6 -> 6xM4 PCD24.0 + 3xØ4.0 dowel PCD19.0; J18 output: 3xM3 PCD18.6 -> 6xM4 PCD24.0 + 3xØ4.0 dowel PCD19.0 |
| H850A1_6L_3-1 | H850A1_6L_3-1_1_COTS | 7 | 32 | yes | 11248 → 10551 | J15 output: 3xM3 PCD18.6 -> 6xM4 PCD24.0 + 3xØ4.0 dowel PCD19.0 |
| H850A1_6L_2-3 | H850A1_6L_2-3_1_COTS | 2 | 5 | yes | 1291 → 1155 |  |
| FOREARM_OUTSIDE_L | FOREARM_OUTSIDE_L_1_COTS | 3 | 15 | yes | 33353 → 32293 | J16 output: 3xM3 PCD18.6 -> 6xM4 PCD24.0 + 3xØ4.0 dowel PCD19.0 |
| H850A1_6L_1-10 | H850A1_6L_1-10_1_COTS | 7 | 32 | yes | 25586 → 23957 | J17 output: 3xM3 PCD18.6 -> 6xM4 PCD24.0 + 3xØ4.0 dowel PCD19.0 |
| _R0003 | _R0003_1_COTS | 4 | 17 | yes | 11691 → 10664 |  |
| H850A1_6L_3-1 | H850A1_6L_3-1_12_COTS | 7 | 32 | yes | 11248 → 9417 | J19 output: 3xM3 PCD18.6 -> 6xM4 PCD24.0 + 3xØ4.0 dowel PCD19.0; sequential boolean fallback, 3 tool(s) skipped |
| FOREARM_OUTSIDE_R | FOREARM_OUTSIDE_R_1_COTS | 3 | 15 | yes | 33358 → 32268 | J20 output: 3xM3 PCD18.6 -> 6xM4 PCD24.0 + 3xØ4.0 dowel PCD19.0 |

Shared Creo part definitions (for example the hip-yaw bracket `H850A1_3L_2`, used for both J04 and J09) are modified once, with one consistent clocking, so left and right stay interchangeable.

## 6. New parts

**Variant A:** ROBSTRIDE_RS00 ×9, ROBSTRIDE_RS05 ×8, ROBSTRIDE_RS06 ×4

| Shim | Joint | Thickness mm | ID mm | OD mm |
|---|---|---|---|---|
| SHIM_J00 | J00 | 1.25 | 38.2 | 87.2 |
| SHIM_J01 | J01 | 1.25 | 38.2 | 87.2 |
| SHIM_J03 | J03 | 0.75 | 35.8 | 57.2 |
| SHIM_J04 | J04 | 0.75 | 35.8 | 57.2 |
| SHIM_J05 | J05 | 1.25 | 38.2 | 87.2 |
| SHIM_J06 | J06 | 0.75 | 35.8 | 57.2 |
| SHIM_J07 | J07 | 0.75 | 35.8 | 57.2 |
| SHIM_J08 | J08 | 0.75 | 35.8 | 57.2 |
| SHIM_J09 | J09 | 0.75 | 35.8 | 57.2 |
| SHIM_J10 | J10 | 1.25 | 38.2 | 87.2 |
| SHIM_J11 | J11 | 0.75 | 35.8 | 57.2 |
| SHIM_J12 | J12 | 0.75 | 35.8 | 57.2 |

Removed from the assembly: 64 original actuator screws, plus all 21 JoyIn modules.

**Variant B:** ROBSTRIDE_RS00 ×9, ROBSTRIDE_RS03 ×4, ROBSTRIDE_RS05 ×8

| Shim | Joint | Thickness mm | ID mm | OD mm |
|---|---|---|---|---|
| SHIM_J00 | J00 | 2.25 | 47.2 | 102.0 |
| SHIM_J01 | J01 | 2.25 | 47.2 | 102.0 |
| SHIM_J03 | J03 | 0.75 | 35.8 | 57.2 |
| SHIM_J04 | J04 | 0.75 | 35.8 | 57.2 |
| SHIM_J05 | J05 | 2.25 | 47.2 | 102.0 |
| SHIM_J06 | J06 | 0.75 | 35.8 | 57.2 |
| SHIM_J07 | J07 | 0.75 | 35.8 | 57.2 |
| SHIM_J08 | J08 | 0.75 | 35.8 | 57.2 |
| SHIM_J09 | J09 | 0.75 | 35.8 | 57.2 |
| SHIM_J10 | J10 | 2.25 | 47.2 | 102.0 |
| SHIM_J11 | J11 | 0.75 | 35.8 | 57.2 |
| SHIM_J12 | J12 | 0.75 | 35.8 | 57.2 |

Removed from the assembly: 64 original actuator screws, plus all 21 JoyIn modules.

## 7. Interference after conversion (actual RobStride solids against the modified assembly)

Clashes are reported only where the overlap exceeds 2 mm³. Depth is measured from the output face into the actuator. These parts need envelope changes in Creo: pockets, reliefs or re-shaped walls. A STEP-level boolean is not appropriate for them.

**Disposition by cause**

| Cause | Joints | Parts | Action |
|---|---|---|---|
| 55 N·m class: RS06 is Ø87 with flange PCD82 (RS03 Ø101 / PCD98) where JoyIn was Ø57 | J00, J01, J05, J10 | hip frame `H850A1_4-1`, hip brackets `H850A1_4-2/4-5/4-3`, pelvis covers `KUANQIAN`, `KUANHOU`, `IMU_SUPPORT`, `H850A1_5-1`, knee brackets `H850A1_3L_3-1/3R_3-1`, knee shells `_L0004/_L0005`, shank `H850A1_2L-1/2R-1` | Re-design the actuator seats and covers around the larger housing. The pelvis width and knee shell outline grow. Re-check the hip-pitch range of motion. |
| 25 N·m class: RS00 is 1.3 mm deeper than JoyIn, and its rear cover and connector boss reach the adjacent part | J02–J04, J06–J09, J11, J12 | `BATTERY_HOUSING1`, `A003`, `_L0001/_R0001`, `_L0003`, `_0001/_0003/_0005/_0007`, `H850A1_3L_2-1` | Add a local rear pocket of about 2 mm, or move the cover. For the waist, add a relief in the battery housing. |
| 10 N·m class: RS05 output centre boss and dowel pins go below the output face (negative depth, < 100 mm³) | J13–J20 | the links on the output side | Add a centre relief of about Ø10 × 1.5 mm in each link. |
| 10 N·m class: the RS05 body and lugs are a different shape from JoyIn | J13–J20 | shoulder brackets `_L0007/_R0003`, `A001/A002`, arm covers | Re-pocket the brackets and covers locally. |

### Variant A

| Joint | COTS | Interfering part | Overlap mm³ | Depth mm | Radius mm |
|---|---|---|---|---|---|
| J00 | RS06 | H850A1_4-1 | 14892 | 37.6 | 1.3 |
| J00 | RS06 | H850A1_4-2 | 10569 | 12.6 | 0.1 |
| J00 | RS06 | IMU_SUPPORT | 774 | 43.2 | 33.1 |
| J00 | RS06 | KUANQIAN | 1662 | 25.5 | 19.8 |
| J00 | RS06 | KUANHOU | 1403 | 25.6 | 24.7 |
| J00 | RS06 | H850A1_5-1 | 208 | 31.3 | 40.9 |
| J00 | RS06 | _L0001 | 179 | 8.2 | 13.1 |
| J00 | RS06 | _L0002 | 18 | 10.4 | 49.0 |
| J01 | RS06 | H850A1_4-1 | 14853 | 37.5 | 1.3 |
| J01 | RS06 | H850A1_4-5 | 10696 | 12.6 | 0.1 |
| J01 | RS06 | H850A1_4-3 | 323 | 4.3 | 29.2 |
| J01 | RS06 | IMU_SUPPORT | 782 | 43.2 | 33.4 |
| J01 | RS06 | KUANQIAN | 1662 | 25.5 | 19.8 |
| J01 | RS06 | KUANHOU | 1403 | 25.6 | 25.1 |
| J01 | RS06 | H850A1_5-1 | 191 | 31.3 | 40.9 |
| J01 | RS06 | H850A1_3R_1-1 | 1943 | 12.0 | 14.0 |
| J01 | RS06 | _R0001 | 184 | 8.2 | 13.1 |
| J01 | RS06 | _L0002 | 18 | 10.6 | 49.0 |
| J02 | RS00 | BATTERY_HOUSING1 | 6020 | 49.9 | 0.0 |
| J02 | RS00 | A003 | 311 | 47.2 | 1.3 |
| J03 | RS00 | H850A1_3L_1-1 | 6 | 1.6 | 24.8 |
| J03 | RS00 | _L0001 | 534 | 51.5 | 0.0 |
| J04 | RS00 | H850A1_3L_2-1 | 1074 | 51.6 | 15.4 |
| J04 | RS00 | _L0003 | 60 | 27.7 | 6.7 |
| J05 | RS06 | H850A1_3L_3-1 | 8192 | 16.2 | 4.6 |
| J05 | RS06 | _L0004 | 4601 | 20.7 | 21.0 |
| J05 | RS06 | _L0005 | 6438 | 18.3 | 13.6 |
| J05 | RS06 | H850A1_2L-1 | 2535 | 17.3 | 14.6 |
| J05 | RS06 | _0001 | 2 | 33.2 | 41.0 |
| J06 | RS00 | H850A1_2L-1 | 6 | 1.6 | 25.2 |
| J06 | RS00 | H850A1_2L-2 | 13 | 0.0 | 0.2 |
| J06 | RS00 | _0001 | 825 | 51.8 | 14.4 |
| J06 | RS00 | _0003 | 1465 | 51.5 | 14.2 |
| J07 | RS00 | H850A1_2L-1 | 6 | 1.6 | 45.8 |
| J07 | RS00 | H850A1_2L-2 | 13 | 0.0 | 60.0 |
| J07 | RS00 | _0001 | 825 | 51.8 | 61.7 |
| J07 | RS00 | _0003 | 1465 | 51.5 | 61.7 |
| J08 | RS00 | H850A1_3R_1-1 | 6 | 1.6 | 24.8 |
| J08 | RS00 | _R0001 | 555 | 51.2 | 0.0 |
| J09 | RS00 | H850A1_3L_2-1 | 1074 | 51.6 | 15.4 |
| J09 | RS00 | _L0003 | 60 | 27.7 | 6.7 |
| J10 | RS06 | H850A1_3R_3-1 | 8485 | 16.2 | 5.0 |
| J10 | RS06 | _L0005 | 6529 | 18.3 | 13.0 |
| J10 | RS06 | _L0004 | 4783 | 20.8 | 21.0 |
| J10 | RS06 | H850A1_2R-1 | 2837 | 17.4 | 38.2 |
| J10 | RS06 | _0005 | 2 | 35.1 | 40.9 |
| J11 | RS00 | H850A1_2R-1 | 6 | 1.6 | 25.2 |
| J11 | RS00 | _0005 | 827 | 51.8 | 14.3 |
| J11 | RS00 | _0007 | 1462 | 51.5 | 14.2 |
| J12 | RS00 | H850A1_2R-1 | 6 | 1.6 | 79.8 |
| J12 | RS00 | _0005 | 827 | 51.8 | 61.7 |
| J12 | RS00 | _0007 | 1462 | 51.5 | 61.7 |
| J13 | RS05 | A002 | 440 | 20.5 | 21.6 |
| J13 | RS05 | BACK | 33 | 5.6 | 22.5 |
| J13 | RS05 | A001 | 211 | 13.5 | 0.7 |
| J13 | RS05 | _L0007 | 1537 | 9.1 | 0.0 |
| J13 | RS05 | H850A1_6L_1-1 | 82 | -1.5 | 0.6 |
| J14 | RS05 | H850A1_6L_1-1 | 29 | 18.6 | 22.8 |
| J14 | RS05 | SHOULDER_ROLL_COVER_L | 268 | 22.2 | 11.0 |
| J14 | RS05 | H850A1_6L_2-1 | 88 | -0.9 | 0.1 |
| J15 | RS05 | H850A1_6L_2-1 | 517 | 43.7 | 0.0 |
| J15 | RS05 | H850A1_6L_2-3 | 46 | 3.7 | 21.1 |
| J15 | RS05 | UPPER_ARM_FRONT_COVER_L | 102 | 11.3 | 21.4 |
| J15 | RS05 | UPPER_ARM_BACK_COVER_L | 215 | 24.8 | 11.5 |
| J15 | RS05 | H850A1_6L_3-1 | 101 | -1.5 | 1.8 |
| J16 | RS05 | H850A1_6L_3-1 | 1263 | 13.3 | 6.0 |
| J16 | RS05 | H850A1_6L_1-2 | 244 | 43.7 | 0.0 |
| J16 | RS05 | UPPERARMYAW_FRONTCOVER_L | 110 | 22.7 | 14.7 |
| J16 | RS05 | UPPERARMYAW_BACKCOVER_L | 219 | 22.7 | 14.7 |
| J16 | RS05 | FOREARM_OUTSIDE_L | 199 | -1.4 | 0.1 |
| J17 | RS05 | A002 | 440 | 20.5 | 21.5 |
| J17 | RS05 | A001-00 | 211 | 13.5 | 0.7 |
| J17 | RS05 | BACK | 33 | 5.6 | 22.5 |
| J17 | RS05 | _R0003 | 1540 | 9.1 | 0.0 |
| J17 | RS05 | H850A1_6L_1-10 | 28 | -1.5 | 0.7 |
| J18 | RS05 | H850A1_6L_1-10 | 35 | 18.5 | 22.8 |
| J18 | RS05 | SHOULDER_ROLL_COVER_R | 266 | 22.2 | 11.0 |
| J18 | RS05 | H850A1_6L_2-1 | 138 | -0.9 | 0.1 |
| J19 | RS05 | H850A1_6L_2-1 | 517 | 43.7 | 0.0 |
| J19 | RS05 | H850A1_6L_2-3 | 46 | 3.7 | 21.1 |
| J19 | RS05 | UPPER_ARM_FRONT_COVER_R | 102 | 11.2 | 21.4 |
| J19 | RS05 | UPPER_ARM_BACK_COVER_R | 215 | 24.8 | 11.5 |
| J19 | RS05 | H850A1_6L_3-1_12 | 47 | -1.5 | 3.6 |
| J20 | RS05 | H850A1_6L_3-1_12 | 1263 | 13.3 | 6.0 |
| J20 | RS05 | H850A1_6L_1-2 | 244 | 43.7 | 0.0 |
| J20 | RS05 | UPPERARMYAW_FRONTCOVER_L | 110 | 22.8 | 14.7 |
| J20 | RS05 | UPPERARMYAW_BACKCOVER_L | 219 | 22.5 | 14.7 |

### Variant B

| Joint | COTS | Interfering part | Overlap mm³ | Depth mm | Radius mm |
|---|---|---|---|---|---|
| J00 | RS03 | H850A1_4-1 | 17604 | 41.0 | 1.7 |
| J00 | RS03 | H850A1_4-2 | 10876 | 12.6 | 0.1 |
| J00 | RS03 | IMU_SUPPORT | 2334 | 46.3 | 33.4 |
| J00 | RS03 | SHELL-1-SOLID1_IMU | 285 | 52.0 | 38.1 |
| J00 | RS03 | _1-SOLID1_IMU00 | 84 | 52.3 | 38.5 |
| J00 | RS03 | YAODAI | 106 | 32.8 | 50.5 |
| J00 | RS03 | KUANQIAN | 5329 | 36.4 | 21.1 |
| J00 | RS03 | KUANHOU | 4465 | 36.6 | 26.4 |
| J00 | RS03 | H850A1_5-1 | 1524 | 40.8 | 45.0 |
| J00 | RS03 | H850A1_3L_1-1 | 3 | 0.0 | 0.1 |
| J00 | RS03 | _L0001 | 7013 | 13.0 | 0.1 |
| J00 | RS03 | _L0002 | 105 | 15.9 | 47.0 |
| J01 | RS03 | H850A1_4-1 | 17588 | 40.7 | 1.8 |
| J01 | RS03 | H850A1_4-5 | 11008 | 12.6 | 0.1 |
| J01 | RS03 | H850A1_4-3 | 407 | 3.6 | 29.2 |
| J01 | RS03 | IMU_SUPPORT | 2449 | 46.3 | 33.5 |
| J01 | RS03 | SHELL-1-SOLID1_IMU | 326 | 52.0 | 38.1 |
| J01 | RS03 | YAODAI | 106 | 32.8 | 50.5 |
| J01 | RS03 | KUANQIAN | 5611 | 36.4 | 21.1 |
| J01 | RS03 | KUANHOU | 4340 | 36.6 | 26.4 |
| J01 | RS03 | H850A1_5-1 | 1508 | 40.8 | 45.0 |
| J01 | RS03 | H850A1_3R_1-1 | 3069 | 14.9 | 19.0 |
| J01 | RS03 | _R0001 | 6886 | 13.3 | 0.1 |
| J01 | RS03 | _L0002 | 105 | 15.9 | 47.1 |
| J02 | RS00 | BATTERY_HOUSING1 | 6020 | 49.9 | 0.0 |
| J02 | RS00 | A003 | 311 | 47.2 | 1.3 |
| J03 | RS00 | H850A1_3L_1-1 | 6 | 1.6 | 24.8 |
| J03 | RS00 | _L0001 | 534 | 51.5 | 0.0 |
| J04 | RS00 | H850A1_3L_2-1 | 1074 | 51.6 | 15.4 |
| J04 | RS00 | _L0003 | 60 | 27.7 | 6.7 |
| J05 | RS03 | H850A1_3L_3-1 | not computed (boolean timeout); check in CAD | — | — |
| J05 | RS03 | _L0004 | 6232 | 21.2 | 23.7 |
| J05 | RS03 | _L0005 | 8236 | 20.8 | 14.8 |
| J05 | RS03 | _L0006 | 5357 | 45.8 | 0.0 |
| J05 | RS03 | _M3X60001_21_1 | 10 | 44.5 | 51.1 |
| J05 | RS03 | H850A1_2L-1 | 4234 | 22.2 | 19.3 |
| J05 | RS03 | _0001 | 903 | 37.0 | 35.5 |
| J05 | RS03 | _0002 | 186 | 34.6 | 47.2 |
| J06 | RS00 | H850A1_2L-1 | 6 | 1.6 | 25.2 |
| J06 | RS00 | H850A1_2L-2 | 13 | 0.0 | 0.2 |
| J06 | RS00 | _0001 | 825 | 51.8 | 14.4 |
| J06 | RS00 | _0003 | 1465 | 51.5 | 14.2 |
| J07 | RS00 | H850A1_2L-1 | 6 | 1.6 | 45.8 |
| J07 | RS00 | H850A1_2L-2 | 13 | 0.0 | 60.0 |
| J07 | RS00 | _0001 | 825 | 51.8 | 61.7 |
| J07 | RS00 | _0003 | 1465 | 51.5 | 61.7 |
| J08 | RS00 | H850A1_3R_1-1 | 6 | 1.6 | 24.8 |
| J08 | RS00 | _R0001 | 555 | 51.2 | 0.0 |
| J09 | RS00 | H850A1_3L_2-1 | 1074 | 51.6 | 15.4 |
| J09 | RS00 | _L0003 | 60 | 27.7 | 6.7 |
| J10 | RS03 | H850A1_3R_3-1 | not computed (boolean timeout); check in CAD | — | — |
| J10 | RS03 | _L0005 | 8424 | 22.2 | 15.4 |
| J10 | RS03 | _L0004 | 6143 | 21.2 | 23.6 |
| J10 | RS03 | _R0002 | 5299 | 45.8 | 0.0 |
| J10 | RS03 | H850A1_2R-1 | 5346 | 21.0 | 15.0 |
| J10 | RS03 | _0005 | 679 | 38.0 | 34.9 |
| J10 | RS03 | _0006 | 720 | 22.8 | 47.1 |
| J11 | RS00 | H850A1_2R-1 | 6 | 1.6 | 25.2 |
| J11 | RS00 | _0005 | 827 | 51.8 | 14.3 |
| J11 | RS00 | _0007 | 1462 | 51.5 | 14.2 |
| J12 | RS00 | H850A1_2R-1 | 6 | 1.6 | 79.8 |
| J12 | RS00 | _0005 | 827 | 51.8 | 61.7 |
| J12 | RS00 | _0007 | 1462 | 51.5 | 61.7 |
| J13 | RS05 | A002 | 440 | 20.5 | 21.6 |
| J13 | RS05 | BACK | 33 | 5.6 | 22.5 |
| J13 | RS05 | A001 | 211 | 13.5 | 0.7 |
| J13 | RS05 | _L0007 | 1537 | 9.1 | 0.0 |
| J13 | RS05 | H850A1_6L_1-1 | 82 | -1.5 | 0.6 |
| J14 | RS05 | H850A1_6L_1-1 | 29 | 18.6 | 22.8 |
| J14 | RS05 | SHOULDER_ROLL_COVER_L | 268 | 22.2 | 11.0 |
| J14 | RS05 | H850A1_6L_2-1 | 88 | -0.9 | 0.1 |
| J15 | RS05 | H850A1_6L_2-1 | 517 | 43.7 | 0.0 |
| J15 | RS05 | H850A1_6L_2-3 | 46 | 3.7 | 21.1 |
| J15 | RS05 | UPPER_ARM_FRONT_COVER_L | 102 | 11.3 | 21.4 |
| J15 | RS05 | UPPER_ARM_BACK_COVER_L | 215 | 24.8 | 11.5 |
| J15 | RS05 | H850A1_6L_3-1 | 101 | -1.5 | 1.8 |
| J16 | RS05 | H850A1_6L_3-1 | 1263 | 13.3 | 6.0 |
| J16 | RS05 | H850A1_6L_1-2 | 244 | 43.7 | 0.0 |
| J16 | RS05 | UPPERARMYAW_FRONTCOVER_L | 110 | 22.7 | 14.7 |
| J16 | RS05 | UPPERARMYAW_BACKCOVER_L | 219 | 22.7 | 14.7 |
| J16 | RS05 | FOREARM_OUTSIDE_L | 199 | -1.4 | 0.1 |
| J17 | RS05 | A002 | 440 | 20.5 | 21.5 |
| J17 | RS05 | A001-00 | 211 | 13.5 | 0.7 |
| J17 | RS05 | BACK | 33 | 5.6 | 22.5 |
| J17 | RS05 | _R0003 | 1540 | 9.1 | 0.0 |
| J17 | RS05 | H850A1_6L_1-10 | 28 | -1.5 | 0.7 |
| J18 | RS05 | H850A1_6L_1-10 | 35 | 18.5 | 22.8 |
| J18 | RS05 | SHOULDER_ROLL_COVER_R | 266 | 22.2 | 11.0 |
| J18 | RS05 | H850A1_6L_2-1 | 138 | -0.9 | 0.1 |
| J19 | RS05 | H850A1_6L_2-1 | 517 | 43.7 | 0.0 |
| J19 | RS05 | H850A1_6L_2-3 | 46 | 3.7 | 21.1 |
| J19 | RS05 | UPPER_ARM_FRONT_COVER_R | 102 | 11.2 | 21.4 |
| J19 | RS05 | UPPER_ARM_BACK_COVER_R | 215 | 24.8 | 11.5 |
| J19 | RS05 | H850A1_6L_3-1_12 | 47 | -1.5 | 3.6 |
| J20 | RS05 | H850A1_6L_3-1_12 | 1263 | 13.3 | 6.0 |
| J20 | RS05 | H850A1_6L_1-2 | 244 | 43.7 | 0.0 |
| J20 | RS05 | UPPERARMYAW_FRONTCOVER_L | 110 | 22.8 | 14.7 |
| J20 | RS05 | UPPERARMYAW_BACKCOVER_L | 219 | 22.5 | 14.7 |

## 8. Rear-support fasteners

These JoyIn modules were also held by screws into the rear or side of the housing. Their positions do not match the RobStride rear threads (RS05 4×M3 PCD38.5, RS00 4×M3 PCD38, RS06 4×M4 PCD62, RS03 4×M4 PCD72). The screws are kept in the CAD so the support parts stay visible. In Creo, re-drill them to the RobStride rear pattern or remove them.

| Joint | Count | Threads | Assembly |
|---|---|---|---|
| J00 | 14 | 14×M3 | 000_HIP_ASM |
| J01 | 14 | 14×M3 | 000_HIP_ASM |
| J03 | 4 | 4×M3 | 000_LEFT_LEG_ASM / 00_H850A1_3L_ASM_1_ASM / H850A1_3L_1_ASM_1_ASM |
| J04 | 2 | 2×M3 | 000_LEFT_LEG_ASM / 00_H850A1_3L_ASM_1_ASM / H850A1_3L_2_ASM_1_ASM |
| J05 | 4 | 4×M3 | 000_LEFT_LEG_ASM / 00_H850A1_3L_ASM_1_ASM / H850A1_3L_3_ASM_1_ASM |
| J06 | 2 | 2×M3 | 000_LEFT_LEG_ASM / 00_H850A1_2L_ASM_1_ASM |
| J07 | 2 | 2×M3 | 000_LEFT_LEG_ASM / 00_H850A1_2L_ASM_1_ASM |
| J08 | 4 | 4×M3 | 000_RIGHT_LEG_ASM / 00_H850A1_3R_ASM_1_ASM / H850A1_3R_1_ASM_1_ASM |
| J09 | 2 | 2×M3 | 000_RIGHT_LEG_ASM / 00_H850A1_3R_ASM_1_ASM / H850A1_3L_2_ASM_1_ASM |
| J10 | 4 | 4×M3 | 000_RIGHT_LEG_ASM / 00_H850A1_3R_ASM_1_ASM / H850A1_3R_3_ASM_1_ASM |
| J11 | 2 | 2×M3 | 000_RIGHT_LEG_ASM / 00_H850A1_2R_ASM_1_ASM |
| J12 | 2 | 2×M3 | 000_RIGHT_LEG_ASM / 00_H850A1_2R_ASM_1_ASM |
| J14 | 10 | 4×M3, 6×M2.5 | 000_LEFT_ARM_ASM / H850A1_6L_1_ASM_1_ASM |
| J15 | 4 | 4×M2.5 | 000_LEFT_ARM_ASM / H850A1_6L_2_ASM_1_ASM |
| J16 | 4 | 4×M2.5 | 000_LEFT_ARM_ASM / H850A1_6L_3_ASM_1_ASM |
| J18 | 10 | 4×M3, 6×M2.5 | 000_RIGHT_ARM_ASM / H850A1_6R_1_ASM_1_ASM |
| J19 | 4 | 4×M2.5 | 000_RIGHT_ARM_ASM / H850A1_6R_2_ASM_1_ASM |
| J20 | 4 | 4×M2.5 | 000_RIGHT_ARM_ASM / H850A1_6R_31_ASM |

## 9. Open issues and required actions

1. **Torque and speed:** see §2. Re-run the gait and torque study, or adopt the secondary-reduction plan, before freezing the link interface.
2. **Envelope redesign (Creo):** every part listed in §7. The worst cases are the 55 N·m hip-pitch frame and brackets (`H850A1_4-*`), the pelvis covers (`KUANQIAN`, `KUANHOU`), the knee shells and the battery housing relief at the waist.
3. **Brackets flagged in §4:** the RobStride flange PCD falls outside the bracket material, so the screws have nothing to bite into. The worst case is RS06 PCD82 against the original Ø57 seat. These need new bracket geometry, not just re-drilling.
4. **Electrical:** RobStride is rated 48 V nominal (15–60 V), CAN 2.0 at 1 Mbps (extended frames), with an XT30(2+2) power/CAN connector. Re-design the harness and connector clocking, check the battery voltage and current (RS06 peak phase current 57 A) and the CAN bus topology, and port the firmware to the RobStride protocol.
5. **Connector clocking:** each actuator is clocked to its bolt pattern only. Check the cable exit against the links in Creo.
6. **Rotor angle:** the output-disc angle in the vendor STEP is arbitrary. The pattern phase used here is the one shown on the vendor drawing.
7. **Joint zero and limits:** re-calibrate the encoder offsets. The mechanical stops are unchanged.
8. **Creo native files:** `mechanical/20261012/*.prt/*.asm` are not edited, because the format is proprietary and needs Creo. Implement each change in Creo using the STEP references in this package, then re-export the master assembly.

## 10. Package contents

| Path | Content |
|---|---|
| `assembly/eve_bot_mini_3_0_cots_rs06.stp` | Variant A full assembly (RobStride parts, modified parts, shims, old screws removed) |
| `assembly/eve_bot_mini_3_0_cots_rs03.stp` | Variant B full assembly |
| `mechanical/20261012_cots/parts_rs06/`, `parts_rs03/` | Modified-part STEP references (`<PART>_COTS.step`) |
| `mechanical/20261012_cots/report_*.json`, `*.csv` | Machine-readable change data |
| `mechanical/20261012_cots/img_rs06/`, `img_rs03/` | Joint renders (diagnostic) |
| `mechanical/20261012_cots/tools/` | Scripts that regenerate everything from the baseline STEP (Python 3.11, cadquery-ocp 7.8.1) |
