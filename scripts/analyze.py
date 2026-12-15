"""Compare NC's 2025 enacted congressional map with the neutral ReCom ensemble.

Outputs (to OUT dir): figures (PNG), summary CSVs, and stats JSON used by the report.
"""
import os as _os
ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))

import sys, json, glob
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from gerrychain import Partition
sys.path.insert(0, _os.path.join(ROOT, "scripts"))
from run_ensemble import load_graph, make_updaters, record, ELECTIONS

OUT = sys.argv[1] if len(sys.argv) > 1 else _os.path.join(ROOT, "results")
import os; os.makedirs(OUT, exist_ok=True)

LABEL = {"16_PRES": "2016 President", "16_SEN": "2016 Senate", "16_GOV": "2016 Governor", "16_AG": "2016 Atty Gen",
         "20_PRES": "2020 President", "20_SEN": "2020 Senate", "20_GOV": "2020 Governor", "20_AG": "2020 Atty Gen",
         "22_SEN": "2022 Senate", "24_PRES": "2024 President", "24_GOV": "2024 Governor", "24_AG": "2024 Atty Gen",
         "24_LTG": "2024 Lt Gov", "24_SOS": "2024 Sec of State"}
DEM, REP, INK, MUTED, GRID = "#2a6fb0", "#c8443a", "#1f2328", "#6b7280", "#e5e7eb"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": "#9ca3af",
                     "axes.spines.top": False, "axes.spines.right": False, "axes.titleweight": "bold",
                     "axes.titlesize": 11, "figure.dpi": 150})

# ---------- ensemble ----------
files = sorted(glob.glob(os.environ.get("ENS_GLOB", _os.path.join(ROOT, "results", "ensemble", "chain_*.npz"))))
Z = [np.load(f) for f in files]
ens = {k: np.concatenate([z[k] for z in Z]) for k in Z[0].files}
N = len(ens["cut"])

# ---------- enacted plans ----------
graph = load_graph()
asg = pd.read_csv(_os.path.join(ROOT, "results", "enacted_assign.csv"), dtype={"GEOID20": str}).set_index("GEOID20")
nx_ids = [graph.original_nx_node_id_for_internal_node_id(n) for n in graph.nodes]
enacted = {}
for col in ["cd2025", "cd2023"]:
    a = {n: int(asg.at[nid, col]) for n, nid in zip(graph.nodes, nx_ids)}
    enacted[col] = record(Partition(graph, a, make_updaters()), graph)

# statewide two-party Dem share per election
demo = pd.read_csv(_os.path.join(ROOT, "data", "dra_nc_2020", "election_data_NC.v08.csv"))
statewide = {e: demo[f"E_{e}_Dem"].sum() / (demo[f"E_{e}_Dem"].sum() + demo[f"E_{e}_Rep"].sum()) for e in ELECTIONS}

# ---------- seat table ----------
rows = []
for e in ELECTIONS:
    rseats = (ens[e] < 0.5).sum(1)
    r25 = int((enacted["cd2025"][e] < 0.5).sum())
    r23 = int((enacted["cd2023"][e] < 0.5).sum())
    rows.append({"election": LABEL[e], "statewide_dem_pct": round(100 * statewide[e], 1),
                 "enacted2025_R": r25, "enacted2023_R": r23,
                 "ensemble_mean_R": round(rseats.mean(), 2),
                 "ensemble_mode_R": int(np.bincount(rseats).argmax()),
                 "pct_ensemble_R_ge_enacted2025": round(100 * (rseats >= r25).mean(), 2),
                 "pct_ensemble_R_lt_enacted2025": round(100 * (rseats < r25).mean(), 2)})
seats = pd.DataFrame(rows)
seats.to_csv(f"{OUT}/seats_by_election.csv", index=False)
print(seats.to_string(index=False))

# ---------- Fig 1: seat histograms for 4 headline elections ----------
fig, axs = plt.subplots(2, 2, figsize=(10, 6.4), sharey=True)
for ax, e in zip(axs.flat, ["24_PRES", "22_SEN", "20_PRES", "16_PRES"]):
    rs = (ens[e] < 0.5).sum(1)
    vals = np.arange(3, 15)
    freq = np.array([(rs == v).mean() for v in vals]) * 100
    ax.bar(vals, freq, color="#b8c4d6", width=0.8, label="Neutral ensemble")
    r25 = int((enacted["cd2025"][e] < 0.5).sum())
    share = (rs >= r25).mean() * 100
    ax.axvline(r25, color=REP, lw=2.5, label="2025 enacted map")
    ax.text(r25 + 0.25, 40, f"Enacted: {r25} R\n{share:.2f}% of neutral\nmaps reach this", color=REP,
            fontweight="bold", fontsize=9, va="top")
    ax.set_title(f"{LABEL[e]}  (statewide {100*(1-statewide[e]):.1f}% R)")
    ax.set_xticks(vals); ax.set_xlim(2.4, 14.6); ax.set_xlabel("Republican seats (of 14)")
    ax.grid(axis="y", color=GRID); ax.set_axisbelow(True)
axs[0, 0].set_ylabel("% of neutral maps"); axs[1, 0].set_ylabel("% of neutral maps")
axs[0, 0].legend(frameon=False, loc="upper left", fontsize=8.5)
fig.suptitle(f"Republican seats: 2025 enacted map vs {N:,} neutral maps", fontweight="bold", x=0.02, ha="left")
fig.tight_layout(); fig.savefig(f"{OUT}/fig1_seat_histograms.png"); plt.close(fig)

# ---------- Fig 2: marginal box plot (sorted districts) ----------
def boxfig(e, fname):
    fig, ax = plt.subplots(figsize=(10, 4.8))
    data = ens[e] * 100
    bp = ax.boxplot(data, positions=range(1, 15), whis=(1, 99), showfliers=False, widths=0.6, patch_artist=True)
    for b in bp["boxes"]:
        b.set(facecolor="#dbe3ee", edgecolor="#8193ad")
    for k in ["whiskers", "caps", "medians"]:
        for l in bp[k]:
            l.set(color="#8193ad")
    ax.scatter(range(1, 15), enacted["cd2025"][e] * 100, color=REP, zorder=5, s=36, label="2025 enacted map")
    ax.scatter(range(1, 15), enacted["cd2023"][e] * 100, facecolor="none", edgecolor=INK, zorder=4, s=36,
               label="2023 map (before NC-1 redraw)")
    ax.axhline(50, color=MUTED, lw=1, ls="--")
    ax.text(14.45, 50.8, "50%", color=MUTED, ha="right", fontsize=9)
    ax.set_xticks(range(1, 15))
    ax.set_xlabel("Districts ranked from most Republican to most Democratic")
    ax.set_ylabel("Democratic share of two-party vote (%)")
    ax.set_title(f"Where each district lands, {LABEL[e]} votes  (boxes: neutral ensemble, 1st–99th pct whiskers)",
                 loc="left")
    ax.legend(frameon=False, loc="upper left")
    ax.grid(axis="y", color=GRID); ax.set_axisbelow(True)
    fig.tight_layout(); fig.savefig(f"{OUT}/{fname}"); plt.close(fig)

boxfig("24_PRES", "fig2_district_boxplot_pres24.png")
boxfig("24_GOV", "fig2b_district_boxplot_gov24.png")

# percentile of each enacted ranked district within ensemble
pct = {e: [round(100 * (ens[e][:, i] < enacted["cd2025"][e][i]).mean(), 1) for i in range(14)] for e in ELECTIONS}
pd.DataFrame(pct, index=[f"rank{i+1}" for i in range(14)]).to_csv(f"{OUT}/enacted_rank_percentiles.csv")

# ---------- Fig 3: across all elections ----------
fig, ax = plt.subplots(figsize=(10, 4.6))
ys = np.arange(len(ELECTIONS))[::-1]
for y, e in zip(ys, ELECTIONS):
    rs = (ens[e] < 0.5).sum(1)
    lo, hi = np.percentile(rs, [2.5, 97.5])
    ax.plot([lo, hi], [y, y], color="#b8c4d6", lw=6, solid_capstyle="round")
    ax.scatter(rs.mean(), y, color="#5b708f", s=30, zorder=3)
    ax.scatter((enacted["cd2025"][e] < 0.5).sum(), y, color=REP, s=50, zorder=4, marker="D")
    ax.text(14.15, y, f"{100*(1-statewide[e]):.1f}% R", va="center", fontsize=8.5, color=MUTED)
ax.set_yticks(ys); ax.set_yticklabels([LABEL[e] for e in ELECTIONS])
ax.set_xlim(0.5, 15); ax.set_xticks(range(1, 15)); ax.set_xlabel("Republican seats (of 14)")
ax.scatter([], [], color=REP, marker="D", label="2025 enacted"); ax.scatter([], [], color="#5b708f", label="Ensemble mean")
ax.plot([], [], color="#b8c4d6", lw=6, label="Ensemble 95% range")
ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=3, fontsize=9)
ax.set_title("Seats won under 14 statewide contests, 2016–2024", loc="left")
ax.grid(axis="x", color=GRID); ax.set_axisbelow(True)
fig.tight_layout(); fig.savefig(f"{OUT}/fig3_all_elections.png"); plt.close(fig)

# ---------- Fig 4: traditional criteria ----------
fig, axs = plt.subplots(1, 3, figsize=(11, 3.4))
ax = axs[0]
ax.hist(ens["splits"], bins=np.arange(ens["splits"].min() - .5, ens["splits"].max() + 1.5), color="#b8c4d6")
ax.axvline(enacted["cd2025"]["splits"], color=REP, lw=2); ax.set_title("Counties split"); ax.set_xlabel("count")
ax = axs[1]
ax.hist(ens["cut"], bins=40, color="#b8c4d6"); ax.axvline(enacted["cd2025"]["cut"], color=REP, lw=2)
ax.set_title("Cut edges (lower = more compact)"); ax.set_xlabel("precinct borders cut")
ax = axs[2]
mx = ens["bvap"][:, -1] * 100
ax.hist(mx, bins=40, color="#b8c4d6"); ax.axvline(enacted["cd2025"]["bvap"][-1] * 100, color=REP, lw=2)
ax.set_title("Highest Black VAP share in any district"); ax.set_xlabel("%")
for a in axs:
    a.grid(axis="y", color=GRID); a.set_axisbelow(True); a.set_yticks([])
fig.suptitle("Traditional criteria: enacted map (red line) vs ensemble", fontweight="bold", x=0.02, ha="left")
fig.tight_layout(); fig.savefig(f"{OUT}/fig4_criteria.png"); plt.close(fig)

stats = {"n_plans": int(N), "n_chains": len(files),
         "enacted_splits": int(enacted["cd2025"]["splits"]), "enacted_cut": int(enacted["cd2025"]["cut"]),
         "ens_splits_median": float(np.median(ens["splits"])), "ens_cut_median": float(np.median(ens["cut"])),
         "pct_ens_cut_le_enacted": float(100 * (ens["cut"] <= enacted["cd2025"]["cut"]).mean()),
         "pct_ens_splits_le_enacted": float(100 * (ens["splits"] <= enacted["cd2025"]["splits"]).mean()),
         "enacted_max_bvap": float(enacted["cd2025"]["bvap"][-1] * 100),
         "enacted2023_max_bvap": float(enacted["cd2023"]["bvap"][-1] * 100),
         "ens_max_bvap_median": float(np.median(ens["bvap"][:, -1]) * 100),
         "enacted_dem_shares_pres24": [round(100 * x, 1) for x in enacted["cd2025"]["24_PRES"]],
         "ens_median_dem_shares_pres24": [round(x, 1) for x in np.median(ens["24_PRES"] * 100, 0)],
         "percentiles_pres24": pct["24_PRES"],
         # chain convergence check: per-chain mean R seats (2024 PRES)
         "per_chain_mean_R_pres24": [float((z["24_PRES"] < 0.5).sum(1).mean()) for z in Z]}
with open(f"{OUT}/stats.json", "w") as fh:
    json.dump(stats, fh, indent=1)
print(json.dumps(stats, indent=1))

# ---------- Fig 6: seats-votes curve via uniform swing on 2024 presidential baseline ----------
base = "24_PRES"
swings = np.arange(-0.12, 0.1201, 0.0025)
sw_state = 100 * (statewide[base] + swings)
ens_D = np.array([((ens[base] + s) > 0.5).sum(1) for s in swings])  # (n_swing, N)
enc_D = np.array([((enacted["cd2025"][base] + s) > 0.5).sum() for s in swings])
fig, ax = plt.subplots(figsize=(10, 4.8))
lo, med, hi = np.percentile(ens_D, [5, 50, 95], axis=1)
ax.fill_between(sw_state, lo, hi, step="mid", color="#dbe3ee", label="Neutral ensemble, 5th–95th pct")
ax.step(sw_state, med, where="mid", color="#5b708f", lw=2, label="Neutral ensemble, median")
ax.step(sw_state, enc_D, where="mid", color=REP, lw=2.4, label="2025 enacted map")
ax.axvline(100 * statewide[base], color=MUTED, ls=":", lw=1)
ax.text(100 * statewide[base] - 0.2, 13.3, "2024 actual", ha="right", color=MUTED, fontsize=9)
ax.axvline(50, color=MUTED, ls="--", lw=1)
ax.set_xlabel("Statewide Democratic share of two-party vote (%)  — uniform swing from 2024 presidential")
ax.set_ylabel("Democratic seats (of 14)")
ax.set_yticks(range(0, 15, 2)); ax.set_ylim(0, 14)
ax.set_title("Seats–votes curve: the enacted map holds 3 D seats until a wave, then collapses", loc="left")
ax.legend(frameon=False, loc="upper left")
ax.grid(color=GRID); ax.set_axisbelow(True)
fig.tight_layout(); fig.savefig(f"{OUT}/fig6_seats_votes.png"); plt.close(fig)
sv = pd.DataFrame({"statewide_dem_pct": sw_state.round(2), "enacted_D_seats": enc_D,
                   "ens_median_D": med, "ens_p5_D": lo, "ens_p95_D": hi})
sv.to_csv(f"{OUT}/seats_votes_curve.csv", index=False)
stats["seats_votes_at_50"] = sv.iloc[(sv.statewide_dem_pct - 50).abs().argmin()].to_dict()
stats["seats_votes_at_55"] = sv.iloc[(sv.statewide_dem_pct - 55).abs().argmin()].to_dict()
with open(f"{OUT}/stats.json", "w") as fh:
    json.dump(stats, fh, indent=1)
print(sv.iloc[::4].to_string(index=False))

# ---------- Autocorrelation / effective sample size (per chain) ----------
def ess_geyer(x):
    """Effective sample size via Geyer's initial positive sequence on the autocorrelation function."""
    x = np.asarray(x, float)
    n = len(x)
    if x.std() == 0:
        return float(n), 1.0
    xc = x - x.mean()
    f = np.fft.rfft(xc, n=2 * n)
    acf = np.fft.irfft(f * np.conj(f))[:n] / (xc.var() * n)
    tau, k = 1.0, 1
    while k + 1 < n:
        pair = acf[k] + acf[k + 1]
        if pair <= 0:
            break
        tau += 2 * pair
        k += 2
    return float(n / tau), float(tau)

ess_rows = []
for f, z in zip(files, Z):
    series = {"R seats, 2024 President": (z["24_PRES"] < 0.5).sum(1),
              "Median-district D share, 2024 President": z["24_PRES"][:, 6],
              "County splits": z["splits"],
              "Cut edges": z["cut"]}
    for name, x in series.items():
        e, tau = ess_geyer(x)
        ess_rows.append({"chain": _os.path.basename(f), "statistic": name, "plans": len(x),
                         "autocorr_time": round(tau, 1), "effective_sample_size": int(e)})
ess_df = pd.DataFrame(ess_rows)
ess_df.to_csv(f"{OUT}/effective_sample_size.csv", index=False)
print(ess_df.to_string(index=False))
stats["ess_R_seats_pres24_total"] = int(ess_df[ess_df.statistic == "R seats, 2024 President"].effective_sample_size.sum())
stats["ess_min_any_stat_total"] = int(ess_df.groupby("statistic").effective_sample_size.sum().min())

# ---------- Uncertainty of tail shares, using effective sample size ----------
# For each election: ESS of that election's R-seat series (summed across chains), then an approximate
# 95% upper bound on the share of neutral plans with >= the enacted map's R seats.
# p > 0: Wilson score upper bound with n = ESS.  p == 0: "rule of three" upper bound 3/ESS.
ub_rows = []
for e in ELECTIONS:
    r25 = int((enacted["cd2025"][e] < 0.5).sum())
    ess_e = sum(ess_geyer((z[e] < 0.5).sum(1))[0] for z in Z)
    p_hat = float(((ens[e] < 0.5).sum(1) >= r25).mean())
    if p_hat == 0:
        ub = 3.0 / ess_e
    else:
        zc = 1.96; n = ess_e
        ub = (p_hat + zc**2/(2*n) + zc*np.sqrt(p_hat*(1-p_hat)/n + zc**2/(4*n**2))) / (1 + zc**2/n)
    ub_rows.append({"election": LABEL[e], "ess_R_seats": int(ess_e), "upper95_pct_ge_enacted": round(100 * min(ub, 1.0), 2)})
ub_df = pd.DataFrame(ub_rows)
seats = seats.merge(ub_df, on="election")
seats.to_csv(f"{OUT}/seats_by_election.csv", index=False)
print(seats[["election", "enacted2025_R", "pct_ensemble_R_ge_enacted2025", "ess_R_seats", "upper95_pct_ge_enacted"]].to_string(index=False))
m11 = seats.enacted2025_R >= 11
stats["n_elections_upper95_below5"] = int((m11 & (seats.upper95_pct_ge_enacted < 5)).sum())
stats["n_elections_point_below5"] = int((m11 & (seats.pct_ensemble_R_ge_enacted2025 < 5)).sum())
stats["upper95_pres24"] = float(seats[seats.election == "2024 President"].upper95_pct_ge_enacted.iloc[0])

# ---------- Sensitivity: looser county-preservation penalty (0.5) ----------
sens_files = sorted(glob.glob(_os.path.join(ROOT, "results", "ensemble_cs05", "chain_*.npz")))
if sens_files:
    Zs = [np.load(f) for f in sens_files]
    sens = {k: np.concatenate([z[k] for z in Zs]) for k in Zs[0].files}
    rows = []
    for e in ELECTIONS:
        r25 = int((enacted["cd2025"][e] < 0.5).sum())
        rs_main = (ens[e] < 0.5).sum(1)
        rs_s = (sens[e] < 0.5).sum(1)
        rows.append({"election": LABEL[e], "enacted2025_R": r25,
                     "main_mean_R (penalty 1.0)": round(rs_main.mean(), 2),
                     "sens_mean_R (penalty 0.5)": round(rs_s.mean(), 2),
                     "main_pct_ge_enacted": round(100 * (rs_main >= r25).mean(), 2),
                     "sens_pct_ge_enacted": round(100 * (rs_s >= r25).mean(), 2)})
    sdf = pd.DataFrame(rows)
    sdf.to_csv(f"{OUT}/sensitivity_county_penalty.csv", index=False)
    print(sdf.to_string(index=False))
    p24 = sdf[sdf.election == "2024 President"].iloc[0]
    stats["sens_n_plans"] = int(len(sens["cut"]))
    stats["sens_splits_median"] = float(np.median(sens["splits"]))
    stats["sens_mean_R_pres24"] = float(p24["sens_mean_R (penalty 0.5)"])
    stats["sens_pct_ge_enacted_pres24"] = float(p24["sens_pct_ge_enacted"])
    stats["sens_n_elections_below5pct"] = int(((sdf.sens_pct_ge_enacted < 5) & (sdf.enacted2025_R >= 11)).sum())
    stats["sens_max_pct_ge_enacted_11R"] = float(sdf[sdf.enacted2025_R >= 11].sens_pct_ge_enacted.max())
with open(f"{OUT}/stats.json", "w") as fh:
    json.dump(stats, fh, indent=1)
