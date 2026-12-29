"""Robustness check: simulate thousands of elections on the enacted map and on typical neutral maps.

Steps
1. Choose five "typical" neutral maps from the candidate pool (results/candidates/, made by run_candidates.py):
   the plans whose safe / lean / competitive district counts, averaged over the 14 statewide elections,
   sit closest to the median of the 100,000-plan ensemble, with ordinary county splits, compactness and
   2024 Presidential seat count.
2. Build an election simulator on precinct vote shares (logit scale):
     precinct share = average lean + one geographic swing pattern + a uniform statewide shift
   - "bootstrap" (main): resample one of the 14 observed swing patterns with that election's turnout;
     statewide Democratic share = that election's share + N(0, 1 point).
   - "factor": draw a new pattern from a Gaussian with the observed patterns' covariance;
     2024 Presidential turnout; statewide share ~ N(mean, sd) of the 14 elections.
   - District candidate effects: N(0, sd) on the district logit, sd from 2024 House vs President gaps.
3. Validate by leaving out each election in turn and predicting its seat count.
4. Simulate 10,000 elections per method in the historical range, then sweep the statewide share 40-60%.
5. Write tables and figures to results/simulations/.

Usage: python simulate_elections.py            (about 10 minutes)
"""
import os, sys, glob
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "results", "simulations")
os.makedirs(OUT, exist_ok=True)

ELECTIONS = ["16_PRES", "16_SEN", "16_GOV", "16_AG", "20_PRES", "20_SEN", "20_GOV", "20_AG",
             "22_SEN", "24_PRES", "24_GOV", "24_AG", "24_LTG", "24_SOS"]
EDGES = [0, .40, .45, .55, .60, 1.0001]
BINS = ["Safe R", "Lean R", "Competitive", "Lean D", "Safe D"]

# ---------------------------------------------------------------- data
el = pd.read_csv(f"{ROOT}/data/dra_nc_2020/election_data_NC.v08.csv", dtype={"GEOID20": str}).set_index("GEOID20")
asg = pd.read_csv(f"{ROOT}/results/enacted_assign.csv", dtype={"GEOID20": str}).set_index("GEOID20")
GEO = asg.index.values                       # fixed precinct order for everything below
el = el.loc[GEO]
Dv = np.stack([el[f"E_{e}_Dem"].values for e in ELECTIONS]).astype(float)   # (14, precincts)
Rv = np.stack([el[f"E_{e}_Rep"].values for e in ELECTIONS]).astype(float)
T = Dv + Rv
L = np.log((Dv + 0.5) / (Rv + 0.5))          # precinct logit Democratic share
state = Dv.sum(1) / T.sum(1)                 # statewide Democratic two-party share by election

# candidate effects: 2024 House vs 2024 President by district under the 2023 map, contested races only
g = el.assign(cd=asg.loc[GEO, "cd2023"].values).groupby("cd")[["E_24_CONG_Dem", "E_24_CONG_Rep", "E_24_PRES_Dem", "E_24_PRES_Rep"]].sum()
cshare = g.E_24_CONG_Dem / (g.E_24_CONG_Dem + g.E_24_CONG_Rep)
contested = (cshare > 0.10) & (cshare < 0.90)
gap = (np.log(g.E_24_CONG_Dem / g.E_24_CONG_Rep) - np.log(g.E_24_PRES_Dem / g.E_24_PRES_Rep))[contested]
SIG_CAND = float(gap.std(ddof=1))
print(f"candidate-effect sd {SIG_CAND:.3f} logit from {int(contested.sum())} contested districts", flush=True)


# ---------------------------------------------------------------- simulator
def sigmoid(x):
    return 1 / (1 + np.exp(-x))


def build_model(idx):
    """Average lean and statewide-free spatial patterns from the elections in idx."""
    Lm, Tm = L[idx], T[idx]
    M = Lm.mean(0)
    Dev = Lm - M
    c = (Dev * Tm).sum(1) / Tm.sum(1)        # turnout-weighted statewide part of each deviation
    return {"M": M, "P": Dev - c[:, None], "T": Tm, "idx": np.array(idx)}


def solve_shift(Lbase, Tw, target, iters=40):
    """Uniform logit shift per row so the turnout-weighted statewide share equals target (bisection)."""
    lo = np.full(len(Lbase), -4.0); hi = np.full(len(Lbase), 4.0)
    for _ in range(iters):
        mid = (lo + hi) / 2
        f = (Tw * sigmoid(Lbase + mid[:, None])).sum(1) / Tw.sum(1)
        lo = np.where(f < target, mid, lo); hi = np.where(f >= target, mid, hi)
    return (lo + hi) / 2


def draw_precincts(model, n, rng, method, target=None, jitter=0.01):
    """n simulated elections: precinct logit shares, turnout weights and statewide targets."""
    k = len(model["idx"])
    if method == "bootstrap":
        pick = rng.integers(0, k, n)
        P = model["P"][pick]; Tw = model["T"][pick]
        tgt = state[model["idx"]][pick] + rng.normal(0, jitter, n) if target is None else np.full(n, target)
    else:  # factor model: Gaussian with the patterns' sample covariance
        Pm = model["P"].mean(0); Pc = model["P"] - Pm
        w = rng.normal(0, 1 / np.sqrt(k - 1), (n, k))
        P = Pm + w @ Pc
        Tw = np.broadcast_to(T[ELECTIONS.index("24_PRES")], (n, T.shape[1]))
        mu, sd = state[model["idx"]].mean(), state[model["idx"]].std(ddof=1)
        tgt = rng.normal(mu, sd, n) if target is None else np.full(n, target)
    Lb = model["M"] + P
    return Lb + solve_shift(Lb, Tw, tgt)[:, None], Tw, tgt


def seats_for_maps(Ls, Tw, onehots, rng, sig=None):
    """Democratic seats (maps, n) and district shares (maps, n, 14) with candidate noise."""
    sig = SIG_CAND if sig is None else sig
    Dp = Tw * sigmoid(Ls)
    out_s, out_sh = [], []
    for oh in onehots:
        dD = Dp @ oh; dT = Tw @ oh
        sh = sigmoid(np.log(dD / (dT - dD)) + rng.normal(0, sig, dD.shape))
        out_s.append((sh > 0.5).sum(1)); out_sh.append(sh)
    return np.array(out_s), np.array(out_sh)


def onehot(a):
    oh = np.zeros((len(a), 14)); oh[np.arange(len(a)), a] = 1
    return oh


def validate(onehots, n, seed=7):
    """Leave one election out, simulate at its statewide share, check the actual seats fall in the 90% range."""
    rng = np.random.default_rng(seed)
    actual, _ = seats_for_maps(L, T, onehots, rng, sig=0.0)
    rows = []
    for i, e in enumerate(ELECTIONS):
        m = build_model([j for j in range(14) if j != i])
        for method in ("bootstrap", "factor"):
            Ls, Tw, _ = draw_precincts(m, n, rng, method, target=state[i])
            sims, _ = seats_for_maps(Ls, Tw, onehots, rng, sig=0.0)
            for k in range(len(onehots)):
                s = sims[k]; a = actual[k, i]
                lo, hi = np.percentile(s, [5, 95])
                rows.append({"map": k, "election": e, "method": method, "actual_D": int(a),
                             "sim_median": float(np.median(s)), "p5": float(lo), "p95": float(hi),
                             "inside_90": bool(lo <= a <= hi),
                             "pit": float(((s < a).mean() + (s <= a).mean()) / 2)})
    return pd.DataFrame(rows)


OH_ENACTED = onehot(asg.loc[GEO, "cd2025"].values - 1)

# check: the full model reproduces every observed election exactly
full = build_model(list(range(14)))
recon = full["M"] + full["P"]
err = float(np.abs(recon + solve_shift(recon, full["T"], state)[:, None] - L).max())
assert err < 1e-3, err
print(f"reconstruction error {err:.6f} logit", flush=True)


# ---------------------------------------------------------------- typical neutral maps
def bin_counts(x):
    return np.stack([((x >= lo) & (x < hi)).sum(-1) for lo, hi in zip(EDGES[:-1], EDGES[1:])], -1)


Zm = [np.load(f) for f in sorted(glob.glob(f"{ROOT}/results/ensemble/chain_*.npz"))]
ens = {k: np.concatenate([z[k] for z in Zm]) for k in Zm[0].files}
TARGET = np.median(np.mean([bin_counts(ens[e]) for e in ELECTIONS], axis=0), 0)
mean_R_ens = np.mean([(ens[e] < 0.5).sum(1).mean() for e in ELECTIONS])

C = [np.load(f"{ROOT}/results/candidates/cand_{s}.npz") for s in (55, 66)]
cand = {k: np.concatenate([c[k] for c in C]) for k in C[0].files if k not in ("geoids", "assign")}
pos_in = {g_: i for i, g_ in enumerate(GEO)}
assign_list = []
for c in C:                                  # stored in graph-node order; reorder to GEO order
    idx = np.array([pos_in[g_] for g_ in c["geoids"]])
    a = np.empty_like(c["assign"]); a[:, idx] = c["assign"]
    assign_list.append(a)
cand["assign"] = np.concatenate(assign_list)
sh0 = np.sort((Dv[ELECTIONS.index("24_PRES")] @ onehot(cand["assign"][0])) / (T[ELECTIONS.index("24_PRES")] @ onehot(cand["assign"][0])))
assert np.allclose(sh0, cand["24_PRES"][0]), "candidate assignment order mismatch"

chain_id = np.concatenate([np.full(len(c["cut"]), i) for i, c in enumerate(C)])
pos = np.concatenate([np.arange(len(c["cut"])) for c in C])
avg_bins = np.mean([bin_counts(cand[e]) for e in ELECTIONS], axis=0)
mean_R = np.mean([(cand[e] < 0.5).sum(1) for e in ELECTIONS], axis=0)
r24 = (cand["24_PRES"] < 0.5).sum(1)
score = np.abs(avg_bins - TARGET).sum(1) + np.abs(mean_R - mean_R_ens)
ok = (np.abs(cand["splits"] - 12) <= 1) & (cand["cut"] >= 619) & (cand["cut"] <= 671) & (r24 == 9)
picked = []
for i in np.argsort(np.where(ok, score, np.inf)):
    if not ok[i]:
        break
    if all(chain_id[i] != chain_id[j] or abs(pos[i] - pos[j]) >= 25 for j in picked):
        picked.append(i)
    if len(picked) == 5:
        break
sel = pd.DataFrame({"pick": range(1, 6), "chain": [(55, 66)[chain_id[i]] for i in picked], "index_in_chain": pos[picked],
                    "score": score[picked].round(3), "county_splits": cand["splits"][picked], "cut_edges": cand["cut"][picked],
                    "R_seats_2024_pres": r24[picked], "mean_R_seats_14": mean_R[picked].round(2),
                    **{f"avg_{b}": avg_bins[picked, k].round(2) for k, b in enumerate(BINS)}})
sel.to_csv(f"{OUT}/typical_maps_selected.csv", index=False)
pd.DataFrame(cand["assign"][picked].T + 1, index=pd.Index(GEO, name="GEOID20"),
             columns=[f"typical_{k}" for k in range(1, 6)]).to_csv(f"{OUT}/typical_maps_assign.csv")
print(f"{ok.sum()} of {len(ok)} candidates pass the typicality filters; picks:\n{sel.to_string(index=False)}", flush=True)
OH_PICKS = [onehot(cand["assign"][i]) for i in picked]

# ---------------------------------------------------------------- validation
val_enacted = validate([OH_ENACTED], n=4000)
val_picks = validate(OH_PICKS, n=3000)
val = pd.concat([val_enacted.assign(map_name="Enacted 2025"),
                 val_picks.assign(map_name=val_picks["map"].map(lambda k: f"Typical {k + 1}"))]).drop(columns="map")
val.to_csv(f"{OUT}/validation_loo.csv", index=False)
print("validation, share inside 90% range (typical maps):", val_picks.groupby("method").inside_90.mean().round(3).to_dict(), flush=True)

# ---------------------------------------------------------------- simulations
MAPS = ["Enacted 2025"] + [f"Typical {k}" for k in range(1, 6)]
OH_ALL = [OH_ENACTED] + OH_PICKS
rng = np.random.default_rng(2026)
hist = {}
for method in ("bootstrap", "factor"):
    S_all, SH_all, TG = [], [], []
    for _ in range(5):                        # 5 batches x 2000 = 10,000 elections
        Ls, Tw, tgt = draw_precincts(full, 2000, rng, method)
        s, sh = seats_for_maps(Ls, Tw, OH_ALL, rng)
        S_all.append(s); SH_all.append(sh); TG.append(tgt)
    hist[method] = {"seats": np.concatenate(S_all, 1), "shares": np.concatenate(SH_all, 1), "target": np.concatenate(TG)}
grid = np.round(np.arange(0.40, 0.6001, 0.005), 3)
sweep = {}
for method in ("bootstrap", "factor"):
    out = np.zeros((len(OH_ALL), len(grid), 1000), dtype=np.int8)
    for gi, t in enumerate(grid):
        Ls, Tw, _ = draw_precincts(full, 1000, rng, method, target=t)
        out[:, gi] = seats_for_maps(Ls, Tw, OH_ALL, rng)[0]
    sweep[method] = out
print("simulations done", flush=True)

# ---------------------------------------------------------------- tables
rows = []
for method in ("bootstrap", "factor"):
    S = hist[method]["seats"]; tg = hist[method]["target"]
    for k, name in enumerate(MAPS):
        s = S[k]
        pD = (hist[method]["shares"][k] > 0.5).mean(0)
        rows.append({"method": method, "map": name, "mean_D_seats": round(float(s.mean()), 2),
                     "p5_D": int(np.percentile(s, 5)), "median_D": int(np.median(s)), "p95_D": int(np.percentile(s, 95)),
                     "sd_D_seats": round(float(s.std()), 2),
                     "pct_D_lost_vote_won_majority": round(100 * float(((s >= 8) & (tg < 0.5)).sum() / max((tg < 0.5).sum(), 1)), 1),
                     "pct_R_lost_vote_won_majority": round(100 * float(((s <= 6) & (tg > 0.5)).sum() / max((tg > 0.5).sum(), 1)), 1),
                     "districts_flip_prob_10_90": int(((pD > 0.1) & (pD < 0.9)).sum())})
summary = pd.DataFrame(rows)
summary.to_csv(f"{OUT}/simulation_summary.csv", index=False)
print(summary.to_string(index=False))

rb = []
for method in sweep:
    for k, name in enumerate(MAPS):
        m = sweep[method][k].mean(1)
        sel_ = (grid >= 0.48) & (grid <= 0.52)
        at50 = m[np.argmin(np.abs(grid - 0.5))]
        rb.append({"method": method, "map": name, "D_seats_at_50pct": round(float(at50), 2),
                   "bias_vs_7": round(float(at50 - 7), 2),
                   "seats_per_point_48_52": round(float(np.polyfit(100 * grid[sel_], m[sel_], 1)[0]), 2)})
rbdf = pd.DataFrame(rb)
rbdf.to_csv(f"{OUT}/bias_responsiveness.csv", index=False)
print(rbdf.to_string(index=False))

ft = []
for k, name in enumerate(MAPS):
    sh = hist["bootstrap"]["shares"][k]
    pD = (sh > 0.5).mean(0)
    ft.append(pd.DataFrame({"map": name, "district": np.arange(1, 15),
                            "median_D_share_pct": (100 * np.median(sh, 0)).round(1),
                            "prob_D_win_pct": (100 * pD).round(1)}).sort_values("median_D_share_pct"))
ft = pd.concat(ft)
ft["class"] = np.select([ft.prob_D_win_pct < 10, ft.prob_D_win_pct > 90], ["Safe R", "Safe D"], "Swing (10-90%)")
ft.to_csv(f"{OUT}/district_win_probabilities.csv", index=False)

sw = sweep["bootstrap"]
en_m = sw[0].mean(1); en_lo, en_hi = np.percentile(sw[0], [5, 95], axis=1)
ty = sw[1:].transpose(1, 0, 2).reshape(len(grid), -1)
ty_m = ty.mean(1); ty_lo, ty_hi = np.percentile(ty, [5, 95], axis=1)
pd.DataFrame({"statewide_D_pct": 100 * grid, "enacted_mean": en_m.round(2), "enacted_p5": en_lo, "enacted_p95": en_hi,
              "typical_mean": ty_m.round(2), "typical_p5": ty_lo, "typical_p95": ty_hi}).to_csv(f"{OUT}/seats_votes_sweep.csv", index=False)
vals = np.arange(0, 15)
Sb = hist["bootstrap"]["seats"]
dist_en = np.array([(Sb[0] == v).mean() for v in vals]) * 100
dist_ty = np.array([[(Sb[k] == v).mean() for v in vals] for k in range(1, 6)]) * 100
pd.DataFrame({"D_seats": vals, "enacted_pct": dist_en.round(2), "typical_mean_pct": dist_ty.mean(0).round(2),
              "typical_min_pct": dist_ty.min(0).round(2), "typical_max_pct": dist_ty.max(0).round(2)}).to_csv(f"{OUT}/seat_distribution.csv", index=False)
for t in (7, 8):
    print(f"mean reaches {t} D seats: enacted at {100 * grid[np.argmax(en_m >= t)]:.1f}%, typical at {100 * grid[np.argmax(ty_m >= t)]:.1f}%")

# ---------------------------------------------------------------- figure 8
REP, NEU, NEU_BAND, MUTED = "#c8443a", "#3f5f8a", "#b8c4d6", "#6b7280"
plt.rcParams.update({"font.size": 10, "axes.titlesize": 11, "axes.labelsize": 11, "xtick.labelsize": 9,
                     "ytick.labelsize": 9, "legend.fontsize": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "legend.frameon": False})
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4.4), layout="constrained", gridspec_kw={"width_ratios": [1, 1.15]})
w = 0.4; v2 = vals[2:]
ax1.bar(v2 - w / 2, dist_en[2:], width=w, color=REP, label="2025 enacted map")
ax1.bar(v2 + w / 2, dist_ty.mean(0)[2:], width=w, color=NEU, label="Typical neutral maps (5)")
ax1.errorbar(v2 + w / 2, dist_ty.mean(0)[2:], yerr=[(dist_ty.mean(0) - dist_ty.min(0))[2:], (dist_ty.max(0) - dist_ty.mean(0))[2:]],
             fmt="none", ecolor="#1f2328", elinewidth=0.8, capsize=2)
ax1.set_xticks(range(2, 15, 2)); ax1.set_xlim(1.4, 14.6); ax1.set_ylim(0, 85)
ax1.set_xlabel("Democratic seats won (of 14)"); ax1.set_ylabel("Share of simulated elections (%)")
ax1.set_title("Seats across 10,000 simulated elections", loc="left")
ax1.annotate(f"3 seats in\n{dist_en[3]:.0f}% of elections", (3 - w / 2, dist_en[3]), xytext=(18, -6),
             textcoords="offset points", fontsize=9, color=REP, va="top")
ax1.text(-0.18, 1.02, "a", transform=ax1.transAxes, fontweight="bold", fontsize=11)
x = 100 * grid
ax2.fill_between(x, ty_lo, ty_hi, color=NEU_BAND, alpha=0.7, lw=0); ax2.plot(x, ty_m, color=NEU, lw=2)
ax2.fill_between(x, en_lo, en_hi, color=REP, alpha=0.18, lw=0); ax2.plot(x, en_m, color=REP, lw=2)
ax2.axvline(50, color=MUTED, ls="--", lw=1); ax2.axhline(7, color=MUTED, ls=":", lw=1)
ax2.text(40.3, 7.25, "7 of 14 seats", color=MUTED, fontsize=9)
ax2.set_xlim(40, 60); ax2.set_ylim(0, 14.4); ax2.set_yticks(range(0, 15, 2)); ax2.set_xticks(range(40, 61, 2))
ax2.set_xlabel("Statewide Democratic share of two-party vote (%)"); ax2.set_ylabel("Democratic seats won (of 14)")
ax2.set_title("Seats as the statewide vote moves (5th–95th pct bands)", loc="left")
ax2.text(53.2, 12.4, "Enacted", color=REP, fontsize=10); ax2.text(40.6, 5.4, "Typical neutral", color=NEU, fontsize=10)
ax2.text(-0.15, 1.02, "b", transform=ax2.transAxes, fontweight="bold", fontsize=11)
fig.legend(*ax1.get_legend_handles_labels(), loc="outside lower center", ncols=2)
fig.savefig(f"{OUT}/fig8_simulated_elections.png", dpi=200, bbox_inches="tight")
plt.close(fig)

# ---------------------------------------------------------------- figure 9: typical map 1 vs enacted
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import maps  # noqa: E402  (loads display geometry)
maps.draw_pair(dict(zip(GEO, cand["assign"][picked[0]] + 1)), "Typical neutral map 1 (one of the five simulated)",
               f"{OUT}/fig9_typical_map_vs_enacted.png")
print("figures done", flush=True)
