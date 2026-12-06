"""Vẽ hình kiến trúc mô-đun AI theo kiểu hình mạng nơ-ron trong bài báo: docs/figures/ai_architecture.pdf
Cần matplotlib. Dùng: python scripts/make_fig_ai.py [thư_mục_png_xem_thử]"""
import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle

plt.rcParams.update({"font.family": "DejaVu Sans", "mathtext.fontset": "cm", "pdf.fonttype": 42, "font.size": 9})
OUT = pathlib.Path(__file__).parent.parent / "docs" / "figures"
C_IN, C_CONV, C_VEC, C_SIDE, C_ON, C_OFF = "#9ecae1", "#a1d99b", "#74c476", "#fdd0a2", "#fd8d3c", "#e6e6e6"
C_D, C_S, C_Q, EDGE = "#bcbddc", "#9e9ac8", "#756bb1", "#404040"

fig, ax = plt.subplots(figsize=(14.0, 4.3))
ax.set_xlim(0, 14.0); ax.set_ylim(0, 4.3); ax.axis("off"); ax.set_aspect("equal")
YC = 2.45                                                   # trục giữa của luồng chính


def cuboid(x, w, h, col, d=0.16):
    """Khối đặc trưng: cao = độ dài chuỗi, rộng = số kênh."""
    y = YC - h / 2
    ax.add_patch(Polygon([(x, y + h), (x + d, y + h + d), (x + w + d, y + h + d), (x + w, y + h)], fc=col, ec=EDGE, lw=0.7, alpha=0.75))
    ax.add_patch(Polygon([(x + w, y), (x + w + d, y + d), (x + w + d, y + h + d), (x + w, y + h)], fc=col, ec=EDGE, lw=0.7, alpha=0.55))
    ax.add_patch(Rectangle((x, y), w, h, fc=col, ec=EDGE, lw=0.7))


def arrow(p, q, lab="", dy=0.12, **kw):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=9, lw=0.9, color=EDGE, shrinkA=0, shrinkB=0, **kw))
    if lab:
        ax.text((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 + dy, lab, ha="center", va="bottom", fontsize=7.5)


def below(x, txt, y=0.55, **kw):
    ax.text(x, y, txt, ha="center", va="top", fontsize=8, **kw)


# --- thân chung: chuỗi vào và 3 tầng tích chập ---
blocks = [(0.45, 0.10, 2.9, C_IN, r"$n \times 6$"), (1.55, 0.22, 2.3, C_CONV, r"$\frac{n}{2} \times 16$"),
          (2.75, 0.32, 1.7, C_CONV, r"$\frac{n}{4} \times 24$"), (4.00, 0.42, 1.1, C_CONV, r"$\frac{n}{8} \times 32$")]
for x, w, h, col, lab in blocks:
    cuboid(x, w, h, col)
    ax.text(x + w / 2 + 0.08, YC + h / 2 + 0.24, lab, ha="center", va="bottom", fontsize=11)
for (x0, w0, *_), (x1, *_), lab in zip(blocks, blocks[1:], ("Conv1D\n7, bước 2", "Conv1D\n5, bước 2", "Conv1D\n5, bước 2")):
    arrow((x0 + w0 + 0.2, YC), (x1 - 0.05, YC), lab)
below(0.5, "Chuỗi lúc\nbay hình")
below(2.9, "Thân chung (6 504 tham số)", fontweight="bold")

# --- gộp theo thời gian, ghép vectơ tổng ---
arrow((4.62, YC), (5.25, YC), "Gộp\nTB + max")
ax.add_patch(Rectangle((5.28, YC - 0.55), 0.16, 1.3, fc=C_VEC, ec=EDGE, lw=0.7))
ax.add_patch(Rectangle((5.28, YC - 0.85), 0.16, 0.3, fc=C_SIDE, ec=EDGE, lw=0.7))
ax.text(5.36, YC + 0.82, "64", ha="center", va="bottom")
ax.text(5.36, YC - 0.90, "14", ha="center", va="top")
arrow((5.36, 0.95), (5.36, YC - 1.12))
below(5.36, "14 số tóm tắt\ntừ Khối 1", y=0.9)

# --- 9 nhánh ---
X0, WB, HB, GAP = 6.35, 1.05, 0.24, 0.07
tops = {}
for j in range(9):
    y = YC + 1.36 - j * (HB + GAP) - HB
    on = j in (3, 4)
    ax.add_patch(FancyBboxPatch((X0, y), WB, HB, boxstyle="round,pad=0,rounding_size=0.06", fc=C_ON if on else C_OFF, ec=EDGE, lw=0.7))
    ax.text(X0 + WB / 2, y + HB / 2, f"{j}–{j + 2} m/s", ha="center", va="center", fontsize=7.5, color="black" if on else "#777777",
            fontweight="bold" if on else "normal")
    tops[j] = y + HB / 2
for j in (3, 4):
    arrow((5.5, YC - 0.05), (X0 - 0.04, tops[j]))
ax.text(X0 + WB / 2, YC + 1.44, r"9 nhánh FC $78 \to 32 \to 13$", ha="center", va="bottom", fontsize=8.5)
below(X0 + WB / 2, "Mỗi nhánh một dải gió\n(2 957 tham số)", fontweight="bold")

# --- trộn hai nhánh kề ---
XS = 8.95
ax.add_patch(Circle((XS, YC - 0.05), 0.17, fc="white", ec=EDGE, lw=1.0))
ax.text(XS, YC - 0.05, r"$\Sigma$", ha="center", va="center", fontsize=10)
arrow((X0 + WB + 0.03, tops[3]), (XS - 0.16, YC + 0.02), r"$\alpha_4 = 0{,}7$", dy=0.07)
arrow((X0 + WB + 0.03, tops[4]), (XS - 0.16, YC - 0.12), r"$\alpha_5 = 0{,}3$", dy=-0.27)
ax.add_patch(FancyBboxPatch((XS - 0.55, 0.62), 1.1, 0.42, boxstyle="round,pad=0,rounding_size=0.08", fc=C_SIDE, ec=EDGE, lw=0.7))
ax.text(XS, 0.83, r"$W = 4{,}3$ m/s", ha="center", va="center", fontsize=8.5)
arrow((XS, 1.06), (XS, YC - 0.24))
ax.text(XS + 0.08, 1.55, "chọn nhánh", ha="left", va="center", fontsize=7.5)
below(XS, "Tốc độ gió ước lượng\nbay hình: Khối 1\nbay mù: bộ lọc")

# --- đầu ra 13 số ---
XO = 9.95
arrow((XS + 0.18, YC - 0.05), (XO - 0.04, YC - 0.05))
for y0, h, col, lab in ((YC + 0.07, 0.72, C_D, r"$\Delta$ (6): dịch nghiệm của Khối 1"), (YC - 0.65, 0.72, C_S, r"$s$ (6): nới độ bất định"),
                        (YC - 0.77, 0.12, C_Q, r"$q$ (1): tốc độ đổi của gió")):
    ax.add_patch(Rectangle((XO, y0), 0.16, h, fc=col, ec=EDGE, lw=0.7))
ax.text(XO + 0.3, YC + 0.43, r"$\Delta$  (6 số)" + "\ndịch nghiệm Khối 1", ha="left", va="center", fontsize=8)
ax.text(XO + 0.3, YC - 0.25, r"$s$  (6 số)" + "\nnới độ bất định", ha="left", va="center", fontsize=8)
ax.text(XO + 0.3, YC - 0.85, r"$q$  (1 số)" + "\ntốc độ đổi của gió", ha="left", va="center", fontsize=8)
ax.text(XO + 0.08, YC + 0.86, "13", ha="center", va="bottom")
below(XO + 0.7, "Ra (13 số)", fontweight="bold")

# --- bộ lọc lúc bay mù và vòng chọn lại nhánh ---
XF, WF = 12.75, 1.0
ax.add_patch(FancyBboxPatch((XF, YC - 1.15), WF, 1.95, boxstyle="round,pad=0,rounding_size=0.1", fc=C_IN, ec=EDGE, lw=0.8))
ax.text(XF + WF / 2, YC - 0.17, "Bộ lọc\n(bay mù)", ha="center", va="center", fontsize=9, fontweight="bold")
arrow((11.75, YC + 0.10), (XF - 0.04, YC + 0.10), r"$\Delta,\ s$" + "\nmột lần", dy=0.05)
arrow((11.75, YC - 0.85), (XF - 0.04, YC - 0.85), r"$q$" + "\nliên tục", dy=0.05)
ax.plot([XF + WF / 2, XF + WF / 2, XS + 0.75], [YC - 1.15, 0.83, 0.83], color=EDGE, lw=0.9, ls=(0, (4, 3)))
arrow((XS + 0.75, 0.83), (XS + 0.57, 0.83))
ax.text(11.3, 0.90, r"gió ước lượng $\hat{w}(t)$" + " → chọn lại nhánh", ha="center", va="bottom", fontsize=7.5)
below(XF + WF / 2, "Dùng khi bay mù", fontweight="bold")

OUT.mkdir(exist_ok=True)
fig.savefig(OUT / "ai_architecture.pdf", bbox_inches="tight", pad_inches=0.05)
if len(sys.argv) > 1:
    fig.savefig(pathlib.Path(sys.argv[1]) / "ai_architecture.png", dpi=170, bbox_inches="tight", pad_inches=0.05)
print("đã ghi", OUT / "ai_architecture.pdf")
