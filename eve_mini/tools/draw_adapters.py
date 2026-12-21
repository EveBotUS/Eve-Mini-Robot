"""Manufacturing drawings for the actuator interface adapters: DXF (CAM) + PDF/PNG sheet.
Reads ADAPTERS / CHOICE from build_cots.py so geometry stays single-sourced.
Usage: python draw_adapters.py <adapters_out_dir> <variant>
"""
import sys, os, math
OUT, VARIANT = sys.argv[1], sys.argv[2]
sys.argv = ["x", "a", "b", OUT, VARIANT]
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "build_cots.py")).read()
exec(src.split("# ----------------------------------------------------------------- geometry helpers")[0])
import ezdxf
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle
from matplotlib.backends.backend_pdf import PdfPages

MAT = {"stator": "Al 6061-T6, clear anodise", "rotor": "Al 7075-T6, hard anodise (torque path)"}
TOL = "General tol. ISO 2768-mK. PCD true position Ø0.05. Faces flat 0.02, parallel 0.03. Break edges 0.3x45°."


def hole_label(p):
    if p["kind"] == "clr":
        return f'{p["n"]}x Ø{p["d"]} THRU, CBORE Ø{p["cb"][0]} x {p["cb"][1]} DP (link side) on PCD {p["pcd"]}'
    if p["kind"] == "pin":
        return f'{p["n"]}x Ø{p["d"]} H7 THRU (dowel) on PCD {p["pcd"]}'
    return f'{p["n"]}x M3x0.5-6H THRU (tap drill Ø{p["d"]}) on PCD {p["pcd"]}'


def dxf(part_id, part, t, path):
    doc = ezdxf.new("R2010", setup=True); doc.units = ezdxf.units.MM
    for ln, col in (("OUTLINE", 7), ("HOLES", 1), ("CBORE", 3), ("CENTER", 4), ("TEXT", 2)):
        doc.layers.add(ln, color=col)
    m = doc.modelspace()
    m.add_circle((0, 0), part["od"] / 2, dxfattribs={"layer": "OUTLINE"})
    m.add_circle((0, 0), part["id"] / 2, dxfattribs={"layer": "OUTLINE"})
    for p in part["pats"]:
        m.add_circle((0, 0), p["pcd"] / 2, dxfattribs={"layer": "CENTER", "linetype": "CENTER"})
        for a in p["angles"]:
            x, y = p["pcd"] / 2 * math.cos(math.radians(a)), p["pcd"] / 2 * math.sin(math.radians(a))
            m.add_circle((x, y), p["d"] / 2, dxfattribs={"layer": "HOLES"})
            if p.get("cb"):
                m.add_circle((x, y), p["cb"][0] / 2, dxfattribs={"layer": "CBORE"})
    m.add_text(f"{part_id}  t={t}mm  {MAT[part_id.split('-')[-1]]}", dxfattribs={"layer": "TEXT", "height": 2.5}).set_placement((-part["od"] / 2, -part["od"] / 2 - 6))
    doc.saveas(path)


def sheet(pdf, part_id, part, t, rsname, cls):
    fig = plt.figure(figsize=(16.54, 11.69))  # A3 landscape
    ax = fig.add_axes([0.04, 0.22, 0.50, 0.72]); ax.set_aspect("equal"); ax.axis("off")
    R = part["od"] / 2
    ax.add_patch(Circle((0, 0), R, fill=False, lw=1.6)); ax.add_patch(Circle((0, 0), part["id"] / 2, fill=False, lw=1.6))
    colors = {"clr": "tab:red", "tap": "tab:blue", "pin": "tab:green"}
    for p in part["pats"]:
        ax.add_patch(Circle((0, 0), p["pcd"] / 2, fill=False, ls="-.", lw=0.6, color="gray"))
        for a in p["angles"]:
            x, y = p["pcd"] / 2 * math.cos(math.radians(a)), p["pcd"] / 2 * math.sin(math.radians(a))
            ax.add_patch(Circle((x, y), p["d"] / 2, fill=False, lw=1.1, color=colors[p["kind"]]))
            if p.get("cb"):
                ax.add_patch(Circle((x, y), p["cb"][0] / 2, fill=False, lw=0.8, ls="--", color=colors[p["kind"]]))
            ax.text(x * 1.0 + 0.0, y + p["d"] / 2 + 0.6, f"{a:g}°", fontsize=6, ha="center", color="dimgray")
    ax.plot([-R * 1.15, R * 1.15], [0, 0], "-.", color="gray", lw=0.5); ax.plot([0, 0], [-R * 1.15, R * 1.15], "-.", color="gray", lw=0.5)
    ax.annotate("", xy=(R, -R * 1.08), xytext=(-R, -R * 1.08), arrowprops=dict(arrowstyle="<->", lw=0.8))
    ax.text(0, -R * 1.13, f"Ø{part['od']}", ha="center", va="top", fontsize=10)
    ax.text(0, part["id"] / 2 * 0.2, f"Ø{part['id']} bore", ha="center", fontsize=8)
    ax.set_xlim(-R * 1.25, R * 1.25); ax.set_ylim(-R * 1.25, R * 1.2)
    ax.set_title("VIEW FROM LINK SIDE (counterbores visible)  — angles from +X, CCW", fontsize=10)
    # section
    ax2 = fig.add_axes([0.58, 0.62, 0.38, 0.30]); ax2.set_aspect("equal"); ax2.axis("off")
    ri = part["id"] / 2
    for sgn in (1, -1):
        ax2.add_patch(Rectangle((sgn * ri if sgn > 0 else -R, 0), R - ri, t, hatch="///", fill=False, lw=1.2))
    ax2.plot([-R * 1.1, R * 1.1], [t / 2, t / 2], "-.", color="gray", lw=0.4)
    ax2.text(R * 1.05, t / 2, f"t = {t}", va="center", fontsize=10)
    ax2.text(0, t + 1.5, "LINK SIDE", ha="center", fontsize=8); ax2.text(0, -2.5, f"{rsname} SIDE", ha="center", fontsize=8, va="top")
    ax2.set_xlim(-R * 1.2, R * 1.35); ax2.set_ylim(-6, t + 5); ax2.set_title("SECTION A-A (schematic)", fontsize=10)
    # notes
    ax3 = fig.add_axes([0.58, 0.22, 0.38, 0.38]); ax3.axis("off")
    lines = ["HOLE TABLE"] + [f"  {'RS' if p['kind']=='clr' else 'ORIG'}: {hole_label(p)}" for p in part["pats"]]
    lines += ["", "FASTENING"] + [f"  • {p['thread']}" for p in part["pats"]]
    lines += ["", "NOTES",
              f"  1. Material: {MAT[part_id.split('-')[-1]]}.",
              f"  2. {TOL}",
              "  3. RobStride-side pattern taken from vendor STEP (RobStride Product_Information, 2026-10/11 rev.).",
              "     Confirm against vendor 2D drawing before release.",
              "  4. ORIG pattern replicates the JoyIn module interface measured from eve_bot_mini_3_0.stp;",
              "     original link parts bolt on unchanged unless noted in FASTENING.",
              "  5. Screws: ISO 4762 / DIN 7984 class 12.9, Loctite 243, torque M3 1.6 N·m, M4 3.5 N·m.",
              "  6. Clocking: actuator connector orientation to be set at assembly; joint zero is calibrated in software."]
    ax3.text(0, 1, "\n".join(lines), va="top", fontsize=8.2, family="monospace", wrap=True)
    # title block
    ax4 = fig.add_axes([0.04, 0.03, 0.92, 0.14]); ax4.axis("off")
    ax4.add_patch(Rectangle((0, 0), 1, 1, fill=False, transform=ax4.transAxes, lw=1.5))
    tb = [("PART No.", part_id), ("TITLE", f"{cls} joint {part_id.split('-')[-1]} adapter — {rsname} → JoyIn interface"),
          ("PROJECT", "Eve Mini — COTS actuator variant " + VARIANT), ("SCALE", "NTS (use DXF for CAM)"),
          ("UNITS", "mm"), ("REV", "A — draft for review"), ("DATE", "2026-12-21"), ("STATUS", "PRELIMINARY - NOT FOR PRODUCTION")]
    for i, (k, v) in enumerate(tb):
        x = (i % 4) * 0.25; y = 0.55 if i < 4 else 0.08
        ax4.text(x + 0.01, y + 0.30, k, fontsize=7, color="gray", transform=ax4.transAxes)
        ax4.text(x + 0.01, y + 0.05, v, fontsize=9.5, transform=ax4.transAxes)
    pdf.savefig(fig); fig.savefig(os.path.join(OUT, part_id + ".png"), dpi=110); plt.close(fig)


os.makedirs(OUT, exist_ok=True)
with PdfPages(os.path.join(OUT, f"Eve_Mini_Adapter_Drawings_{VARIANT}.pdf")) as pdf:
    for cls, rsname in CHOICE.items():
        A = ADAPTERS[(cls, rsname)]
        for part in ("stator", "rotor"):
            pid = f"ADP-{cls}_{rsname}-{part}"
            dxf(pid, A[part], A["t"], os.path.join(OUT, pid + ".dxf"))
            sheet(pdf, pid, A[part], A["t"], rsname, cls)
            print("drew", pid)
