"""Plot the learning curves of the AI module from a train_report.json written by scripts/train_ai.py.
Usage: python scripts/make_fig_learning.py models/train_report.json docs/figures/learning_curve.pdf [preview.png]"""
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({"font.family": "DejaVu Sans", "pdf.fonttype": 42, "font.size": 9})
t = json.load(open(sys.argv[1]))
NAMES = {"full": ("Full network (9 wind-band branches)", "#f28e2b"), "1h": ("Single branch", "#4c78a8"),
         "noins": ("No integrated-accelerometer channels", "#59a14f")}
fig, (a, b) = plt.subplots(1, 2, figsize=(9.6, 3.6))
for k, (lab, col) in NAMES.items():
    h = t["models"][k]["history"]
    a.plot(range(1, len(h) + 1), h, color=col, lw=1.8, label=lab)
    if "train_history" in t["models"][k]:
        tr = t["models"][k]["train_history"]
        a.plot(range(1, len(tr) + 1), tr, color=col, lw=1.0, ls="--")
a.set_xlabel("Training epoch")
a.set_ylabel("Loss (lower is better); solid: validation, dashed: training")
a.set_title(f"(a) Loss per epoch, {t['n_train']:,} training flights", fontsize=9.5)
a.legend(frameon=False, fontsize=8)
n = [int(k) for k in t["curve"]]
v = list(t["curve"].values())
b.plot(n, v, "o-", color=NAMES["full"][1], lw=1.8)
for x, y in zip(n, v):
    b.annotate(f"{y:.2f}", (x, y), textcoords="offset points", xytext=(6, 6), fontsize=8)
b.set_xlabel("Number of training flights")
b.set_ylabel("Best validation loss")
b.set_title("(b) Full network: more data still helps", fontsize=9.5)
b.set_xlim(0, max(n) * 1.12); b.set_ylim(0, max(v) * 1.2)
for ax in (a, b):
    ax.grid(alpha=0.25, lw=0.5)
    ax.spines[["top", "right"]].set_visible(False)
fig.text(0.5, -0.02, f"An untrained network has validation loss {t['val_nll_untrained']:.2f}. "
         f"Validation set: {t['n_val']} Dryden flights not used for training.", ha="center", fontsize=8, color="#444444")
fig.tight_layout()
fig.savefig(sys.argv[2], bbox_inches="tight", pad_inches=0.08)
if len(sys.argv) > 3:
    fig.savefig(sys.argv[3], dpi=150, bbox_inches="tight", pad_inches=0.08)
