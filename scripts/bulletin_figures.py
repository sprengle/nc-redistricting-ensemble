"""Figures 1-3 of the bulletin "Outlier by Design" (v1.8.2). Reads saved results only.

  fig_b1_seats_votes.png   Seats-votes curve, enacted vs typical neutral maps, with the 2026 result
  fig_b2_fingerprint.png   District Democratic share by rank, enacted vs 100,000 neutral plans (2024 president)
  fig_b3_window.png        On-paper seats-votes curves of the 0.45-capped and full-band-capped maps, with both windows

Usage: python scripts/bulletin_figures.py      (writes results/bulletin_figures/)
"""
import os, sys, glob
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) if "__file__" in globals() else os.getcwd()
sys.path.insert(0, os.path.join(ROOT, "scripts"))
OUT = os.path.join(ROOT, "results", "bulletin_figures")
os.makedirs(OUT, exist_ok=True)

NAVY, GREY, LIGHT, MID = "#1F3864", "#8C8C8C", "#D9D9D9", "#6B6B6B"
W = 6.5                                                     # bulletin text width, inches
plt.rcParams.update({"font.family": "serif", "font.serif": ["Georgia", "DejaVu Serif"],
                     "font.size": 9, "axes.labelsize": 9, "axes.titlesize": 9, "legend.fontsize": 8,
                     "xtick.labelsize": 8, "ytick.labelsize": 8, "axes.spines.top": False,
                     "axes.spines.right": False, "legend.frameon": False, "savefig.dpi": 400,
                     "savefig.bbox": "tight", "pdf.fonttype": 42})
figs = {}

# ---------------------------------------------------------------- Figure 1: seats-votes with 2026
sv = pd.read_csv(f"{ROOT}/results/design_knobs/seats_votes_sweep.csv")
x = sv.statewide_D_pct
fig, ax = plt.subplots(figsize=(W, 3.0))
ax.axvspan(45, 55, color="#EEF1F6", zorder=0)
ax.text(50, 14.3, "45–55% band", ha="center", va="top", fontsize=8, color=MID)
ax.plot(x, sv["Typical neutral (5)|mean"], color=GREY, lw=1.6, ls="--", zorder=2)
ax.fill_between(x, sv["Enacted 2025|p5"], sv["Enacted 2025|p95"], step="mid", color=NAVY, alpha=0.15, lw=0, zorder=3)
ax.plot(x, sv["Enacted 2025|mean"], color=NAVY, lw=2.2, zorder=4)
ax.plot([57.69], [11], marker="D", ms=7, mfc="white", mec="black", mew=1.4, zorder=6, ls="none")
ax.annotate("November 2026:\n57.7% D, 11 seats", xy=(57.69, 11), xytext=(58.3, 6.2), fontsize=8,
            arrowprops=dict(arrowstyle="-", color="black", lw=0.8), ha="left", va="center")
ax.axhline(7, color=MID, lw=0.6, ls=":", zorder=1)
ax.text(40.2, 7.15, "7 of 14 seats", fontsize=7, color=MID, va="bottom")
ax.text(46, 2.0, "Enacted 2025", color=NAVY, fontsize=9, fontweight="bold", va="center")
ax.text(41, 5.0, "Typical neutral maps", color=MID, fontsize=9, va="center")
ax.set_xlim(40, 60); ax.set_ylim(0, 14.5)
ax.set_xticks(range(40, 61, 2)); ax.set_yticks(range(0, 15, 2))
ax.set_xlabel("Statewide Democratic share of the two-party vote (%)")
ax.set_ylabel("Democratic seats (of 14)")
ax.grid(axis="y", color="#EEEEEE", lw=0.6, zorder=0)
figs["fig_b1_seats_votes.png"] = fig

# ---------------------------------------------------------------- Figure 2: fingerprint
from simulator import Dv, T, OH_ENACTED, ELECTIONS
e = ELECTIONS.index("24_PRES")
en = 100 * np.sort((Dv[e] @ OH_ENACTED) / (T[e] @ OH_ENACTED))
neu = 100 * np.concatenate([np.load(f)["24_PRES"] for f in sorted(glob.glob(f"{ROOT}/results/ensemble/chain_*.npz"))])
fig, ax = plt.subplots(figsize=(W, 3.0))
ax.axhspan(45, 55, color="#EEF1F6", zorder=0)
ax.axhline(50, color=MID, lw=0.6, ls=":", zorder=1)
bp = ax.boxplot([neu[:, k] for k in range(14)], positions=range(1, 15), widths=0.55, whis=(5, 95),
                showfliers=False, patch_artist=True, medianprops=dict(color="black", lw=1.2),
                boxprops=dict(facecolor=LIGHT, edgecolor=GREY, lw=0.8),
                whiskerprops=dict(color=GREY, lw=0.8), capprops=dict(color=GREY, lw=0.8), zorder=2)
ax.plot(range(1, 15), en, marker="o", ms=6, color=NAVY, ls="none", zorder=4)
ax.text(14.4, 46.2, "45–55%", fontsize=7, color=MID, ha="right", va="bottom")
ax.legend([bp["boxes"][0], ax.lines[-1]], ["Neutral plans (box 25–75%, whiskers 5–95%, line median)", "Enacted 2025"],
          loc="upper left", fontsize=8, handlelength=1.5)
ax.set_xlim(0.4, 14.6); ax.set_ylim(20, 85)
ax.set_xticks(range(1, 15))
ax.set_xlabel("District rank, most Republican (1) to most Democratic (14)")
ax.set_ylabel("Democratic share, 2024 president (%)")
ax.grid(axis="y", color="#EEEEEE", lw=0.6, zorder=0)
figs["fig_b2_fingerprint.png"] = fig

# ---------------------------------------------------------------- Figure 3: the window
from simulator import state, onehot, GEO
a = pd.read_csv(f"{ROOT}/results/design_knobs/capped_maps_assign.csv", dtype={"GEOID20": str}).set_index("GEOID20").loc[GEO]
def on_paper_curve(col, grid):
    oh = onehot((a[col].values - a[col].values.min()).astype(int))
    sh = (Dv @ oh) / (T @ oh)                                # (14 contests, 14 districts)
    adj = sh + (0.5 - state)[:, None]                        # each contest moved to a tied vote
    return np.array([((adj + (g - 50) / 100) > 0.5).sum(1).mean() for g in grid])
grid = np.round(np.arange(40, 60.001, 0.25), 2)
c45, cw = on_paper_curve("cap_0.45", grid), on_paper_curve("wide_cap_0.93", grid)
fig, ax = plt.subplots(figsize=(W, 3.0))
ax.axvspan(45, 55, color="#EEF1F6", zorder=0)
ax.axvspan(48, 52, color="#D6DCE8", zorder=0)
ax.text(50, 14.3, "±2-point cap window\n(48–52%)", ha="center", va="top", fontsize=7.5, color=NAVY)
ax.text(46.5, 14.3, "45–55%\nband", ha="center", va="top", fontsize=7.5, color=MID)
ax.plot(grid, c45, color=NAVY, lw=2.2, zorder=3)
ax.plot(grid, cw, color=GREY, lw=1.8, ls="--", zorder=2)
ax.text(56.3, 10.0, "Capped at 0.45\n(±2-point cap)", color=NAVY, fontsize=8.5, fontweight="bold", ha="left", va="center")
ax.text(40.5, 6.0, "Capped at 0.93\n(steepest stretch, 45–55%)", color=MID, fontsize=8.5, ha="left", va="center")
ax.set_xlim(40, 60); ax.set_ylim(0, 14.5)
ax.set_xticks(range(40, 61, 2)); ax.set_yticks(range(0, 15, 2))
ax.set_xlabel("Statewide Democratic share of the two-party vote (%)")
ax.set_ylabel("Democratic seats (of 14), on paper")
ax.grid(axis="y", color="#EEEEEE", lw=0.6, zorder=0)
figs["fig_b3_window.png"] = fig

# summaries printed for the captions
print("Fig 1 enacted mean at 50/52/55/57:", [round(float(np.interp(v, x, sv["Enacted 2025|mean"])), 2) for v in (50, 52, 55, 57)])
print("Fig 1 typical mean at 50/52/55/57:", [round(float(np.interp(v, x, sv["Typical neutral (5)|mean"])), 2) for v in (50, 52, 55, 57)])
print("Fig 2 enacted by rank:", np.round(en, 1).tolist())
print("Fig 2 neutral median by rank:", np.round(np.median(neu, 0), 1).tolist())
s45 = (c45[8:] - c45[:-8]) / 2; sw = (cw[8:] - cw[:-8]) / 2                  # 2-point stretches on the 0.25 grid
mid = grid[4:-4]
print("Fig 3 cap 0.45: slope over 48-52 =", round((np.interp(52, grid, c45) - np.interp(48, grid, c45)) / 4, 3),
      "; steepest 2-pt stretch in 45-55 =", round(float(s45[(mid >= 46) & (mid <= 54)].max()), 3))
print("Fig 3 wide cap: slope over 48-52 =", round((np.interp(52, grid, cw) - np.interp(48, grid, cw)) / 4, 3),
      "; steepest 2-pt stretch in 45-55 =", round(float(sw[(mid >= 46) & (mid <= 54)].max()), 3))

if globals().get("BULLETIN_SAVE", True):
    for name, f in figs.items():
        f.savefig(os.path.join(OUT, name)); plt.close(f)
    print("wrote", ", ".join(figs), "to", OUT)
