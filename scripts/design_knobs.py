"""The design knobs: what each map-drawing choice buys and costs (report section 9).

1. Trade-offs across the 100,000 neutral plans: the most competitive plan reachable at each level of
   responsiveness (the frontier), and how competitive-band width, county-split limits and compactness
   limits move the goal scores.
2. Pick the best goal-meeting map from each capped search (optimize_maps.py with RESP_CAP 0.45 and 0.8)
   and recheck it from scratch.
3. Stress-test the capped maps on the same simulated elections as sections 7-8 (the enacted, typical and
   v1.4 alternative maps keep their numbers).
   v1.6: a third search caps the steepest 2-point stretch of the seats-votes curve over 45-55% at the
   neutral median (optimize_maps.py CAP_MODE wide), so the cap cannot be met by moving districts just outside +/-2.
4. Durability: project each precinct's 2016->2024 presidential shift (beyond the statewide swing) forward
   4 and 8 years and recompute every map's seats at 50/50 and competitive districts.
5. Write tables and figures 12-13 to results/design_knobs/.

Usage: python design_knobs.py        (about 5 minutes)
"""
import os, sys, glob, json
import numpy as np, pandas as pd, networkx as nx
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from simulator import (ROOT, ELECTIONS, GEO, asg, Dv, T, L, state, OH_ENACTED, full,
                       draw_precincts, seats_for_maps, onehot)

OUT = os.path.join(ROOT, "results", "design_knobs")
ALT = os.path.join(ROOT, "results", "alternatives")
SIM = os.path.join(ROOT, "results", "simulations")
os.makedirs(OUT, exist_ok=True)
MAX_SPLITS, MAX_CUT = 12, 747
CAPS = {"045": 0.45, "080": 0.80}
WIDE_CAP = 0.93          # neutral median of the steepest 2-point stretch, 45-55%
SHIFTS = np.round(np.arange(-0.05, 0.0501, 0.01), 2)


def goal_scores(sh, st=None, band=(0.45, 0.55)):
    """sh: (n, 14 elections, 14 districts) Democratic shares. Returns competitive, seats at 50/50, responsiveness."""
    st = state if st is None else st
    comp = ((sh >= band[0]) & (sh < band[1])).sum(-1).mean(-1)
    adj = sh + (0.5 - st)[None, :, None]
    seats50 = (adj > 0.5).sum(-1).mean(-1)
    resp = (((adj + 0.02) > 0.5).sum(-1) - ((adj - 0.02) > 0.5).sum(-1)).mean(-1) / 4
    return comp, seats50, resp


def steepest(sh, st=None):
    """Steepest 2-point stretch of the mean (over elections) seats-votes curve between 45% and 55% statewide."""
    st = state if st is None else st
    adj = sh + (0.5 - st)[None, :, None]
    curve = np.stack([((adj + d) > 0.5).sum(-1).mean(-1) for d in SHIFTS], -1)
    return ((curve[:, 2:] - curve[:, :-2]) / 2).max(-1)


def shares(onehots, D=None):
    D = Dv if D is None else D
    return np.stack([np.sort((D @ oh) / (T @ oh), axis=1) for oh in onehots])


# ---------------------------------------------------------------- 1. neutral trade-offs
Zm = [np.load(f) for f in sorted(glob.glob(f"{ROOT}/results/ensemble/chain_*.npz"))]
SH_ens = np.stack([np.concatenate([z[e] for z in Zm]) for e in ELECTIONS], 1)
splits_ens = np.concatenate([z["splits"] for z in Zm]); cut_ens = np.concatenate([z["cut"] for z in Zm])
comp_e, s50_e, resp_e = goal_scores(SH_ens)
RESP_MED = float(np.median(resp_e))
lawful = (splits_ens <= MAX_SPLITS) & (cut_ens <= MAX_CUT)
fair = lawful & (np.abs(s50_e - 7) <= 1)
bins = np.round(np.arange(0.0, 1.7, 0.1), 2)
rows = []
for lo in bins:
    m = (resp_e >= lo) & (resp_e < lo + 0.1)
    rows.append({"resp_from": lo, "resp_to": round(lo + 0.1, 2), "n_neutral_plans": int(m.sum()),
                 "max_competitive": round(float(comp_e[m].max()), 2) if m.any() else np.nan,
                 "median_competitive": round(float(np.median(comp_e[m])), 2) if m.any() else np.nan,
                 "max_competitive_within_limits_and_bias": round(float(comp_e[m & fair].max()), 2) if (m & fair).any() else np.nan})
frontier = pd.DataFrame(rows)
frontier.to_csv(f"{OUT}/frontier_neutral.csv", index=False)
print(frontier.to_string(index=False), flush=True)
print(f"correlation competitive vs responsiveness across neutral plans: {np.corrcoef(comp_e, resp_e)[0, 1]:.2f}", flush=True)

# knob impacts measured on neutral plans
imp = []
for lab, band in [("42.5-57.5% (wide)", (0.425, 0.575)), ("45-55% (used here)", (0.45, 0.55)), ("47.5-52.5% (narrow)", (0.475, 0.525))]:
    c, _, _ = goal_scores(SH_ens, band=band)
    imp.append({"knob": "competitive band", "setting": lab, "neutral_plans": len(c), "median_competitive": round(float(np.median(c)), 2),
                "median_seats_at_50": round(float(np.median(s50_e)), 2), "median_responsiveness": round(RESP_MED, 3)})
for lab, m in [("<= 9", splits_ens <= 9), ("10-12", (splits_ens >= 10) & (splits_ens <= 12)), ("13-15", (splits_ens >= 13) & (splits_ens <= 15)), (">= 16", splits_ens >= 16)]:
    imp.append({"knob": "county splits", "setting": lab, "neutral_plans": int(m.sum()), "median_competitive": round(float(np.median(comp_e[m])), 2),
                "median_seats_at_50": round(float(np.median(s50_e[m])), 2), "median_responsiveness": round(float(np.median(resp_e[m])), 3)})
q = np.percentile(cut_ens, [25, 50, 75])
for lab, m in [(f"most compact quarter (< {q[0]:.0f} cut edges)", cut_ens < q[0]), (f"{q[0]:.0f}-{q[1]:.0f}", (cut_ens >= q[0]) & (cut_ens < q[1])),
               (f"{q[1]:.0f}-{q[2]:.0f}", (cut_ens >= q[1]) & (cut_ens < q[2])), (f"least compact quarter (>= {q[2]:.0f})", cut_ens >= q[2])]:
    imp.append({"knob": "compactness", "setting": lab, "neutral_plans": int(m.sum()), "median_competitive": round(float(np.median(comp_e[m])), 2),
                "median_seats_at_50": round(float(np.median(s50_e[m])), 2), "median_responsiveness": round(float(np.median(resp_e[m])), 3)})
impdf = pd.DataFrame(imp)
impdf.to_csv(f"{OUT}/knob_impacts_neutral.csv", index=False)
print(impdf.to_string(index=False), flush=True)

# ---------------------------------------------------------------- 2. capped picks
DATA = os.path.join(ROOT, "data", "dra_nc_2020")
adj = json.load(open(os.path.join(DATA, "NC_2020_graph.json")))
G = nx.Graph()
for k, nb in adj.items():
    if k != "OUT_OF_STATE":
        G.add_node(k); G.add_edges_from((k, n) for n in nb if n != "OUT_OF_STATE")
pos = {g_: i for i, g_ in enumerate(GEO)}
EIDX = np.array([(pos[a], pos[b]) for a, b in G.edges()])
pop = pd.read_csv(os.path.join(DATA, "demographic_data_NC.v08.csv"), dtype={"GEOID20": str}).set_index("GEOID20").loc[GEO, "T_20_CENS_Total"].values
county = np.array([g_[2:5] for g_ in GEO])


def criteria(a):
    cut = int((a[EIDX[:, 0]] != a[EIDX[:, 1]]).sum())
    splits = int(pd.Series(a).groupby(county).nunique().gt(1).sum())
    p = np.bincount(a, weights=pop, minlength=14)
    dev = float(np.abs(p / (pop.sum() / 14) - 1).max())
    return cut, splits, dev, all(nx.is_connected(G.subgraph(GEO[a == d])) for d in range(14))


cap_rows, cap_plans = [], {}
for tag, cap in CAPS.items():
    plans, src = [], []
    for f in sorted(glob.glob(f"{OUT}/search_cap{tag}_*.npz")):
        z = np.load(f)
        idx = np.array([pos[g_] for g_ in z["geoids"]])
        for j, ag in enumerate(z["assign"]):
            a = np.empty_like(ag); a[idx] = ag
            plans.append(a.astype(int)); src.append((os.path.basename(f), int(z["burst"][j])))
    plans = np.array(plans)
    c, s5, r = goal_scores(shares([onehot(a) for a in plans]))
    crit = np.array([criteria(a)[:2] for a in plans])
    ok = (c >= 5) & (np.abs(s5 - 7) <= 1) & (r >= RESP_MED) & (r <= cap) & (crit[:, 1] <= MAX_SPLITS) & (crit[:, 0] <= MAX_CUT)
    sc = c - 2 * np.maximum(0, np.abs(s5 - 7) - 0.5)
    assert ok.any(), f"no plan meets every goal under cap {cap}"
    i = int(np.argmax(np.where(ok, sc, -np.inf)))
    cut, splits, dev, contiguous = criteria(plans[i])
    assert contiguous and dev <= 0.01 + 1e-9
    cap_plans[tag] = plans[i]
    cap_rows.append({"setting": f"Responsiveness cap {cap}", "search_file": src[i][0], "burst": src[i][1], "plans_saved": len(plans),
                     "plans_meeting_goals": int(ok.sum()), "competitive_avg": round(float(c[i]), 2), "seats_at_50": round(float(s5[i]), 2),
                     "responsiveness": round(float(r[i]), 3), "county_splits": splits, "cut_edges": cut,
                     "max_pop_deviation_pct": round(100 * dev, 3), "contiguous": contiguous})
plans, src = [], []
for f in sorted(glob.glob(f"{OUT}/search_wide093_*.npz")):
    z = np.load(f)
    idx = np.array([pos[g_] for g_ in z["geoids"]])
    for j, ag in enumerate(z["assign"]):
        a = np.empty_like(ag); a[idx] = ag
        plans.append(a.astype(int)); src.append((os.path.basename(f), int(z["burst"][j])))
plans = np.array(plans)
shw = shares([onehot(a) for a in plans])
c, s5, r = goal_scores(shw); stp = steepest(shw)
crit = np.array([criteria(a)[:2] for a in plans])
ok = (c >= 5) & (np.abs(s5 - 7) <= 1) & (stp <= WIDE_CAP + 1e-9) & (crit[:, 1] <= MAX_SPLITS) & (crit[:, 0] <= MAX_CUT)
sc = c - 2 * np.maximum(0, np.abs(s5 - 7) - 0.5)
assert ok.any(), "no plan meets every goal under the wide-range cap"
i = int(np.argmax(np.where(ok, sc, -np.inf)))
cut, splits, dev, contiguous = criteria(plans[i])
assert contiguous and dev <= 0.01 + 1e-9
WIDE_PLAN = plans[i]
cap_rows.append({"setting": f"Wide-range cap {WIDE_CAP} (steepest 2-point stretch, 45-55%)", "search_file": src[i][0], "burst": src[i][1],
                 "plans_saved": len(plans), "plans_meeting_goals": int(ok.sum()), "competitive_avg": round(float(c[i]), 2),
                 "seats_at_50": round(float(s5[i]), 2), "responsiveness": round(float(r[i]), 3), "county_splits": splits, "cut_edges": cut,
                 "max_pop_deviation_pct": round(100 * dev, 3), "contiguous": contiguous})
capdf = pd.DataFrame(cap_rows)
capdf.to_csv(f"{OUT}/capped_maps_selected.csv", index=False)
print(capdf.to_string(index=False), flush=True)
pd.DataFrame({**{f"cap_{CAPS[t]}": cap_plans[t] + 1 for t in CAPS}, f"wide_cap_{WIDE_CAP}": WIDE_PLAN + 1},
             index=pd.Index(GEO, name="GEOID20")).to_csv(f"{OUT}/capped_maps_assign.csv")

# ---------------------------------------------------------------- 3. stress test (v1.3/v1.4 random numbers for existing maps)
typ = pd.read_csv(f"{SIM}/typical_maps_assign.csv", dtype={"GEOID20": str}).set_index("GEOID20").loc[GEO].values.T - 1
alt = pd.read_csv(f"{ALT}/alternatives_assign.csv", dtype={"GEOID20": str}).set_index("GEOID20").loc[GEO].values.T - 1
OH_BASE = [OH_ENACTED] + [onehot(a) for a in typ]
OH_ALT = [onehot(a) for a in alt]
OH_CAP = [onehot(cap_plans[t]) for t in CAPS]
OH_WIDE = [onehot(WIDE_PLAN)]
MAPS = (["Enacted 2025"] + [f"Typical {k}" for k in range(1, 6)] + [f"Alternative {k}" for k in range(1, 4)]
        + [f"Capped {CAPS[t]}" for t in CAPS] + [f"Wide cap {WIDE_CAP}"])
rng, rng_alt, rng_cap = np.random.default_rng(2026), np.random.default_rng(2027), np.random.default_rng(2028)
rng_wide = np.random.default_rng(2029)


def run3(Ls, Tw):
    a = seats_for_maps(Ls, Tw, OH_BASE, rng); b = seats_for_maps(Ls, Tw, OH_ALT, rng_alt); c = seats_for_maps(Ls, Tw, OH_CAP, rng_cap)
    d = seats_for_maps(Ls, Tw, OH_WIDE, rng_wide)
    return np.concatenate([a[0], b[0], c[0], d[0]]), np.concatenate([a[1], b[1], c[1], d[1]])


hist = {}
for method in ("bootstrap", "factor"):
    S_all, SH_all, TG = [], [], []
    for _ in range(5):
        Ls, Tw, tgt = draw_precincts(full, 2000, rng, method)
        s, sh = run3(Ls, Tw)
        S_all.append(s); SH_all.append(sh); TG.append(tgt)
    hist[method] = {"seats": np.concatenate(S_all, 1), "shares": np.concatenate(SH_all, 1), "target": np.concatenate(TG)}
grid = np.round(np.arange(0.40, 0.6001, 0.005), 3)
sweep = {}
for method in ("bootstrap", "factor"):
    out = np.zeros((len(MAPS), len(grid), 1000), dtype=np.int8)
    for gi, t in enumerate(grid):
        Ls, Tw, _ = draw_precincts(full, 1000, rng, method, target=t)
        out[:, gi] = run3(Ls, Tw)[0]
    sweep[method] = out
rows = []
for method in ("bootstrap", "factor"):
    S = hist[method]["seats"]; tg = hist[method]["target"]
    for k, name in enumerate(MAPS):
        s = S[k]; pD = (hist[method]["shares"][k] > 0.5).mean(0); m = sweep[method][k].mean(1)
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
prev = pd.read_csv(f"{ALT}/stress_test_summary.csv")
assert summ[~summ["map"].str.startswith(("Capped", "Wide"))][prev.columns].reset_index(drop=True).to_csv(index=False) == prev.to_csv(index=False), \
    "existing maps' results differ from v1.4"
print("enacted, typical and v1.4 alternative maps reproduce v1.4 exactly", flush=True)
sw = sweep["bootstrap"]
groups = [("Enacted 2025", [0]), ("Typical neutral (5)", list(range(1, 6))), ("Capped at 0.45", [9]), ("Capped at 0.8", [10]),
          ("Uncapped alternatives (3)", [6, 7, 8]), ("Wide-range cap 0.93", [11])]
bands = {}
for lab, ks in groups:
    x = sw[ks].transpose(1, 0, 2).reshape(len(grid), -1)
    bands[lab] = (x.mean(1), *np.percentile(x, [5, 95], axis=1))
pd.DataFrame({"statewide_D_pct": 100 * grid, **{f"{lab}|{s}": v.round(2) for lab, b in bands.items() for s, v in zip(("mean", "p5", "p95"), b)}}
             ).to_csv(f"{OUT}/seats_votes_sweep.csv", index=False)
win = (grid >= 0.45 - 1e-9) & (grid <= 0.55 + 1e-9)
srows = []
for lab, (m, _, _) in bands.items():
    mm, xs = m[win], 100 * grid[win]
    st = (mm[4:] - mm[:-4]) / 2                     # 2-point stretches on the half-point grid
    k = int(np.argmax(st))
    srows.append({"group": lab, "steepest_simulated_2pt_stretch_45_55": round(float(st.max()), 2), "steepest_from_pct": xs[k],
                  "seats_at_45": round(float(mm[0]), 1), "seats_at_50": round(float(mm[len(mm) // 2]), 1), "seats_at_55": round(float(mm[-1]), 1)})
pd.DataFrame(srows).to_csv(f"{OUT}/steepness_simulated.csv", index=False)
print(pd.DataFrame(srows).to_string(index=False), flush=True)

# ---------------------------------------------------------------- 4. durability against drift
i16, i24 = ELECTIONS.index("16_PRES"), ELECTIONS.index("24_PRES")
dL = L[i24] - L[i16]
w = T[i24] / T[i24].sum()
drift = np.clip(dL - (w * dL).sum(), -2, 2)        # each precinct's 8-year shift beyond the statewide swing (logit)
P = np.clip(Dv / T, 1e-6, 1 - 1e-6)
LOGIT = np.log(P / (1 - P))
cands = [np.load(f"{ROOT}/results/candidates/cand_{s}.npz") for s in (55, 66)]
cand_plans = []
for c in cands:
    idx = np.array([pos[g_] for g_ in c["geoids"]])
    for ag in c["assign"]:
        a = np.empty_like(ag); a[idx] = ag; cand_plans.append(a.astype(int))
OH_CAND = [onehot(a) for a in cand_plans]
NAMED = MAPS
OH_NAMED = OH_BASE + OH_ALT + OH_CAP + OH_WIDE
drows = []
base_scores = None
for years in (0, 4, 8):
    Dh = T / (1 + np.exp(-(LOGIT + (years / 8) * drift[None, :])))     # the same formula at 0 years, as a check
    st_h = Dh.sum(1) / T.sum(1)
    cN, sN, rN = goal_scores(shares(OH_NAMED, Dh), st_h)
    cC, sC, rC = goal_scores(shares(OH_CAND, Dh), st_h)
    if years == 0:
        base_scores = (cN.copy(), sN.copy())
        c_ref, s_ref, _ = goal_scores(shares(OH_NAMED))
        assert np.allclose(cN, c_ref) and np.allclose(sN, s_ref), "zero-year projection does not match current scores"
    for k, name in enumerate(NAMED):
        drows.append({"years_ahead": years, "map": name, "competitive_avg": round(float(cN[k]), 2), "seats_at_50": round(float(sN[k]), 2),
                      "change_in_seats_at_50": round(float(sN[k] - base_scores[1][k]), 2)})
    drows.append({"years_ahead": years, "map": "Neutral candidate pool (1,000) median", "competitive_avg": round(float(np.median(cC)), 2),
                  "seats_at_50": round(float(np.median(sC)), 2), "change_in_seats_at_50": np.nan})
    if years == 0:
        cand0 = sC.copy()
    else:
        drows[-1]["change_in_seats_at_50"] = round(float(np.median(sC - cand0)), 2)
    print(f"drift {years}y: statewide D share by election moves by {100 * (st_h - state).mean():+.2f} points on average", flush=True)
dd = pd.DataFrame(drows)
dd.to_csv(f"{OUT}/drift_durability.csv", index=False)
sh_named = shares(OH_NAMED)
pd.DataFrame({"map": NAMED, "steepest_2pt_stretch_45_55": steepest(sh_named).round(3),
              "responsiveness_pm2": goal_scores(sh_named)[2].round(3)}).to_csv(f"{OUT}/steepness_named_maps.csv", index=False)
st_ens = steepest(SH_ens)
pd.DataFrame({"statistic": ["neutral median", "neutral 5th pct", "neutral 95th pct"],
              "steepest_2pt_stretch_45_55": np.round([np.median(st_ens), *np.percentile(st_ens, [5, 95])], 3)}).to_csv(f"{OUT}/steepness_neutral.csv", index=False)
print(dd.pivot_table(index="map", columns="years_ahead", values=["seats_at_50", "competitive_avg"], sort=False).to_string(), flush=True)

# ---------------------------------------------------------------- figures
plt.rcParams.update({"font.size": 10, "axes.titlesize": 11, "axes.labelsize": 11, "xtick.labelsize": 9,
                     "ytick.labelsize": 9, "legend.fontsize": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "legend.frameon": False})
REP, NEU, ALTC, C45, C80, WIDEC = "#c8443a", "#3f5f8a", "#2f8f6f", "#8a5a9e", "#d08a2b", "#1f2328"
# figure 12: competitiveness vs responsiveness
fig, ax = plt.subplots(figsize=(7.2, 4.8), layout="constrained")
hb = ax.hexbin(resp_e, comp_e, gridsize=40, cmap="Greys", mincnt=1, bins="log", linewidths=0)
fr = frontier.dropna(subset=["max_competitive_within_limits_and_bias"])
ax.plot(fr.resp_from + 0.05, fr.max_competitive_within_limits_and_bias, color="#1f2328", lw=1.2, ls="--",
        label="Most competitive neutral plan (within limits, fair at 50/50)")
pts = goal_scores(shares(OH_NAMED))
mk = [("Enacted 2025", [0], REP, "s"), ("Typical neutral", list(range(1, 6)), NEU, "o"), ("Uncapped alternatives", [6, 7, 8], ALTC, "D"),
      ("Capped at 0.8", [10], C80, "^"), ("Capped at 0.45", [9], C45, "v"), ("Wide-range cap 0.93", [11], WIDEC, "*")]
for lab, ks, col, m in mk:
    ax.scatter(pts[2][ks], pts[0][ks], s=55, color=col, marker=m, edgecolor="white", lw=0.8, zorder=3, label=lab)
ax.set_xlabel("Responsiveness: seats gained per point of statewide vote (48–52%)")
ax.set_ylabel("Competitive districts (45–55% D), average")
ax.set_title("Among neutral plans, more competitive maps are more responsive", loc="left")
ax.set_xlim(-0.05, 1.95); ax.set_ylim(0, 12)
cb = fig.colorbar(hb, ax=ax, pad=0.01); cb.set_label("Neutral plans (log count)")
fig.legend(loc="outside lower center", ncols=2)
fig.savefig(f"{OUT}/fig12_competitiveness_vs_responsiveness.png", dpi=200, bbox_inches="tight")
plt.close(fig)
# figure 13: seats-votes curves by setting
fig, ax = plt.subplots(figsize=(7.2, 4.6), layout="constrained")
x = 100 * grid
for (lab, _), col, ls in zip(groups, [REP, NEU, C45, C80, ALTC, WIDEC], ["-", "-", "-", "-", "--", "-."]):
    m, lo, hi = bands[lab]
    if lab in ("Enacted 2025", "Typical neutral (5)"):
        ax.fill_between(x, lo, hi, color=col, alpha=0.12, lw=0)
    ax.plot(x, m, color=col, lw=2, ls=ls, label=lab)
ax.axvline(50, color="#6b7280", ls=":", lw=1); ax.axhline(7, color="#6b7280", ls=":", lw=1)
ax.set_xlim(40, 60); ax.set_ylim(0, 14.4); ax.set_xticks(range(40, 61, 2)); ax.set_yticks(range(0, 15, 2))
ax.set_xlabel("Statewide Democratic share of two-party vote (%)"); ax.set_ylabel("Democratic seats won (of 14)")
ax.set_title("How the cap is measured decides the slope (mean seats; bands 5th–95th pct)", loc="left")
fig.legend(loc="outside lower center", ncols=3)
fig.savefig(f"{OUT}/fig13_seats_votes_by_setting.png", dpi=200, bbox_inches="tight")
plt.close(fig)
print("figures done", flush=True)
