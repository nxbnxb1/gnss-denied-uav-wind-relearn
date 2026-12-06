"""Draw the AI module architecture in the style of a neural-network figure in a paper: docs/figures/ai_architecture.pdf
Requires matplotlib. Usage: python scripts/make_fig_ai.py [png_preview_dir]"""
import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle

plt.rcParams.update({"font.family": "DejaVu Sans", "mathtext.fontset": "cm", "pdf.fonttype": 42, "font.size": 9})
OUT = pathlib.Path(__file__).parent.parent / "docs" / "figures"
EDGE, INK = "#3a3a3a", "#222222"
C_IN, C_CONV = "#6baed6", ("#b9e3c6", "#7ccf9b", "#41ae76")
C_VEC, C_SIDE, C_ON, C_OFF = "#2f9e77", "#f6b26b", "#f28e2b", "#f2f2f2"
C_D, C_S, C_Q, C_FILT = "#5b7fce", "#b07aa1", "#e15759", "#3f6fa3"
P_TRUNK, P_BR, P_OUT = "#eef8f0", "#fff3e3", "#f3effa"

fig, ax = plt.subplots(figsize=(14.6, 4.9))
ax.set_xlim(0, 14.6); ax.set_ylim(-0.2, 4.7); ax.axis("off"); ax.set_aspect("equal")
YC = 2.55                                                   # centre line of the main flow


def panel(x0, x1, col, title):
    ax.add_patch(FancyBboxPatch((x0, 0.0), x1 - x0, 4.55, boxstyle="round,pad=0,rounding_size=0.15", fc=col, ec="none", zorder=0))
    ax.text((x0 + x1) / 2, 0.10, title, ha="center", va="bottom", fontsize=8.5, fontweight="bold", color=INK)


def cuboid(x, w, h, col, d=0.16):
    """Feature block: height = sequence length, width = number of channels."""
    y = YC - h / 2
    ax.add_patch(Polygon([(x, y + h), (x + d, y + h + d), (x + w + d, y + h + d), (x + w, y + h)], fc=col, ec=EDGE, lw=0.7, alpha=0.75))
    ax.add_patch(Polygon([(x + w, y), (x + w + d, y + d), (x + w + d, y + h + d), (x + w, y + h)], fc=col, ec=EDGE, lw=0.7, alpha=0.5))
    ax.add_patch(Rectangle((x, y), w, h, fc=col, ec=EDGE, lw=0.7))


def arrow(p, q, lab="", dy=0.12, col=EDGE, fs=7.5, **kw):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=9, lw=1.0, color=col, shrinkA=0, shrinkB=0, **kw))
    if lab:
        ax.text((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 + dy, lab, ha="center", va="bottom", fontsize=fs, color=INK)


panel(1.30, 6.45, P_TRUNK, "Shared trunk (6,504 parameters)")
panel(6.75, 8.75, P_BR, "9 wind-band branches\n(2,957 parameters\nper branch)")
panel(10.75, 12.55, P_OUT, "Output (13 numbers)")

# --- input sequence and 3 convolution layers ---
blocks = [(0.45, 0.10, 2.9, C_IN, r"$n \times 6$"), (1.65, 0.22, 2.3, C_CONV[0], r"$\frac{n}{2} \times 16$"),
          (2.90, 0.32, 1.7, C_CONV[1], r"$\frac{n}{4} \times 24$"), (4.20, 0.42, 1.1, C_CONV[2], r"$\frac{n}{8} \times 32$")]
for x, w, h, col, lab in blocks:
    cuboid(x, w, h, col)
    ax.text(x + w / 2 + 0.08, YC + h / 2 + 0.24, lab, ha="center", va="bottom", fontsize=11, color=INK)
for (x0, w0, *_), (x1, *_), lab in zip(blocks, blocks[1:], ("Conv1D\n7, stride 2", "Conv1D\n5, stride 2", "Conv1D\n5, stride 2")):
    arrow((x0 + w0 + 0.2, YC), (x1 - 0.05, YC), lab)
ax.text(0.58, 0.14, "Pattern-flight\nsequence", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color=INK)

# --- pooling over time, concatenate the summary vector ---
XV = 5.95
arrow((4.82, YC), (XV - 0.05, YC), "Pool\nmean + max")
ax.add_patch(Rectangle((XV, YC - 0.55), 0.16, 1.3, fc=C_VEC, ec=EDGE, lw=0.7))
ax.add_patch(Rectangle((XV, YC - 0.85), 0.16, 0.3, fc=C_SIDE, ec=EDGE, lw=0.7))
ax.text(XV + 0.08, YC + 0.80, "64", ha="center", va="bottom", color=INK)
ax.text(XV - 0.08, YC - 0.70, "14", ha="right", va="center", color=INK)
arrow((XV + 0.08, 1.05), (XV + 0.08, YC - 0.88), col="#c77d1e")
ax.text(XV + 0.08, 1.0, "14 summary\nnumbers from\nBlock 1", ha="center", va="top", fontsize=8, color="#9a5b00")

# --- 9 branches ---
X0, WB, HB, GAP = 7.2, 1.1, 0.25, 0.07
mid = {}
for j in range(9):
    y = YC + 1.40 - j * (HB + GAP) - HB
    on = j in (3, 4)
    ax.add_patch(FancyBboxPatch((X0, y), WB, HB, boxstyle="round,pad=0,rounding_size=0.06", fc=C_ON if on else C_OFF,
                                ec=EDGE if on else "#b5b5b5", lw=0.8))
    ax.text(X0 + WB / 2, y + HB / 2, f"{j}–{j + 2} m/s", ha="center", va="center", fontsize=7.5, color="white" if on else "#8a8a8a",
            fontweight="bold" if on else "normal")
    mid[j] = y + HB / 2
for j in (3, 4):
    arrow((XV + 0.22, YC - 0.05), (X0 - 0.04, mid[j]))
ax.text(X0 + WB / 2, YC + 1.50, r"FC $78 \to 32 \to 13$", ha="center", va="bottom", fontsize=9, color=INK)

# --- blend the two adjacent branches ---
XS = 9.75
ax.add_patch(Circle((XS, YC - 0.05), 0.18, fc="white", ec=EDGE, lw=1.1))
ax.text(XS, YC - 0.05, r"$\Sigma$", ha="center", va="center", fontsize=10)
arrow((X0 + WB + 0.03, mid[3]), (XS - 0.17, YC + 0.02), col=C_ON)
arrow((X0 + WB + 0.03, mid[4]), (XS - 0.17, YC - 0.12), col=C_ON)
ax.text(9.15, YC + 0.30, r"$\alpha_4 = 0.7$", ha="center", va="bottom", fontsize=8.5, color=INK)
ax.text(9.15, YC - 0.42, r"$\alpha_5 = 0.3$", ha="center", va="top", fontsize=8.5, color=INK)
ax.add_patch(FancyBboxPatch((XS - 0.82, 0.85), 1.64, 0.80, boxstyle="round,pad=0,rounding_size=0.08", fc="#fde3c0", ec=EDGE, lw=0.8))
ax.text(XS, 1.47, r"Estimated wind $W$", ha="center", va="center", fontsize=8.5, fontweight="bold", color=INK)
ax.text(XS, 1.13, "pattern: from Block 1\nblind: from filter", ha="center", va="center", fontsize=7.5, color=INK)
arrow((XS, 1.67), (XS, YC - 0.25), col="#c77d1e")
ax.text(XS + 0.08, 1.98, "select branch\n(e.g. 4.3 m/s)", ha="left", va="center", fontsize=7.5, color="#9a5b00")

# --- 13 output numbers ---
XO = 11.0
arrow((XS + 0.19, YC - 0.05), (XO - 0.04, YC - 0.05))
for y0, h, col in ((YC + 0.07, 0.72, C_D), (YC - 0.65, 0.72, C_S), (YC - 0.77, 0.12, C_Q)):
    ax.add_patch(Rectangle((XO, y0), 0.16, h, fc=col, ec=EDGE, lw=0.7))
for y, col, sym, txt in ((YC + 0.43, C_D, r"$\Delta$  (6 numbers)", "shift of Block 1\nsolution"), (YC - 0.29, C_S, r"$s$  (6 numbers)", "uncertainty\ninflation"),
                         (YC - 1.02, C_Q, r"$q$  (1 number)", "wind change\nrate")):
    ax.text(XO + 0.3, y + 0.17, sym, ha="left", va="center", fontsize=8, color=col, fontweight="bold")
    ax.text(XO + 0.3, y - 0.02, txt, ha="left", va="top", fontsize=7.5, color=INK)
ax.text(XO + 0.08, YC + 0.84, "13", ha="center", va="bottom", color=INK)

# --- filter during blind flight and the branch re-selection loop ---
XF, WF = 13.35, 1.05
ax.add_patch(FancyBboxPatch((XF, YC - 1.25), WF, 2.05, boxstyle="round,pad=0,rounding_size=0.1", fc=C_FILT, ec=EDGE, lw=0.8))
ax.text(XF + WF / 2, YC - 0.22, "Filter\nduring\nblind\nflight", ha="center", va="center", fontsize=9.5, fontweight="bold", color="white")
arrow((12.65, YC + 0.25), (XF - 0.04, YC + 0.25), r"$\Delta,\ s$" + "\nonce", dy=0.06, fs=6.5)
arrow((12.65, YC - 0.95), (XF - 0.04, YC - 0.95), r"$q$" + "\ncontinuous", dy=0.06, col=C_Q, fs=6.5)
YL = 0.50
ax.plot([XF + WF / 2, XF + WF / 2, XS, XS], [YC - 1.25, YL, YL, 0.72], color=C_FILT, lw=1.0, ls=(0, (4, 3)))
arrow((XS, 0.70), (XS, 0.84), col=C_FILT)
ax.text(11.65, YL + 0.06, r"estimated wind $\hat{w}(t)$ → re-select branch", ha="center", va="bottom", fontsize=7.5, color=C_FILT)

OUT.mkdir(exist_ok=True)
fig.savefig(OUT / "ai_architecture.pdf", bbox_inches="tight", pad_inches=0.05)
if len(sys.argv) > 1:
    fig.savefig(pathlib.Path(sys.argv[1]) / "ai_architecture.png", dpi=150, bbox_inches="tight", pad_inches=0.05)
print("wrote", OUT / "ai_architecture.pdf")
