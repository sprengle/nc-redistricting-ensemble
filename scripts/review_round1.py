"""Round 1 review analyses (v1.7). Re-uses the v1.6 simulator, ensemble and saved maps; runs no new map searches.

Writes results/round1/:
  B1 candidate_effect_sensitivity.csv   candidate-effect size 0-2x the estimate, with and without a common House offset
  B2 validation_year_out.csv            leave-one-election-year-out (and leave-one-contest-out) coverage, with and without candidate effects
  B3 wrong_winner_by_bin.csv            wrong-winner rate by 1-point bin of the statewide share; statewide-share distribution
  B4 donor_curves.csv                   enacted-map seats-votes curve from each single swing pattern, and without the 2024 governor pattern
  B5 random_map_stress.csv              stress-test statistics for all 1,000 candidate-pool plans (summary in random_map_summary.csv)
  B6 district_check_2026.csv            2026 district shares vs simulator and three uniform-swing baselines (summary in district_check_2026_summary.csv)
  B7 steepness_ci.csv                   simulated steepest 2-point stretch with bootstrap intervals (4,000 draws per step)
  B8 steepness_location.csv             on-paper steepest stretch over 45-55 and 40-60 and its location, named maps vs neutral ensemble
  B9 drift_scenarios.csv                drift scaled 0, 0.5, 1, 1.5 and reversed; seats at 50% and 55%, competitive districts
  B10 seat_tails_2023_joint.csv         2023-map tail shares beside 2025; joint statistic across the 14 contests
Usage: python scripts/review_round1.py   (about 10-20 minutes)
"""
import os, sys, glob
import numpy as np, pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from simulator import (ELECTIONS, GEO, L, T, Dv, state, SIG_CAND, OH_ENACTED, full, build_model, solve_shift,
                       draw_precincts, onehot, sigmoid, asg)

OUT = os.path.join(ROOT, "results", "round1")
os.makedirs(OUT, exist_ok=True)
YEARS = {"2016": [0, 1, 2, 3], "2020": [4, 5, 6, 7], "2022": [8], "2024": [9, 10, 11, 12, 13]}


def load_assign(path):
    df = pd.read_csv(path, dtype={"GEOID20": str}).set_index("GEOID20").loc[GEO]
    return {c: onehot((df[c].values - df[c].values.min()).astype(int)) for c in df.columns}


TYP = list(load_assign(f"{ROOT}/results/simulations/typical_maps_assign.csv").values())
ALT = list(load_assign(f"{ROOT}/results/alternatives/alternatives_assign.csv").values())
CAP = list(load_assign(f"{ROOT}/results/design_knobs/capped_maps_assign.csv").values())   # cap 0.45, cap 0.8, wide 0.93
OH_2023 = onehot(asg.loc[GEO, "cd2023"].values - 1)
NAMED = ["Enacted 2025"] + [f"Typical {k}" for k in range(1, 6)] + [f"Alternative {k}" for k in range(1, 4)] + ["Capped 0.45", "Capped 0.8", "Wide cap 0.93"]
OH_NAMED = [OH_ENACTED] + TYP + ALT + CAP
BASE = [OH_ENACTED] + TYP


def seats2(Ls, Tw, onehots, rng, mult=1.0, off_sd=0.0):
    """Like simulator.seats_for_maps, with the candidate-effect sd scaled and an optional common (statewide) House offset."""
    Dp = Tw * sigmoid(Ls)
    off = rng.normal(0, off_sd, (Ls.shape[0], 1)) if off_sd > 0 else 0.0
    S, SH = [], []
    for oh in onehots:
        dD = Dp @ oh; dT = Tw @ oh
        sh = sigmoid(np.log(dD / (dT - dD)) + off + rng.normal(0, SIG_CAND * mult, dD.shape))
        S.append((sh > 0.5).sum(1)); SH.append(sh)
    return np.array(S), np.array(SH)


def stress_stats(s, sh, tg):
    pD = (sh > 0.5).mean(0)
    return {"mean_D_seats": s.mean(),
            "wrong_winner_D_vote_R_majority_pct": 100 * ((s <= 6) & (tg > 0.5)).sum() / max((tg > 0.5).sum(), 1),
            "wrong_winner_R_vote_D_majority_pct": 100 * ((s >= 8) & (tg < 0.5)).sum() / max((tg < 0.5).sum(), 1),
            "districts_flip_10_90": int(((pD > 0.1) & (pD < 0.9)).sum())}


def sweep_stats(rng, onehots, mult=1.0, off_sd=0.0, n=2000, pts=(0.48, 0.49, 0.50, 0.51, 0.52, 0.575)):
    res = {}
    for t in pts:
        Ls, Tw, _ = draw_precincts(full, n, rng, "bootstrap", target=t)
        res[t] = seats2(Ls, Tw, onehots, rng, mult, off_sd)[0]
    out = []
    g = np.array([0.48, 0.49, 0.50, 0.51, 0.52])
    for k in range(len(onehots)):
        m = np.array([res[t][k].mean() for t in g])
        s57 = res[0.575][k]
        out.append({"D_seats_at_50": res[0.50][k].mean(), "seats_per_point_48_52": np.polyfit(100 * g, m, 1)[0],
                    "D_seats_at_57_5_mean": s57.mean(), "D_seats_at_57_5_p5": np.percentile(s57, 5), "D_seats_at_57_5_p95": np.percentile(s57, 95)})
    return out


# ---------------------------------------------------------------- B1 candidate-effect sensitivity
print("B1 candidate-effect sensitivity", flush=True)
rows = []
hist_base = None
for off_sd in (0.0, 0.08):
    for mult in (0.0, 0.5, 1.0, 1.5, 2.0):
        rng = np.random.default_rng(3101)
        Ls, Tw, tg = draw_precincts(full, 10000, rng, "bootstrap")
        s, sh = seats2(Ls, Tw, BASE, rng, mult, off_sd)
        if off_sd == 0 and mult == 1.0:
            hist_base = (s, tg)
        sw = sweep_stats(rng, BASE, mult, off_sd)
        for k, oh in enumerate(BASE):
            r = {"candidate_effect_multiple": mult, "house_offset_sd_logit": off_sd, "map": (["Enacted 2025"] + [f"Typical {i}" for i in range(1, 6)])[k]}
            r.update(stress_stats(s[k], sh[k], tg)); r.update(sw[k]); rows.append(r)
b1 = pd.DataFrame(rows).round(2)
b1.to_csv(f"{OUT}/candidate_effect_sensitivity.csv", index=False)
agg = b1.assign(group=np.where(b1["map"] == "Enacted 2025", "Enacted", "Typical")).groupby(
    ["house_offset_sd_logit", "candidate_effect_multiple", "group"]).agg(
    ww=("wrong_winner_D_vote_R_majority_pct", lambda x: f"{x.min():.1f}-{x.max():.1f}" if len(x) > 1 else f"{x.iloc[0]:.1f}"),
    spp=("seats_per_point_48_52", lambda x: f"{x.min():.2f}-{x.max():.2f}" if len(x) > 1 else f"{x.iloc[0]:.2f}"),
    s50=("D_seats_at_50", lambda x: f"{x.min():.2f}-{x.max():.2f}" if len(x) > 1 else f"{x.iloc[0]:.2f}"),
    flip=("districts_flip_10_90", lambda x: f"{x.min()}-{x.max()}" if len(x) > 1 else f"{x.iloc[0]}"),
    s575=("D_seats_at_57_5_mean", lambda x: f"{x.min():.1f}-{x.max():.1f}" if len(x) > 1 else f"{x.iloc[0]:.1f}"))
print(agg.to_string(), flush=True)

# ---------------------------------------------------------------- B2 validation
print("B2 validation", flush=True)
rng = np.random.default_rng(3102)
actual = np.array([[(((Dv[i] @ oh) / (T[i] @ oh)) > 0.5).sum() for i in range(14)] for oh in BASE])
vrows = []
for scheme in ("leave_one_year_out", "leave_one_contest_out"):
    for i, e in enumerate(ELECTIONS):
        yr = [y for y, ix in YEARS.items() if i in ix][0]
        train = [j for j in range(14) if (j not in YEARS[yr] if scheme == "leave_one_year_out" else j != i)]
        m = build_model(train)
        for method in ("bootstrap", "factor"):
            Ls, Tw, _ = draw_precincts(m, 3000, rng, method, target=state[i])
            for cand in (0.0, 1.0):
                sims = seats2(Ls, Tw, BASE, rng, cand)[0]
                for k in range(len(BASE)):
                    sk = sims[k]; a = actual[k, i]
                    lo, hi = np.percentile(sk, [5, 95])
                    vrows.append({"scheme": scheme, "election": e, "method": method, "candidate_effects": cand, "map": k,
                                  "actual_D": int(a), "p5": lo, "p95": hi, "inside_90": bool(lo <= a <= hi),
                                  "abs_err_median": abs(np.median(sk) - a), "pit": ((sk < a).mean() + (sk <= a).mean()) / 2})
b2 = pd.DataFrame(vrows)
b2.to_csv(f"{OUT}/validation_year_out.csv", index=False)
b2s = b2.assign(group=np.where(b2["map"] == 0, "Enacted", "Typical")).groupby(["scheme", "candidate_effects", "group", "method"]).agg(
    checks=("inside_90", "size"), inside=("inside_90", "sum"), coverage=("inside_90", "mean"), mae=("abs_err_median", "mean"),
    width=("p95", "mean")).reset_index()
b2s["width"] = b2s["width"] - b2.assign(group=np.where(b2["map"] == 0, "Enacted", "Typical")).groupby(["scheme", "candidate_effects", "group", "method"])["p5"].mean().values
b2s.round(3).to_csv(f"{OUT}/validation_summary.csv", index=False)
print(b2s.round(3).to_string(index=False), flush=True)

# ---------------------------------------------------------------- B3 wrong-winner by bin
print("B3 wrong-winner by bin", flush=True)
s, tg = hist_base
edges = np.arange(0.40, 0.611, 0.01)
brows = []
for lo in edges[:-1]:
    msk = (tg >= lo) & (tg < lo + 0.01)
    if msk.sum() == 0:
        continue
    r = {"statewide_D_from_pct": round(100 * lo, 1), "n_elections": int(msk.sum()), "share_of_elections_pct": round(100 * msk.mean(), 1),
         "enacted_mean_D": round(float(s[0][msk].mean()), 2)}
    for k in range(len(BASE)):
        r[f"{'enacted' if k == 0 else f'typical_{k}'}_R_majority_pct"] = round(100 * float((s[k][msk] <= 6).mean()), 1)
    brows.append(r)
b3 = pd.DataFrame(brows)
b3.to_csv(f"{OUT}/wrong_winner_by_bin.csv", index=False)
print(b3.to_string(index=False), flush=True)
print("statewide share of the 14 contests (D %):", np.round(100 * state, 1).tolist(), flush=True)

# ---------------------------------------------------------------- B4 donor curves
print("B4 donor curves", flush=True)
rng = np.random.default_rng(3104)
grid4 = np.round(np.arange(0.45, 0.601, 0.01), 3)
drows = []
for j, e in enumerate(ELECTIONS + ["all but 24_GOV"]):
    for t in grid4:
        n = 500
        if j < 14:
            P = np.broadcast_to(full["P"][j], (n, full["P"].shape[1])); Tw = np.broadcast_to(full["T"][j], (n, full["T"].shape[1]))
        else:
            pick = rng.choice([x for x in range(14) if x != ELECTIONS.index("24_GOV")], n)
            P = full["P"][pick]; Tw = full["T"][pick]
        Lb = full["M"] + P
        Ls = Lb + solve_shift(Lb, Tw, np.full(n, t))[:, None]
        sE = seats2(Ls, Tw, [OH_ENACTED], rng)[0][0]
        drows.append({"pattern": e, "statewide_D_pct": round(100 * t), "enacted_mean_D": sE.mean()})
b4 = pd.DataFrame(drows).pivot(index="pattern", columns="statewide_D_pct", values="enacted_mean_D").round(1)
b4.to_csv(f"{OUT}/donor_curves.csv")
print(b4[[50, 52, 54, 55, 56, 57, 58]].to_string(), flush=True)

# ---------------------------------------------------------------- B5 random-map stress test (1,000 candidate-pool plans)
print("B5 random-map stress test", flush=True)
pos = {g_: i for i, g_ in enumerate(GEO)}
POOL = []
for sd in (55, 66):
    c = np.load(f"{ROOT}/results/candidates/cand_{sd}.npz")
    idx = np.array([pos[g_] for g_ in c["geoids"]])
    for ag in c["assign"]:
        a = np.empty_like(ag); a[idx] = ag; POOL.append(onehot(a.astype(int)))
rng = np.random.default_rng(3105)
Ls, Tw, tg = draw_precincts(full, 2000, rng, "bootstrap")
SW = {t: draw_precincts(full, 500, rng, "bootstrap", target=t)[:2] for t in (0.48, 0.50, 0.52)}
rrows = []
for b0 in range(0, len(POOL), 50):
    chunk = POOL[b0:b0 + 50]
    s, sh = seats2(Ls, Tw, chunk, rng)
    swr = {t: seats2(*SW[t], chunk, rng)[0] for t in SW}
    for k in range(len(chunk)):
        r = {"plan": b0 + k}; r.update(stress_stats(s[k], sh[k], tg))
        r["D_seats_at_50"] = swr[0.50][k].mean(); r["seats_per_point_48_52"] = (swr[0.52][k].mean() - swr[0.48][k].mean()) / 4
        rrows.append(r)
s, sh = seats2(Ls, Tw, BASE, rng)
swr = {t: seats2(*SW[t], BASE, rng)[0] for t in SW}
for k in range(len(BASE)):
    r = {"plan": (["Enacted 2025"] + [f"Typical {i}" for i in range(1, 6)])[k]}
    r.update(stress_stats(s[k], sh[k], tg)); r["D_seats_at_50"] = swr[0.50][k].mean(); r["seats_per_point_48_52"] = (swr[0.52][k].mean() - swr[0.48][k].mean()) / 4
    rrows.append(r)
b5 = pd.DataFrame(rrows).round(3)
b5.to_csv(f"{OUT}/random_map_stress.csv", index=False)
pool = b5[b5["plan"].apply(lambda x: isinstance(x, (int, np.integer)))]
named5 = b5[~b5["plan"].apply(lambda x: isinstance(x, (int, np.integer)))].set_index("plan")
srows = []
for col in ["mean_D_seats", "wrong_winner_D_vote_R_majority_pct", "wrong_winner_R_vote_D_majority_pct", "districts_flip_10_90", "D_seats_at_50", "seats_per_point_48_52"]:
    v = pool[col].astype(float)
    e = float(named5.loc["Enacted 2025", col])
    typ = named5.drop("Enacted 2025")[col].astype(float)
    srows.append({"statistic": col, "pool_median": v.median(), "pool_p5": v.quantile(0.05), "pool_p95": v.quantile(0.95),
                  "pool_min": v.min(), "pool_max": v.max(), "enacted": e,
                  "enacted_percentile": 100 * (v < e).mean() + 50 * (v == e).mean(), "typical_min": typ.min(), "typical_max": typ.max()})
b5s = pd.DataFrame(srows).round(2)
b5s.to_csv(f"{OUT}/random_map_summary.csv", index=False)
print(b5s.to_string(index=False), flush=True)

# ---------------------------------------------------------------- B6 2026 district-level check
print("B6 2026 district check", flush=True)
ACT = {1: (157485, 146685), 2: (246446, 76976), 3: (118434, 118176), 4: (284548, 68019), 5: (139769, 139439), 6: (140707, 134103),
       7: (158391, 160701), 8: (142671, 147687), 9: (139457, 133199), 10: (144073, 146589), 11: (196252, 141886),
       12: (220770, 51022), 13: (160860, 152865), 14: (147920, 141353)}     # NCSBE canvass, last upload Nov 24, 2026 (D, R)
act = np.array([ACT[d][0] / sum(ACT[d]) for d in range(1, 15)])
TGT26 = sum(v[0] for v in ACT.values()) / sum(sum(v) for v in ACT.values())
rng = np.random.default_rng(3106)
Ls, Tw, _ = draw_precincts(full, 10000, rng, "bootstrap", target=TGT26)
sE, shE = seats2(Ls, Tw, [OH_ENACTED], rng)
shE = shE[0]
pred = {"Simulator (median)": np.median(shE, 0)}


def uniform_swing(row_L, row_T):
    sh = solve_shift(row_L[None, :], row_T[None, :], np.array([TGT26]))[0]
    p = row_T * sigmoid(row_L + sh)
    return (p @ OH_ENACTED) / (row_T @ OH_ENACTED)


pred["Uniform swing, 2024 president"] = uniform_swing(L[ELECTIONS.index("24_PRES")], T[ELECTIONS.index("24_PRES")])
pred["Uniform swing, 2024 governor"] = uniform_swing(L[ELECTIONS.index("24_GOV")], T[ELECTIONS.index("24_GOV")])
pred["Uniform swing, 14-contest average"] = uniform_swing(full["M"], T[ELECTIONS.index("24_PRES")])
rows6 = []
for d in range(14):
    r = {"district": d + 1, "actual_D_pct": 100 * act[d], "sim_p5": 100 * np.percentile(shE[:, d], 5), "sim_p95": 100 * np.percentile(shE[:, d], 95),
         "sim_P_D_win": 100 * (shE[:, d] > 0.5).mean()}
    for k, v in pred.items():
        r[k] = 100 * v[d]
    rows6.append(r)
b6 = pd.DataFrame(rows6).round(2)
b6.to_csv(f"{OUT}/district_check_2026.csv", index=False)
summ6 = []
for k, v in pred.items():
    err = 100 * (v - act)
    summ6.append({"model": k, "rmse_pts": np.sqrt((err ** 2).mean()), "mean_err_pts": err.mean(), "max_abs_err_pts": np.abs(err).max(),
                  "rank_corr": pd.Series(v).corr(pd.Series(act), method="spearman"), "predicted_D_seats": int((v > 0.5).sum()),
                  "correct_winners_of_14": int(((v > 0.5) == (act > 0.5)).sum())})
b6s = pd.DataFrame(summ6).round(3)
b6s.to_csv(f"{OUT}/district_check_2026_summary.csv", index=False)
print(b6.to_string(index=False)); print(b6s.to_string(index=False))
print(f"2026 statewide House D share {100 * TGT26:.2f}%; unweighted mean of district shares {100 * act.mean():.2f}%; "
      f"simulator inside 90% band in {int(((act >= np.percentile(shE, 5, 0)) & (act <= np.percentile(shE, 95, 0))).sum())} of 14 districts; "
      f"P(D seats = 11) {100 * (sE[0] == 11).mean():.1f}%, P(9-13) {100 * ((sE[0] >= 9) & (sE[0] <= 13)).mean():.1f}%, mean {sE[0].mean():.2f}", flush=True)

# ---------------------------------------------------------------- B7 + B8 simulated steepness with intervals, location, 40-60 window
print("B7/B8 steepness", flush=True)
rng = np.random.default_rng(3107)
grid7 = np.round(np.arange(0.40, 0.6001, 0.005), 3)
N7 = 4000
G7 = {"Enacted 2025": [OH_ENACTED], "Typical neutral (5)": TYP, "Capped 0.45": [CAP[0]], "Capped 0.8": [CAP[1]],
      "Uncapped alternatives (3)": ALT, "Wide cap 0.93": [CAP[2]]}
allmaps = [oh for v in G7.values() for oh in v]
S7 = np.zeros((len(allmaps), len(grid7), N7), dtype=np.int8)
for gi, t in enumerate(grid7):
    Ls, Tw, _ = draw_precincts(full, N7, rng, "bootstrap", target=t)
    S7[:, gi] = seats2(Ls, Tw, allmaps, rng)[0]


def steep(m, lo, hi):
    w = (grid7 >= lo - 1e-9) & (grid7 <= hi + 1e-9)
    mm, xs = m[w], 100 * grid7[w]
    st = (mm[4:] - mm[:-4]) / 2
    k = int(np.argmax(st))
    return st.max(), xs[k] + 1.0      # center of the steepest 2-point stretch


rows7 = []
pos_ = 0
for lab, ohs in G7.items():
    x = S7[pos_:pos_ + len(ohs)].transpose(1, 0, 2).reshape(len(grid7), -1); pos_ += len(ohs)
    m = x.mean(1)
    st45, c45 = steep(m, 0.45, 0.55); st40, c40 = steep(m, 0.40, 0.60)
    boots = []
    for b in range(400):
        idx = rng.integers(0, x.shape[1], x.shape[1])
        boots.append(steep(x[:, idx].mean(1), 0.45, 0.55)[0])
    rows7.append({"group": lab, "steepest_45_55": st45, "ci90_lo": np.percentile(boots, 5), "ci90_hi": np.percentile(boots, 95),
                  "center_45_55_pct": c45, "steepest_40_60": st40, "center_40_60_pct": c40})
b7 = pd.DataFrame(rows7).round(3)
b7.to_csv(f"{OUT}/steepness_ci.csv", index=False)
print(b7.to_string(index=False), flush=True)

# on-paper (uniform swing over the 14 contests) steepness and its location, neutral ensemble vs named maps
SHIFTS = np.round(np.arange(-0.10, 0.1001, 0.01), 2)


def paper_curve(sh):                     # sh (n, 14 elections, 14 districts)
    adj = sh + (0.5 - state)[None, :, None]
    return np.stack([((adj + d) > 0.5).sum(-1).mean(-1) for d in SHIFTS], -1)


def paper_steep(curve, lo, hi):
    xs = 50 + 100 * SHIFTS
    st = (curve[:, 2:] - curve[:, :-2]) / 2; ctr = xs[1:-1]
    w = (ctr >= lo + 1) & (ctr <= hi - 1)
    k = np.argmax(st[:, w], 1)
    return st[:, w].max(1), ctr[w][k]


Zm = [np.load(f) for f in sorted(glob.glob(f"{ROOT}/results/ensemble/chain_*.npz"))]
SH_ens = np.stack([np.concatenate([z[e] for z in Zm]) for e in ELECTIONS], 1)
cE = paper_curve(SH_ens)
e45, l45 = paper_steep(cE, 45, 55); e40, l40 = paper_steep(cE, 40, 60)
sh_named = np.stack([np.sort((Dv @ oh) / (T @ oh), axis=1) for oh in OH_NAMED])
cN = paper_curve(sh_named)
n45, nl45 = paper_steep(cN, 45, 55); n40, nl40 = paper_steep(cN, 40, 60)
rows8 = [{"map": "Neutral ensemble median", "steepest_45_55": np.median(e45), "steepest_40_60": np.median(e40),
          "center_40_60_pct": np.median(l40), "center_40_60_p5": np.percentile(l40, 5), "center_40_60_p95": np.percentile(l40, 95),
          "steepest_40_60_p5": np.percentile(e40, 5), "steepest_40_60_p95": np.percentile(e40, 95)}]
for k, nm in enumerate(NAMED):
    rows8.append({"map": nm, "steepest_45_55": n45[k], "steepest_40_60": n40[k], "center_40_60_pct": nl40[k],
                  "steepest_40_60_pctile_in_neutral": 100 * (e40 < n40[k]).mean(),
                  "center_40_60_pctile_in_neutral": 100 * (l40 < nl40[k]).mean() + 50 * (l40 == nl40[k]).mean()})
b8 = pd.DataFrame(rows8).round(3)
b8.to_csv(f"{OUT}/steepness_location.csv", index=False)
print(b8.to_string(index=False), flush=True)

# ---------------------------------------------------------------- B9 drift scenarios
print("B9 drift scenarios", flush=True)
i16, i24 = ELECTIONS.index("16_PRES"), ELECTIONS.index("24_PRES")
dL = L[i24] - L[i16]
w = T[i24] / T[i24].sum()
drift = np.clip(dL - (w * dL).sum(), -2, 2)
Pr = np.clip(Dv / T, 1e-6, 1 - 1e-6)
LOGIT = np.log(Pr / (1 - Pr))
POOLA = POOL
rows9 = []
for scale, lab in [(0.0, "no further drift"), (0.5, "half pace, 8 yrs"), (1.0, "same pace, 8 yrs (v1.6)"), (1.5, "1.5x pace, 8 yrs"), (-1.0, "reversal, 8 yrs")]:
    Dh = T / (1 + np.exp(-(LOGIT + scale * drift[None, :])))
    st_h = Dh.sum(1) / T.sum(1)
    for nm, ohs in [*[(n_, [o]) for n_, o in zip(NAMED, OH_NAMED)], ("Neutral pool (1,000) median", POOLA)]:
        sh = np.stack([np.sort((Dh @ oh) / (T @ oh), axis=1) for oh in ohs])
        adj = sh + (0.5 - st_h)[None, :, None]
        s50 = (adj > 0.5).sum(-1).mean(-1); s55 = ((adj + 0.05) > 0.5).sum(-1).mean(-1)
        comp = ((sh >= 0.45) & (sh < 0.55)).sum(-1).mean(-1)
        rows9.append({"scenario": lab, "scale": scale, "map": nm, "D_seats_at_50": float(np.median(s50)), "D_seats_at_55": float(np.median(s55)),
                      "competitive_avg": float(np.median(comp))})
b9 = pd.DataFrame(rows9).round(2)
b9.to_csv(f"{OUT}/drift_scenarios.csv", index=False)
print(b9.pivot(index="map", columns="scenario", values="D_seats_at_50").to_string(), flush=True)
print(b9.pivot(index="map", columns="scenario", values="competitive_avg").to_string(), flush=True)
print(b9.pivot(index="map", columns="scenario", values="D_seats_at_55").to_string(), flush=True)
# why the enacted map's competitive count rises under drift: its district shares by rank, today vs +8 years
Dh8 = T / (1 + np.exp(-(LOGIT + drift[None, :])))
for lab, D_ in [("today", Dv), ("+8 years", Dh8)]:
    sh = np.sort((D_ @ OH_ENACTED) / (T @ OH_ENACTED), axis=1)
    print(f"enacted district D share by rank, mean over 14 contests, {lab}:", np.round(100 * sh.mean(0), 1).tolist(), flush=True)

# ---------------------------------------------------------------- B10 2023-map tails and joint statistic
print("B10 2023 tails and joint statistic", flush=True)
Rens = np.stack([(np.concatenate([z[e] for z in Zm]) < 0.5).sum(1) for e in ELECTIONS], 1)       # (100k, 14)
R25 = np.array([(((Dv[i] @ OH_ENACTED) / (T[i] @ OH_ENACTED)) < 0.5).sum() for i in range(14)])
R23 = np.array([(((Dv[i] @ OH_2023) / (T[i] @ OH_2023)) < 0.5).sum() for i in range(14)])
b10 = pd.DataFrame({"election": ELECTIONS, "R_seats_2025": R25, "R_seats_2023": R23,
                    "neutral_ge_2025_pct": (100 * (Rens >= R25).mean(0)).round(2), "neutral_ge_2023_pct": (100 * (Rens >= R23).mean(0)).round(2)})
match25 = (Rens >= R25).sum(1); match23 = (Rens >= R23).sum(1)
joint = pd.DataFrame({"election": ["JOINT: >= enacted count in at least 12 of 14", "JOINT: in at least 13 of 14", "JOINT: in all 14"],
                      "neutral_ge_2025_pct": [100 * (match25 >= 12).mean(), 100 * (match25 >= 13).mean(), 100 * (match25 >= 14).mean()],
                      "neutral_ge_2023_pct": [100 * (match23 >= 12).mean(), 100 * (match23 >= 13).mean(), 100 * (match23 >= 14).mean()]}).round(3)
b10 = pd.concat([b10, joint], ignore_index=True)
b10.to_csv(f"{OUT}/seat_tails_2023_joint.csv", index=False)
print(b10.to_string(index=False), flush=True)
print("done", flush=True)
