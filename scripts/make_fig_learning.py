"""Learning curve of the AI module from models/train_report.json (PDF and PNG).
Usage: python scripts/make_fig_learning.py models/train_report.json docs/figures/learning_curve"""
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

h = json.load(open(sys.argv[1]))
out = sys.argv[2] if len(sys.argv) > 2 else "learning_curve"
st = np.array(h["steps"]) * h["flights_per_step"]
T = h["loss_times_s"]
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
fig, ax = plt.subplots(1, 4, figsize=(18, 5.0), constrained_layout=True)
c_ai, c_def, c_tr = "#1b6ca8", "#d1495b", "#8d99ae"
ax[0].plot(st, [v["loss"] for v in h["val"]], color=c_ai, lw=2, label="validation flights, AI filter")
tr = [(s, t) for s, t in zip(st, h["train"]) if t is not None]
if tr:
    ax[0].plot(*zip(*tr), color=c_tr, lw=1, label="training flights (running mean)")
ax[0].axhline(h["baseline"]["loss"], color=c_def, ls="--", lw=1.5, label="validation flights, same filter without AI")
ax[0].set_ylabel("position drift [m/s] + 0.3 x wind error [m/s]"); ax[0].set_title("Training loss")
for j, col in ((1, "#2a9d8f"), (4, "#e76f51")):
    ax[1].plot(st, [v["err"][j] for v in h["val"]], color=col, lw=2, label=f"after {T[j]:.0f} s blind, AI")
    ax[1].axhline(h["baseline"]["err"][j], color=col, ls="--", lw=1.2, label=f"after {T[j]:.0f} s blind, without AI")
ax[1].set_ylabel("mean growth of the position error [m]"); ax[1].set_title("Validation flights (Dryden wind)")
for k, (name, col) in enumerate((("attitude", "#6a4c93"), ("velocity", "#1982c4"), ("wind", "#8ac926"))):
    ax[2].plot(st, [v["f0"][k] for v in h["val"]], color=col, lw=2, label=f"{name}, at the boundary")
    ax[2].plot(st, [v["f1"][k] for v in h["val"]], color=col, lw=1.5, ls=":", label=f"{name}, after 150 s blind")
ax[2].axhline(1.0, color="k", lw=0.8)
ax[2].set_yscale("log"); ax[2].set_ylabel("process noise / EK3 default"); ax[2].set_title("What the AI sets (mean factor)")
if "werr" in h["baseline"]:
    for j, (lab, col) in ((1, ("after 60 s blind", "#2a9d8f")), (2, ("after 150 s blind", "#e76f51"))):
        ax[3].plot(st, [v["werr"][j] for v in h["val"]], color=col, lw=2, label=f"{lab}, AI")
        ax[3].axhline(h["baseline"]["werr"][j], color=col, ls="--", lw=1.2, label=f"{lab}, without AI")
ax[3].set_ylabel("mean error of the wind estimate [m/s]"); ax[3].set_title("Wind estimate in blind flight")
for a in ax:                                                     # legends below the panels: they never cover a curve
    a.set_xlabel("training flights used"); a.grid(alpha=0.25)
    a.legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=2 if a is not ax[0] else 1)
fig.savefig(out + ".pdf"); fig.savefig(out + ".png", dpi=130)
print("stop:", h["stop"] or "time budget", "| steps:", h["steps"][-1], "| best val:", min(v["loss"] for v in h["val"]), "| default:", h["baseline"]["loss"])
