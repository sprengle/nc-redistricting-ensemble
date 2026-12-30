"""Pick three alternative maps from the short-burst searches, recheck them, and stress-test them.

1. Pool every improving plan saved by optimize_maps.py (results/alternatives/search_*.npz).
2. Recompute each plan's goal scores and criteria from its precinct assignment, from scratch.
3. Keep plans that meet every goal; rank by search score; pick three that differ from each other at least as
   much as the two most similar typical neutral maps do.
4. Recheck population, contiguity, county splits and cut edges for the three picks.
5. Run the v1.3 simulations again (same random numbers, so the enacted and typical results are unchanged)
   with the three alternatives facing the same simulated elections.
6. Write tables and figures 10-11 to results/alternatives/.

Usage: python stress_test_alternatives.py        (about 5 minutes)
"""
import os, sys, glob, json
import numpy as np, pandas as pd, networkx as nx
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from simulator import (ROOT, ELECTIONS, GEO, asg, Dv, T, state, OH_ENACTED, full,
                       draw_precincts, seats_for_maps, onehot)

OUT = os.path.join(ROOT, "results", "alternatives")
SIM = os.path.join(ROOT, "results", "simulations")
MAX_SPLITS, MAX_CUT = 12, 747
N_PICKS = 3


# ---------------------------------------------------------------- goal scores from assignments
def shares(onehots):
    """(n_maps, 14 elections, 14 districts) district Democratic shares, sorted within each election."""
    return np.stack([np.sort((Dv @ oh) / (T @ oh), axis=1) for oh in onehots])


def goal_scores(sh):
    comp = ((sh >= 0.45) & (sh < 0.55)).sum(-1).mean(-1)
    adj = sh + (0.5 - state)[None, :, None]
    seats50 = (adj > 0.5).sum(-1).mean(-1)
    resp = (((adj + 0.02) > 0.5).sum(-1) - ((adj - 0.02) > 0.5).sum(-1)).mean(-1) / 4
    return comp, seats50, resp


Zm = [np.load(f) for f in sorted(glob.glob(f"{ROOT}/results/ensemble/chain_*.npz"))]
SH_ens = np.stack([np.concatenate([z[e] for z in Zm]) for e in ELECTIONS], 1)
comp_ens, s50_ens, resp_ens = goal_scores(SH_ens)
RESP_MED = float(np.median(resp_ens))
print(f"neutral median responsiveness {RESP_MED:.3f} seats per point", flush=True)
splits_ens = np.concatenate([z["splits"] for z in Zm]); cut_ens = np.concatenate([z["cut"] for z in Zm])
g_ens = {"at least 5 competitive districts": comp_ens >= 5, "seats at 50/50 within 1 of 7": np.abs(s50_ens - 7) <= 1,
         "responsiveness at or above neutral median": resp_ens >= RESP_MED, "county splits at most 12": splits_ens <= MAX_SPLITS,
         "cut edges at most 747": cut_ens <= MAX_CUT}
g_ens["all goals"] = np.all(list(g_ens.values()), 0)
pd.DataFrame({"goal": list(g_ens), "pct_neutral_plans_meeting": [round(100 * float(v.mean()), 2) for v in g_ens.values()]}).to_csv(
    f"{OUT}/neutral_plans_meeting_goals.csv", index=False)
print({k: round(100 * float(v.mean()), 2) for k, v in g_ens.items()}, flush=True)

# ---------------------------------------------------------------- graph and criteria
DATA = os.path.join(ROOT, "data", "dra_nc_2020")
adj = json.load(open(os.path.join(DATA, "NC_2020_graph.json")))
G = nx.Graph()
for k, nb in adj.items():
    if k == "OUT_OF_STATE":
        continue
    G.add_node(k)
    G.add_edges_from((k, n) for n in nb if n != "OUT_OF_STATE")
pos = {g_: i for i, g_ in enumerate(GEO)}
EDGES_IDX = np.array([(pos[a], pos[b]) for a, b in G.edges()])
pop = pd.read_csv(os.path.join(DATA, "demographic_data_NC.v08.csv"), dtype={"GEOID20": str}).set_index("GEOID20").loc[GEO, "T_20_CENS_Total"].values
county = np.array([g_[2:5] for g_ in GEO])


def criteria(a):
    """a: district id 0..13 per precinct in GEO order."""
    cut = int((a[EDGES_IDX[:, 0]] != a[EDGES_IDX[:, 1]]).sum())
    splits = int(pd.Series(a).groupby(county).nunique().gt(1).sum())
    p = np.bincount(a, weights=pop, minlength=14)
    dev = float(np.abs(p / (pop.sum() / 14) - 1).max())
    contiguous = all(nx.is_connected(G.subgraph(GEO[a == d])) for d in range(14))
    return cut, splits, dev, contiguous


# ---------------------------------------------------------------- pool the searches
plans, src = [], []
for f in sorted(glob.glob(f"{OUT}/search_*.npz")):
    z = np.load(f)
    idx = np.array([pos[g_] for g_ in z["geoids"]])
    for j, a_graph in enumerate(z["assign"]):
        a = np.empty_like(a_graph); a[idx] = a_graph
        plans.append(a.astype(int)); src.append((int(os.path.basename(f)[7:-4]), int(z["burst"][j])))
plans = np.array(plans)
print(f"{len(plans)} improving plans from {len(glob.glob(f'{OUT}/search_*.npz'))} searches", flush=True)
OH = [onehot(a) for a in plans]
comp, s50, resp = goal_scores(shares(OH))
crit = np.array([criteria(a)[:2] for a in plans])        # cut, splits
score = comp - 2 * np.maximum(0, np.abs(s50 - 7) - 0.5)
meets = (comp >= 5) & (np.abs(s50 - 7) <= 1) & (resp >= RESP_MED) & (crit[:, 1] <= MAX_SPLITS) & (crit[:, 0] <= MAX_CUT)
print(f"{meets.sum()} plans meet every goal", flush=True)

# distinctness threshold: the two most similar typical neutral maps
typ = pd.read_csv(f"{SIM}/typical_maps_assign.csv", dtype={"GEOID20": str}).set_index("GEOID20").loc[GEO].values.T - 1
smp = np.random.default_rng(0).choice(len(GEO), 600, replace=False, p=pop / pop.sum())


def coassign(a):
    x = a[smp]
    return x[:, None] == x[None, :]


def disagree(a, b):
    return float((coassign(a) != coassign(b)).mean())


THRESH = min(disagree(typ[i], typ[j]) for i in range(5) for j in range(i + 1, 5))
picked = []
for i in np.argsort(-np.where(meets, score, -np.inf)):
    if not meets[i]:
        break
    if all(disagree(plans[i], plans[j]) >= THRESH for j in picked):
        picked.append(i)
    if len(picked) == N_PICKS:
        break
assert len(picked) == N_PICKS, f"only {len(picked)} distinct plans meet every goal"
print(f"distinctness threshold {THRESH:.3f}; picks {picked}", flush=True)

rows = []
for k, i in enumerate(picked):
    cut, splits, dev, contiguous = criteria(plans[i])
    assert contiguous and dev <= 0.01 + 1e-9 and splits <= MAX_SPLITS and cut <= MAX_CUT
    rows.append({"alternative": k + 1, "search_seed": src[i][0], "burst": src[i][1], "search_score": round(float(score[i]), 3),
                 "competitive_avg": round(float(comp[i]), 2), "seats_at_50": round(float(s50[i]), 2),
                 "responsiveness": round(float(resp[i]), 3), "county_splits": splits, "cut_edges": cut,
                 "max_pop_deviation_pct": round(100 * dev, 3), "contiguous": contiguous,
                 "R_seats_2024_pres": int((shares([OH[i]])[0, ELECTIONS.index("24_PRES")] < 0.5).sum())})
sel = pd.DataFrame(rows)
en_c, en_s, en_r = goal_scores(shares([OH_ENACTED]))
en_cut, en_splits, en_dev, _ = criteria(asg.loc[GEO, "cd2025"].values - 1)
ref = pd.DataFrame([{"alternative": "Enacted 2025", "competitive_avg": round(float(en_c[0]), 2), "seats_at_50": round(float(en_s[0]), 2),
                     "responsiveness": round(float(en_r[0]), 3), "county_splits": en_splits, "cut_edges": en_cut},
                    {"alternative": "Neutral median", "competitive_avg": round(float(np.median(goal_scores(SH_ens)[0])), 2),
                     "seats_at_50": round(float(np.median(goal_scores(SH_ens)[1])), 2), "responsiveness": round(RESP_MED, 3)}])
pd.concat([sel, ref]).to_csv(f"{OUT}/alternatives_selected.csv", index=False)
print(pd.concat([sel, ref]).to_string(index=False), flush=True)
print("pairwise disagreement:", [[round(disagree(plans[a], plans[b]), 3) for b in picked] for a in picked],
      "| vs enacted:", [round(disagree(plans[a], asg.loc[GEO, "cd2025"].values - 1), 3) for a in picked], flush=True)
pd.DataFrame(np.array([plans[i] + 1 for i in picked]).T, index=pd.Index(GEO, name="GEOID20"),
             columns=[f"alternative_{k}" for k in range(1, N_PICKS + 1)]).to_csv(f"{OUT}/alternatives_assign.csv")
trace = pd.concat([pd.DataFrame(np.load(f)["trace"], columns=["burst", "score", "competitive", "seats_at_50", "responsiveness", "splits", "cut"])
                   .assign(seed=int(os.path.basename(f)[7:-4])) for f in sorted(glob.glob(f"{OUT}/search_*.npz"))])
trace.to_csv(f"{OUT}/search_traces.csv", index=False)

# ---------------------------------------------------------------- simulations (v1.3 random numbers for the base maps)
OH_BASE = [OH_ENACTED] + [onehot(a) for a in typ]
OH_ALT = [OH[i] for i in picked]
MAPS = ["Enacted 2025"] + [f"Typical {k}" for k in range(1, 6)] + [f"Alternative {k}" for k in range(1, N_PICKS + 1)]
rng, rng_alt = np.random.default_rng(2026), np.random.default_rng(2027)
hist = {}
for method in ("bootstrap", "factor"):
    S_all, SH_all, TG = [], [], []
    for _ in range(5):
        Ls, Tw, tgt = draw_precincts(full, 2000, rng, method)
        s, sh = seats_for_maps(Ls, Tw, OH_BASE, rng)
        s2, sh2 = seats_for_maps(Ls, Tw, OH_ALT, rng_alt)
        S_all.append(np.concatenate([s, s2])); SH_all.append(np.concatenate([sh, sh2])); TG.append(tgt)
    hist[method] = {"seats": np.concatenate(S_all, 1), "shares": np.concatenate(SH_all, 1), "target": np.concatenate(TG)}
grid = np.round(np.arange(0.40, 0.6001, 0.005), 3)
sweep = {}
for method in ("bootstrap", "factor"):
    out = np.zeros((len(MAPS), len(grid), 1000), dtype=np.int8)
    for gi, t in enumerate(grid):
        Ls, Tw, _ = draw_precincts(full, 1000, rng, method, target=t)
        out[:len(OH_BASE), gi] = seats_for_maps(Ls, Tw, OH_BASE, rng)[0]
        out[len(OH_BASE):, gi] = seats_for_maps(Ls, Tw, OH_ALT, rng_alt)[0]
    sweep[method] = out

rows = []
for method in ("bootstrap", "factor"):
    S = hist[method]["seats"]; tg = hist[method]["target"]
    for k, name in enumerate(MAPS):
        s = S[k]
        pD = (hist[method]["shares"][k] > 0.5).mean(0)
        m = sweep[method][k].mean(1)
        sel_ = (grid >= 0.48) & (grid <= 0.52)
        rows.append({"method": method, "map": name, "mean_D_seats": round(float(s.mean()), 2),
                     "p5_D": int(np.percentile(s, 5)), "median_D": int(np.median(s)), "p95_D": int(np.percentile(s, 95)),
                     "sd_D_seats": round(float(s.std()), 2),
                     "pct_D_lost_vote_won_majority": round(100 * float(((s >= 8) & (tg < 0.5)).sum() / max((tg < 0.5).sum(), 1)), 1),
                     "pct_R_lost_vote_won_majority": round(100 * float(((s <= 6) & (tg > 0.5)).sum() / max((tg > 0.5).sum(), 1)), 1),
                     "districts_flip_prob_10_90": int(((pD > 0.1) & (pD < 0.9)).sum()),
                     "D_seats_at_50pct": round(float(m[np.argmin(np.abs(grid - 0.5))]), 2),
                     "seats_per_point_48_52": round(float(np.polyfit(100 * grid[sel_], m[sel_], 1)[0]), 2)})
summ = pd.DataFrame(rows)
summ.to_csv(f"{OUT}/stress_test_summary.csv", index=False)
print(summ.to_string(index=False), flush=True)

# the base maps must reproduce v1.3 exactly
v13 = pd.read_csv(f"{SIM}/simulation_summary.csv")
base = summ[~summ["map"].str.startswith("Alternative")][v13.columns].reset_index(drop=True)
assert base.to_csv(index=False) == v13.to_csv(index=False), "enacted/typical results differ from v1.3"
print("enacted and typical maps reproduce v1.3 exactly", flush=True)

sw = sweep["bootstrap"]
bands = {}
for lab, ks in [("enacted", [0]), ("typical", list(range(1, 6))), ("alternative", list(range(6, 6 + N_PICKS)))]:
    x = sw[ks].transpose(1, 0, 2).reshape(len(grid), -1)
    bands[lab] = (x.mean(1), *np.percentile(x, [5, 95], axis=1))
pd.DataFrame({"statewide_D_pct": 100 * grid, **{f"{lab}_{s}": v.round(2) for lab, b in bands.items()
                                                for s, v in zip(("mean", "p5", "p95"), b)}}).to_csv(f"{OUT}/seats_votes_sweep.csv", index=False)
for t in (7, 8):
    print(f"mean reaches {t} D seats: " + ", ".join(f"{lab} {100 * grid[np.argmax(b[0] >= t)]:.1f}%" for lab, b in bands.items()))

# ---------------------------------------------------------------- figure 11: seats-votes bands
REP, NEU, ALT, MUTED = "#c8443a", "#3f5f8a", "#2f8f6f", "#6b7280"
plt.rcParams.update({"font.size": 10, "axes.titlesize": 11, "axes.labelsize": 11, "xtick.labelsize": 9,
                     "ytick.labelsize": 9, "legend.fontsize": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "legend.frameon": False})
fig, ax = plt.subplots(figsize=(7.2, 4.6), layout="constrained")
x = 100 * grid
for lab, col, ls, name in [("typical", NEU, "-", "Typical neutral maps (5)"), ("alternative", ALT, "--", "Alternative maps (3)"),
                           ("enacted", REP, "-", "2025 enacted map")]:
    m, lo, hi = bands[lab]
    ax.fill_between(x, lo, hi, color=col, alpha=0.15, lw=0)
    ax.plot(x, m, color=col, lw=2, ls=ls, label=name)
ax.axvline(50, color=MUTED, ls=":", lw=1); ax.axhline(7, color=MUTED, ls=":", lw=1)
ax.set_xlim(40, 60); ax.set_ylim(0, 14.4); ax.set_xticks(range(40, 61, 2)); ax.set_yticks(range(0, 15, 2))
ax.set_xlabel("Statewide Democratic share of two-party vote (%)"); ax.set_ylabel("Democratic seats won (of 14)")
ax.set_title("Seats as the statewide vote moves (mean, 5th–95th pct bands)", loc="left")
fig.legend(loc="outside lower center", ncols=3)
fig.savefig(f"{OUT}/fig11_alternatives_seats_votes.png", dpi=200, bbox_inches="tight")
plt.close(fig)

# ---------------------------------------------------------------- figure 10: maps
import maps  # noqa: E402
fig, axs = plt.subplots(2, 2, figsize=(14, 7.4))
maps.draw(axs[0, 0], maps.enacted_plan(), "2025 enacted map")
for k, i in enumerate(picked):
    r = sel.iloc[k]
    maps.draw(axs.flat[k + 1], dict(zip(GEO, plans[i] + 1)), f"Alternative {k + 1}",
              sub=f"{r.competitive_avg:.1f} competitive districts on average; {r.county_splits} counties split")
sm = plt.cm.ScalarMappable(cmap=maps.CMAP, norm=maps.NORM)
cb = fig.colorbar(sm, ax=axs, orientation="horizontal", fraction=0.03, pad=0.03, aspect=60)
cb.set_label("District Democratic share of 2024 presidential two-party vote")
cb.set_ticks([0.25, 0.35, 0.5, 0.65, 0.75]); cb.set_ticklabels(["25%", "35%", "50%", "65%", "75%"])
fig.savefig(f"{OUT}/fig10_alternative_maps.png", dpi=150, bbox_inches="tight")
plt.close(fig)
print("figures done", flush=True)
