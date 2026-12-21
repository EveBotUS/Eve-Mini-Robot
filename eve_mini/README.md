# Eve Mini: COTS Production Package (variant B)

Rev A · 2026-12-21 · Preliminary, for engineering and procurement review

Eve Mini is a commercial derivative of the Zeroth Bridge (Eve Bot Mini 3.0) open-source humanoid. In this package, the in-house JoyIn joint modules are replaced by commercial off-the-shelf (COTS) actuators.

## Executive summary

- **No COTS actuator is a drop-in match.** The original 10, 25 and 55 N·m modules are JoyIn in-house parts and are not for sale. The best match is a single-vendor RobStride set, all 48 V and CAN-FD:

  | Class | Replacement | Qty | What it does not match |
  |---|---|---|---|
  | 10 N·m | RS00 | 8 | Outline, mounting and mass |
  | 25 N·m | RS10P | 9 | Speed only (125 vs 174 rpm); outline is close |
  | 55 N·m | RS03 | 4 | Outline, mounting and mass |

  All three meet voltage, protocol, rated torque and peak torque.
- **Mass and size:** the actuators are about 2× heavier per N·m than JoyIn's. The robot goes from about 10 kg to about 14.5 kg, and every actuator-carrying link needs modification. The hip and knee need a redesign for the Ø98 RS03.
- **BOM cost:** about **$6,200 per robot at 100 units** and about **$4,330 at 1k**. Non-recurring engineering (NRE) is about **$309k** (tooling, PCB, certification, design).
- **Electrical:** the original topology is kept, with a COTS RobStride power board, 4 CAN-FD buses and a 500 Hz host loop. A custom main board carries the HPM5E31 MCU and an RK3588 SoM.

## Contents

| Folder | Deliverable |
|---|---|
| [`actuators/COTS_Actuator_Selection.md`](actuators/COTS_Actuator_Selection.md) | 1. Vendor research, including Alibaba; compliance matrix; recommendation |
| [`bom/Eve_Mini_BOM_variantB.xlsx`](bom/Eve_Mini_BOM_variantB.xlsx) | 2. Production BOM (see below) |
| [`mechanical/`](mechanical/README.md) | 3. COTS assembly STEP, actuator layout, 6 adapter parts with drawings, interference report |
| [`electrical/`](electrical/README.md) | 4. Block diagram, power tree and budget, CAN topology and load, power-entry and CAN-FD schematics, harness list |
| [`tools/`](tools/) | Python/OpenCascade scripts that regenerate everything above |

The BOM workbook has these sheets:

- Summary, with cost roll-ups at 100 and at 1k units, and NRE
- Actuators
- Mech-Make and Mech-Buy
- Electrical
- Harness
- Assembly-Test
- NRE
- Sources

Cell colours in the BOM: green cells hold quoted or list prices; yellow cells hold estimates that need an RFQ.

## BOM roll-up (USD per robot)

| Category | @100 | @1k |
|---|---|---|
| Actuators (21× RobStride, CAN-FD) | 2,343 | 2,062 |
| Mechanical, made parts (CNC, MJF, moulded at 1k) | 2,602 | 1,288 |
| Mechanical, bought parts | 45 | 29 |
| Electrical | 868 | 717 |
| Harness | 74 | 52 |
| Assembly and test | 270 | 185 |
| **Total** | **≈ 6,202** | **≈ 4,332** |

## Next steps

1. Send an RFQ to RobStride for the CAN-FD SKUs, POWERBOARD and Discharge Module, and request 2D drawings.
2. Re-run the simulation policies with the new masses and speed limits.
3. Redesign the pelvis, hip and knee around RS03. Redesign the arm shells around RS00.
4. Lay out the main-board PCB.
5. EVT build of 3 units.

## Notes

- `mechanical/eve_mini_cots_B.stp` is 374 MB. Store it with Git LFS or as a Release asset.
- Alibaba product pages blocked automated access, so the Alibaba prices are from search snippets.
- These source files were left unchanged:
  - `../EveMiniRobot.md`
  - `../assembly/eve_bot_mini_3_0_cots_rs03.stp`
  - `../assembly/eve_bot_mini_3_0_cots_rs06.stp`
